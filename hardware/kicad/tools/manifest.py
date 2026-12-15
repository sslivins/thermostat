"""Run manifest (plan §6.2): what was checked, with what, producing what.

    python3 manifest.py <hardware/kicad dir> <out dir>

Writes <out>/manifest.json: full commit SHA, image digest, kicad-cli
version, SHA-256 of every input under hardware/kicad (excluding out/) and
of every output file, plus the per-step status table.
"""
from __future__ import annotations

import hashlib
import json
import os
import pathlib
import subprocess
import sys


def sha(p: pathlib.Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def files(root: pathlib.Path, skip=()):
    for p in sorted(root.rglob("*")):
        if p.is_file() and "__pycache__" not in p.parts and not any(s in p.parents for s in skip):
            yield p


def main(ki, out):
    ki, out = pathlib.Path(ki).resolve(), pathlib.Path(out).resolve()
    commit = os.environ.get("GITHUB_SHA")
    if not commit:
        r = subprocess.run(["git", "-C", str(ki), "rev-parse", "HEAD"], capture_output=True, text=True)
        commit = r.stdout.strip() or "unknown (not a git checkout)"
    ver = subprocess.run(["kicad-cli", "--version"], capture_output=True, text=True).stdout.strip()
    steps = {}
    st = out / "steps.tsv"
    if st.exists():
        for line in st.read_text().splitlines():
            k, _, v = line.partition("\t")
            steps[k] = v
    m = {
        "commit": commit,
        "image": os.environ.get("KICAD_IMAGE", "unknown"),
        "kicad_cli_version": ver,
        "run": os.environ.get("GITHUB_RUN_ID", "local"),
        "steps": steps,
        "inputs": {str(p.relative_to(ki)): sha(p) for p in files(ki, skip=(out, ki / "out"))},
        "outputs": {str(p.relative_to(out)): sha(p) for p in files(out) if p.name != "manifest.json"},
    }
    (out / "manifest.json").write_text(json.dumps(m, indent=1) + "\n")
    print(f"manifest: {len(m['inputs'])} inputs, {len(m['outputs'])} outputs, commit {commit}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
