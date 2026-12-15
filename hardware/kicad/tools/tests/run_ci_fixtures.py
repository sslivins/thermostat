"""CI-level fixtures: ci.py end to end on a relocated copy of tests/demo.

    python3 tests/run_ci_fixtures.py --out DIR

Each case copies tests/demo (projects.yaml, lib/, demo/) to a fresh temp
dir (so nothing depends on the checkout location), applies a mutation and
runs ``ci.py --root <copy> --no-fixtures``.  C0 must exit 0 with no codes;
its outputs (the readable demo PDF, netlist, BOM) are kept as
DIR/demo/.  Every negative must exit 1 and emit its expected code, and
only codes in its allowed set.  Writes DIR/ci_fixtures.{json,md}.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import shutil
import subprocess
import sys
import tempfile

import yaml

TESTS = pathlib.Path(__file__).resolve().parent
TOOLS = TESTS.parent
DEMO = TESTS / "demo"
GATE_FALLOUT = {"CLI_FAIL", "REPORT_CORRUPT", "REPORT_INCOMPLETE", "EXPORT_MISSING", "ERC_ERROR",
                "ERC_UNWAIVED", "BOM_INPUT", "OUTPUT_MISSING", "CHILD_FAIL"}
CASES = []


def case(cid, expect, allowed=(), desc=""):
    def deco(fn):
        CASES.append({"id": cid, "expect": expect, "allowed": set(allowed) | ({expect} if expect else set()),
                      "fn": fn, "desc": desc or (fn.__doc__ or "").strip()})
        return fn
    return deco


def edit_state(ki, fn):
    p = ki / "projects.yaml"
    st = yaml.safe_load(p.read_text())
    fn(st)
    p.write_text(yaml.safe_dump(st, sort_keys=False))


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def freeze(ki):
    """The documented freeze step (README): status frozen, handoff note, design.yaml removed."""
    edit_state(ki, lambda st: st["projects"]["demo"].update(status="frozen"))
    (ki / "demo" / "design.yaml").unlink()
    (ki / "demo" / "FROZEN.md").write_text("Frozen for the fixture; hand-maintained from here.\n")


@case("C0", None, desc="relocated demo tree: state, regen, library, gates, exports, BOM all pass")
def c0(ki):
    return None


@case("C1", "REGEN_DIFF")
def c1(ki):
    """generated schematic edited by hand (drift from design.yaml)"""
    p = ki / "demo" / "demo.kicad_sch"
    t = p.read_text()
    assert "3.3 V regulator" in t
    p.write_text(t.replace("3.3 V regulator", "3.3V regulator", 1))


@case("C2", "REGEN_MISSING", GATE_FALLOUT)
def c2(ki):
    """a generated sub-sheet deleted"""
    (ki / "demo" / "sense.kicad_sch").unlink()


@case("C3", "PROJECT_STATE")
def c3(ki):
    """design.yaml deleted while the project is still 'generated'"""
    (ki / "demo" / "design.yaml").unlink()


@case("C4", "REGEN_EXTRA")
def c4(ki):
    """stale extra sheet left in a generated project"""
    shutil.copy(ki / "demo" / "sense.kicad_sch", ki / "demo" / "old.kicad_sch")


@case("C5", "ERC_ERROR", {"ERC_UNWAIVED"})
def c5(ki):
    """frozen project edited natively: not regenerated or overwritten, still ERC-gated"""
    freeze(ki)
    p = ki / "demo" / "demo.kicad_sch"
    t = p.read_text()
    i = t.rindex("\t(sheet_instances")
    p.write_text(t[:i] + '\t(label "DANGLING_FIXTURE" (at 200.66 180.34 0) (effects (font (size 1.27 1.27))'
                 ' (justify left bottom)) (uuid "0c0c0c0c-0000-4000-8000-0000000000c5"))\n' + t[i:])
    return p   # its hash must be unchanged after the run


@case("C6", "PROJECT_STATE")
def c6(ki):
    """frozen without the FROZEN.md handoff note"""
    freeze(ki)
    (ki / "demo" / "FROZEN.md").unlink()


@case("C7", "REGEN_DIFF", {"ERC_UNWAIVED", "ERC_ERROR", "ERC_WARNING"})
def c7(ki):
    """generated library edited by hand"""
    p = ki / "lib" / "thermostat.kicad_sym"
    t = p.read_text()
    assert "3.3 V LDO" in t
    p.write_text(t.replace("3.3 V LDO", "3V3 LDO", 1))


@case("C8", "PROJECT_STATE")
def c8(ki):
    """projects.yaml missing"""
    (ki / "projects.yaml").unlink()


@case("C9", "PROJECT_STATE")
def c9(ki):
    """a schematic outside every declared project"""
    (ki / "rogue").mkdir()
    shutil.copy(ki / "demo" / "sense.kicad_sch", ki / "rogue" / "rogue.kicad_sch")


@case("C10", "PROJECT_STATE")
def c10(ki):
    """project marked skeleton while schematics exist"""
    edit_state(ki, lambda st: st["projects"]["demo"].update(status="skeleton"))


@case("C11", "PROJECT_STATE")
def c11(ki):
    """library marked frozen while its YAML sources remain and no handoff note"""
    edit_state(ki, lambda st: st["library"].update(status="frozen"))


def run_case(c, td: pathlib.Path):
    ki = td / "ki"
    shutil.copytree(DEMO, ki, ignore=shutil.ignore_patterns("out", "*.kicad_prl", "__pycache__"))
    watch = c["fn"](ki)
    before = sha(watch) if watch else None
    out = td / "out"
    r = subprocess.run([sys.executable, str(TOOLS / "ci.py"), "--root", str(ki), "--out", str(out),
                        "--no-fixtures"], capture_output=True, text=True)
    try:
        f = json.loads((out / "ci-findings.json").read_text())
    except (OSError, ValueError) as e:
        f = [{"code": "HARNESS_ERROR", "msg": f"ci-findings.json: {e}; rc={r.returncode}\n{r.stdout[-800:]}"}]
    if watch and sha(watch) != before:
        f.append({"code": "FROZEN_OVERWRITTEN", "msg": f"{watch.name} changed during the CI run"})
    if c["expect"] is None and r.returncode != 0 and not f:
        f.append({"code": "HARNESS_ERROR", "msg": f"rc={r.returncode} with no codes\n{r.stdout[-800:]}"})
    if c["expect"] is not None and r.returncode == 0:
        f.append({"code": "EXIT_ZERO", "msg": "ci.py exited 0 on a negative case"})
    return f, out, r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args()
    dst = pathlib.Path(a.out)
    dst.mkdir(parents=True, exist_ok=True)
    results = []
    for c in CASES:
        if a.only and c["id"] not in a.only:
            continue
        with tempfile.TemporaryDirectory(prefix="elec-sch-ci-") as td:
            td = pathlib.Path(td)
            try:
                f, out, r = run_case(c, td)
            except Exception as e:  # a crash is a failure, never a pass
                f, out, r = [{"code": "HARNESS_ERROR", "msg": f"{type(e).__name__}: {e}"}], None, None
            codes = sorted({x["code"] for x in f})
            ok = (not f) if c["expect"] is None else (c["expect"] in codes and set(codes) <= c["allowed"])
            if c["id"] == "C0" and out is not None and out.exists():
                if (dst / "demo").exists():
                    shutil.rmtree(dst / "demo")
                shutil.copytree(out, dst / "demo")
        results.append({"id": c["id"], "desc": c["desc"], "expect": c["expect"] or "pass",
                        "codes": codes, "ok": ok, "findings": f})
        print(f"{'PASS' if ok else 'FAIL'} {c['id']:4} expect={c['expect'] or 'pass':16} got={codes}")
        if not ok:
            for x in f[:8]:
                print(f"      {x['code']}: {str(x.get('msg'))[:240]}")
    (dst / "ci_fixtures.json").write_text(json.dumps(results, indent=1) + "\n")
    lines = ["| Case | Description | Expected | Emitted codes | Result |", "|---|---|---|---|---|"]
    for r in results:
        lines.append(f"| {r['id']} | {r['desc']} | `{r['expect']}` | "
                     f"{', '.join(f'`{c}`' for c in r['codes']) or '—'} | {'pass' if r['ok'] else '**FAIL**'} |")
    (dst / "ci_fixtures.md").write_text("\n".join(lines) + "\n")
    bad = [r["id"] for r in results if not r["ok"]]
    print(f"ci fixtures: {len(results) - len(bad)}/{len(results)} ok" + (f"; FAILED {bad}" if bad else ""))
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
