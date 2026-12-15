"""Library integrity check (plan §5).  Fail-closed.

    python3 lib_check.py <lib_dir> [--projects DIR ...] [--require-fields] [--json out]

Checks, per symbol in <lib_dir>/thermostat.kicad_sym:
  * FIELD_MISSING  required fields present and non-empty ("n/a" needs na_reason)
  * FP_MISSING     a Footprint "thermostat:X" exists in thermostat.pretty
  * PADMAP         symbol pin numbers == footprint pad numbers (set equality,
                   EP included; unnumbered/mechanical pads ignored)
  * PIN_TABLE      a critical part (provenance ``critical: true``) needs a
                   datasheet pin_table [[number, name, type], ...] and the
                   symbol must match it on all three, both directions
  * CONVENTION     a two-pin template part (Sym_Template r, c, d, led ...)
                   must have the pin numbers, names and electrical types of
                   the stock KiCad Device symbol it stands for, so stock
                   and JLC footprints map pad-for-pin (diode pad 1 = K).
                   A two-pin R/C/L/D/FB-reference part drawn without such a
                   template is also a CONVENTION finding.
                   The stock library must be present (fail-closed).
  * MODEL_PATH     every footprint model path is ${KIPRJMOD}/../lib/3d/...,
                   never ${KICAD*_3DMODEL_DIR} or absolute, and it resolves
                   from every project directory given
  * PROVENANCE     provenance.yaml exists, is schema 1, and has a complete
                   entry (source, licence, checked_by) for every symbol and
                   footprint; no entries for things that do not exist
"""
from __future__ import annotations

import argparse
import json
import os
import pathlib
import re
import sys

import yaml

sys.path.insert(0, str(pathlib.Path(__file__).parent))
from kisexp import find, find_all, parse  # noqa: E402
from symgen import TWO_PIN  # noqa: E402

REQUIRED = ["Manufacturer", "MPN", "Datasheet", "DS_Rev", "LCSC", "JLC_Class", "Height_mm",
            "Side", "Mount", "Ratings", "Alternates", "Hand_Class", "State"]
PROV_KEYS = {"source", "licence", "checked_by"}
STOCK = pathlib.Path(os.environ.get("KICAD_STOCK_SYMBOLS", "/usr/share/kicad/symbols"))


def sym_pins(sym):
    """{number: (name, type)}"""
    out = {}
    for u in find_all(sym, "symbol"):
        for p in find_all(u, "pin"):
            nm = str(find(p, "name")[1])
            out[str(find(p, "number")[1])] = ("" if nm == "~" else nm, str(p[1]))
    return out


def props(node):
    return {str(p[1]): str(p[2]) for p in find_all(node, "property")}


_stock_cache = {}


def stock_symbol(lib, name):
    if lib not in _stock_cache:
        p = STOCK / f"{lib}.kicad_sym"
        _stock_cache[lib] = ({str(s[1]): s for s in find_all(parse(p.read_text()), "symbol")}
                             if p.exists() else None)
    syms = _stock_cache[lib]
    return None if syms is None else syms.get(name)


def load_prov(lib, add):
    p = lib / "provenance.yaml"
    if not p.exists():
        add("PROVENANCE", f"{p.name} missing")
        return {}, {}
    try:
        d = yaml.safe_load(p.read_text())
    except yaml.YAMLError as e:
        add("PROVENANCE", f"{p.name}: {e}")
        return {}, {}
    if not isinstance(d, dict) or d.get("schema") != 1 or set(d) - {"schema", "symbols", "footprints"}:
        add("PROVENANCE", f"{p.name}: need schema: 1 with only symbols/footprints maps")
        return {}, {}
    out = []
    for kind in ("symbols", "footprints"):
        m = d.get(kind) or {}
        if not isinstance(m, dict):
            add("PROVENANCE", f"{p.name}: {kind} is not a map")
            m = {}
        for k, v in m.items():
            missing = PROV_KEYS - set(v or {}) if isinstance(v, dict) else PROV_KEYS
            empty = [x for x in PROV_KEYS & set(v or {}) if not str(v[x]).strip()] if isinstance(v, dict) else []
            if missing or empty:
                add("PROVENANCE", f"{kind[:-1]} {k}: provenance needs {sorted(PROV_KEYS)} "
                    f"(missing {sorted(missing)}, empty {sorted(empty)})")
        out.append(m)
    return out[0], out[1]


