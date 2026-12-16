"""Run manifest (plan §6.2): what was checked, with what, producing what.

    python3 manifest.py --repo REPO --out OUT              # write OUT/manifest.json
    python3 manifest.py --repo REPO --out ART --verify [--commit SHA]

Write mode runs LAST (after ci.py), so every output it hashes is final.
It records the full commit SHA, the image digest, the kicad-cli version,
the SHA-256 of every input (hardware/kicad/** except build output,
hardware/bom/bom-g2b-stub.csv or "absent", .github/workflows/kicad.yml),
all paths relative to the repo root, and the SHA-256 of every file in OUT
except manifest.json itself.

Verify mode (the workflow's separate verify job, on the downloaded
artifact and a checkout of the same commit) fails with:
  MANIFEST_COMMIT   manifest commit != --commit / $GITHUB_SHA
  MANIFEST_OUTPUT   artifact file set or any output hash differs
  MANIFEST_INPUT    checkout input set or any input hash differs
  MANIFEST_CORRUPT  manifest.json missing or unreadable
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import pathlib
import subprocess
import sys

SKIP_DIRS = {"out", "__pycache__"}
SKIP_SUFFIX = (".kicad_prl",)
SKIP_NAMES = {"fp-info-cache"}
EXTRA_INPUTS = ["hardware/bom/bom-g2b-stub.csv", ".github/workflows/kicad.yml"]


def sha(p: pathlib.Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def inputs(repo: pathlib.Path, out: pathlib.Path):
    ki = repo / "hardware" / "kicad"
    res = {}
    for p in sorted(ki.rglob("*")):
        if not p.is_file() or out in p.parents:
            continue
        rel = p.relative_to(ki).parts
        if set(rel[:-1]) & SKIP_DIRS or any(x.endswith("-backups") for x in rel[:-1]) \
                or p.name in SKIP_NAMES or p.suffix in SKIP_SUFFIX:
            continue
        res[p.relative_to(repo).as_posix()] = sha(p)
    for rel in EXTRA_INPUTS:
        p = repo / rel
        res[rel] = sha(p) if p.is_file() else "absent"
    return res


def outputs(out: pathlib.Path):
    return {p.relative_to(out).as_posix(): sha(p) for p in sorted(out.rglob("*"))
            if p.is_file() and p != out / "manifest.json"}


def diff(kind, want: dict, got: dict):
    msgs = []
    for k in sorted(set(want) - set(got)):
        msgs.append(f"{kind}: {k} in manifest but not present")
    for k in sorted(set(got) - set(want)):
        msgs.append(f"{kind}: {k} present but not in manifest")
    for k in sorted(set(want) & set(got)):
        if want[k] != got[k]:
            msgs.append(f"{kind}: {k} hash differs")
    return msgs


def write(repo, out):
    commit = os.environ.get("GITHUB_SHA")
    if not commit:
        r = subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True)
        commit = r.stdout.strip() or "unknown (not a git checkout)"
    try:
        ver = subprocess.run(["kicad-cli", "--version"], capture_output=True, text=True).stdout.strip()
    except OSError:
        ver = "unavailable"
    steps = {}
    st = out / "steps.tsv"
    if st.exists():
        for line in st.read_text().splitlines():
            k, _, v = line.partition("\t")
            steps[k] = v
    m = {"commit": commit,
         "image": os.environ.get("KICAD_IMAGE", "unknown"),
         "kicad_cli_version": ver,
         "run": os.environ.get("GITHUB_RUN_ID", "local"),
         "steps": steps,
         "inputs": inputs(repo, out),
         "outputs": outputs(out)}
    (out / "manifest.json").write_text(json.dumps(m, indent=1) + "\n")
    print(f"manifest: {len(m['inputs'])} inputs, {len(m['outputs'])} outputs, commit {commit}")
    return 0


def verify(repo, art, commit):
    try:
        m = json.loads((art / "manifest.json").read_text())
        assert isinstance(m.get("inputs"), dict) and isinstance(m.get("outputs"), dict)
    except (OSError, ValueError, AssertionError) as e:
        print(f"MANIFEST_CORRUPT: manifest.json: {e}")
        return 1
    bad = []
    if not commit or m.get("commit") != commit:
        bad.append(f"MANIFEST_COMMIT: manifest {m.get('commit')!r} != expected {commit!r}")
    bad += diff("MANIFEST_OUTPUT", m["outputs"], outputs(art))
    bad += diff("MANIFEST_INPUT", m["inputs"], inputs(repo, art))
    for b in bad:
        print(b)
    print(f"verify: {len(m['outputs'])} outputs, {len(m['inputs'])} inputs, commit {m.get('commit')}: "
          + ("OK" if not bad else f"{len(bad)} problem(s)"))
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--verify", action="store_true")
    ap.add_argument("--commit", default=os.environ.get("GITHUB_SHA"))
    a = ap.parse_args()
    repo, out = pathlib.Path(a.repo).resolve(), pathlib.Path(a.out).resolve()
    sys.exit(verify(repo, out, a.commit) if a.verify else write(repo, out))


if __name__ == "__main__":
    main()
