"""Library integrity check (plan §5).

    python3 lib_check.py <lib_dir> [--projects DIR ...] [--require-fields] [--json out]

Checks, per symbol in <lib_dir>/thermostat.kicad_sym:
  * FIELD_MISSING  required fields present and non-empty ("n/a" needs na_reason)
  * FP_MISSING     a Footprint "thermostat:X" exists in thermostat.pretty
  * PADMAP         symbol pin numbers == footprint pad numbers (set equality,
                   EP included; unnumbered/mechanical pads ignored); for
                   critical parts the provenance pin table must match too
  * MODEL_PATH     every footprint model path is ${KIPRJMOD}/../lib/3d/...,
                   never ${KICAD*_3DMODEL_DIR} or absolute, and it resolves
                   from every project directory given
  * PROVENANCE     every symbol and footprint has a provenance.yaml entry
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import sys

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from kisexp import find, find_all, parse  # noqa: E402

REQUIRED = ["Manufacturer", "MPN", "Datasheet", "DS_Rev", "LCSC", "JLC_Class", "Height_mm",
            "Side", "Mount", "Ratings", "Alternates", "Hand_Class", "State"]


def sym_pins(sym):
    nums = set()
    for u in find_all(sym, "symbol"):
        for p in find_all(u, "pin"):
            nums.add(str(find(p, "number")[1]))
    return nums


def props(node):
    return {str(p[1]): str(p[2]) for p in find_all(node, "property")}


def check(lib: pathlib.Path, projects, require_fields):
    out = []
    add = lambda c, m: out.append({"code": c, "msg": m})  # noqa: E731
    prov_p = lib / "provenance.yaml"
    prov = yaml.safe_load(prov_p.read_text()) if prov_p.exists() else None
    psyms = (prov or {}).get("symbols", {}) or {}
    pfps = (prov or {}).get("footprints", {}) or {}
    tree = parse((lib / "thermostat.kicad_sym").read_text())
    fps = {}
    for f in sorted((lib / "thermostat.pretty").glob("*.kicad_mod")) if (lib / "thermostat.pretty").exists() else []:
        fps[f.stem] = parse(f.read_text())
    for sym in find_all(tree, "symbol"):
        name = str(sym[1])
        pr = props(sym)
        is_power = find(sym, "power") is not None
        stub = (find(sym, "on_board") or [0, "yes"])[1] == "no"
        if is_power:
            continue
        if prov is not None and name not in psyms:
            add("PROVENANCE", f"symbol {name}: no provenance entry")
        if require_fields and not stub:
            for k in REQUIRED:
                v = pr.get(k, "").strip()
                if not v:
                    add("FIELD_MISSING", f"symbol {name}: field {k} empty")
                elif v.lower() == "n/a" and not pr.get("na_reason", "").strip():
                    add("FIELD_MISSING", f"symbol {name}: field {k} is n/a without na_reason")
        fp = pr.get("Footprint", "")
        if stub or not fp:
            if not stub and require_fields:
                add("FP_MISSING", f"symbol {name}: no footprint")
            continue
        lname, _, fname = fp.partition(":")
        if lname != "thermostat" or fname not in fps:
            add("FP_MISSING", f"symbol {name}: footprint {fp} not in project library")
            continue
        pads = set()
        for pad in find_all(fps[fname], "pad"):
            num = str(pad[1])
            if num and pad[2] != "np_thru_hole":
                pads.add(num)
        pins = sym_pins(sym)
        if pins != pads:
            add("PADMAP", f"{name} -> {fname}: pins-only {sorted(pins - pads)} pads-only {sorted(pads - pins)}")
        table = (psyms.get(name) or {}).get("pin_table")
        if table:
            want = {str(r[0]) for r in table}
            if want != pins:
                add("PADMAP", f"{name}: symbol pins differ from provenance pin table "
                    f"(+{sorted(pins - want)} -{sorted(want - pins)})")
    for fname, fp in fps.items():
        if prov is not None and fname not in pfps:
            add("PROVENANCE", f"footprint {fname}: no provenance entry")
        for m in find_all(fp, "model"):
            path = str(m[1])
            if re.search(r"\$\{KICAD\d*_3DMODEL_DIR\}", path) or path.startswith("/") or re.match(r"[A-Za-z]:", path):
                add("MODEL_PATH", f"{fname}: forbidden model path {path}")
                continue
            if not path.startswith("${KIPRJMOD}/../lib/3d/"):
                add("MODEL_PATH", f"{fname}: model path must start ${{KIPRJMOD}}/../lib/3d/: {path}")
                continue
            for proj in projects:
                real = pathlib.Path(path.replace("${KIPRJMOD}", str(pathlib.Path(proj).resolve())))
                if not real.exists():
                    add("MODEL_PATH", f"{fname}: {path} does not resolve from {proj}")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("lib")
    ap.add_argument("--projects", nargs="*", default=[])
    ap.add_argument("--require-fields", action="store_true")
    ap.add_argument("--json")
    a = ap.parse_args()
    out = check(pathlib.Path(a.lib), a.projects, a.require_fields)
    for x in out:
        print(f"{x['code']}: {x['msg']}")
    print(f"lib_check: {len(out)} finding(s)")
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(out, indent=1) + "\n")
    sys.exit(1 if out else 0)


if __name__ == "__main__":
    main()