def check(lib: pathlib.Path, projects, require_fields):
    out = []
    add = lambda c, m: out.append({"code": c, "msg": m})  # noqa: E731
    psyms, pfps = load_prov(lib, add)
    tree = parse((lib / "thermostat.kicad_sym").read_text())
    fps = {}
    pretty = lib / "thermostat.pretty"
    for f in sorted(pretty.glob("*.kicad_mod")) if pretty.exists() else []:
        fps[f.stem] = parse(f.read_text())
    names = set()
    for sym in find_all(tree, "symbol"):
        name = str(sym[1])
        pr = props(sym)
        if find(sym, "power") is not None:
            continue
        names.add(name)
        stub = (find(sym, "on_board") or [0, "yes"])[1] == "no"
        pins = sym_pins(sym)
        ent = psyms.get(name)
        if ent is None:
            add("PROVENANCE", f"symbol {name}: no provenance entry")
            ent = {}
        # critical datasheet pin table
        if ent.get("critical"):
            table = ent.get("pin_table")
            if not isinstance(table, list) or not table or any(
                    not isinstance(r, list) or len(r) != 3 for r in table):
                add("PIN_TABLE", f"{name}: critical part needs pin_table [[number, name, type], ...]")
            else:
                want = {str(r[0]): (str(r[1]), str(r[2])) for r in table}
                for num in sorted(set(want) | set(pins)):
                    if want.get(num) != pins.get(num):
                        add("PIN_TABLE", f"{name} pin {num}: symbol {pins.get(num)} != datasheet table {want.get(num)}")
        # stock pin convention for two-pin templates
        tpl = pr.get("Sym_Template", "")
        if tpl in TWO_PIN and TWO_PIN[tpl][0]:
            stock_name = TWO_PIN[tpl][0]
            ss = stock_symbol("Device", stock_name)
            if ss is None:
                add("CONVENTION", f"{name}: stock Device:{stock_name} not found under {STOCK} (fail-closed)")
            else:
                sp = sym_pins(ss)
                if sp != pins:
                    add("CONVENTION", f"{name} ({tpl}): pins {sorted(pins.items())} != stock "
                        f"Device:{stock_name} {sorted(sp.items())}")
        elif (not stub and len(pins) == 2 and tpl not in TWO_PIN
              and re.match(r"(R|C|L|D|FB)$", pr.get("Reference", ""))):
            # a passive/diode reference drawn with ic/conn would bypass the
            # stock pin convention; connectors (J), crystals (Y) etc. are exempt
            add("CONVENTION", f"{name}: two-pin {pr.get('Reference')} part without a two-pin Sym_Template ({tpl!r})")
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
        if set(pins) != pads:
            add("PADMAP", f"{name} -> {fname}: pins-only {sorted(set(pins) - pads)} "
                f"pads-only {sorted(pads - set(pins))}")
    for k in sorted(set(psyms) - names):
        add("PROVENANCE", f"provenance entry for symbol {k} which is not in the library")
    for k in sorted(set(pfps) - set(fps)):
        add("PROVENANCE", f"provenance entry for footprint {k} which is not in the library")
    for fname, fp in fps.items():
        if fname not in pfps:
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
    try:
        out = check(pathlib.Path(a.lib), a.projects, a.require_fields)
    except (OSError, ValueError, IndexError) as e:
        out = [{"code": "LIB_CORRUPT", "msg": f"{type(e).__name__}: {e}"}]
    for x in out:
        print(f"{x['code']}: {x['msg']}")
    print(f"lib_check: {len(out)} finding(s)")
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(out, indent=1) + "\n")
    sys.exit(1 if out else 0)


if __name__ == "__main__":
    main()
