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
  * LANDPATTERN    (--require-land-pattern; the product library) every
                   footprint carries a maker land-pattern record
                   {drawing, rev, document, page, pads} and its copper pads
                   equal the expanded record pad-for-pad (number, centre,
                   size; ±0.005 mm).  A hand edit, a stale generated file or
                   an import that differs from the cited maker pattern fails.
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
import strictyaml  # noqa: E402
from kisexp import find, find_all, parse  # noqa: E402
from symgen import TWO_PIN  # noqa: E402
import fpgen  # noqa: E402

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
        d = strictyaml.load(p.read_text())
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


LP_KEYS = ("drawing", "rev", "document", "page", "pads")
HOLD_KEYS = ("id", "what", "owner", "until")
LP_TOL = 0.005


def _num(v):
    return float(v)


def fp_geometry(fp, fname, add):
    """Parse a footprint into the three things a land pattern fixes:
    numbered copper pads, solder-mask openings and paste apertures.
    -> (pads [{num, x, y, cu, shape, r}], openings [(x, y, w, h)],
        paste [(x, y, w, h)]).  Anything the comparison cannot represent
    (no F.Cu on a numbered pad, a non-orthogonal rotation, an implicit
    mask/paste margin) is a LANDPATTERN finding here."""
    pads, openings, paste = [], [], []
    for pad in find_all(fp, "pad"):
        num = str(pad[1])
        if pad[2] == "np_thru_hole":
            continue
        layers = [str(x) for x in (find(pad, "layers") or [])[1:]]
        at, size = find(pad, "at"), find(pad, "size")
        x, y = _num(at[1]), _num(at[2])
        rot = _num(at[3]) % 360 if len(at) > 3 else 0.0
        w, h = _num(size[1]), _num(size[2])
        if min(abs(rot - a) for a in (0, 90, 180, 270, 360)) > 1e-6:
            add("LANDPATTERN", f"{fname}: pad {num or '(unnumbered)'} rotated {rot:g} deg; "
                "only 0/90/180/270 are representable against the maker drawing")
            continue
        if round(rot) % 180 == 90:
            w, h = h, w
        shape = str(pad[3])
        if not num:
            # unnumbered pads may only add paste apertures (stencil windows)
            if any(lay in layers for lay in ("F.Cu", "B.Cu", "*.Cu", "F.Mask", "B.Mask", "*.Mask")):
                add("LANDPATTERN", f"{fname}: unnumbered pad at ({x}, {y}) on {layers}: only F.Paste allowed")
            if "F.Paste" in layers:
                paste.append((x, y, w, h))
            continue
        if not any(lay in layers for lay in ("F.Cu", "*.Cu")):
            add("LANDPATTERN", f"{fname}: numbered pad {num} has no F.Cu (layers {layers}): "
                "a paste/mask-only pad is not a land")
            continue
        rr = find(pad, "roundrect_rratio")
        r = (_num(rr[1]) * min(w, h)) if (shape == "roundrect" and rr) else (None if shape in ("oval", "circle") else 0.0)
        pads.append({"num": num, "x": x, "y": y, "cu": (w, h), "shape": shape, "r": r})
        if any(lay in layers for lay in ("F.Mask", "*.Mask")):
            m = find(pad, "solder_mask_margin")
            if m is None:
                add("LANDPATTERN", f"{fname}: pad {num}: implicit solder-mask margin (board default); "
                    "the land pattern fixes it, so it must be explicit")
            else:
                mm = _num(m[1])
                openings.append((x, y, round(w + 2 * mm, 4), round(h + 2 * mm, 4)))
        if any(lay in layers for lay in ("F.Paste", "*.Paste")):
            pm = find(pad, "solder_paste_margin")
            if pm is None or find(pad, "solder_paste_margin_ratio") is not None:
                add("LANDPATTERN", f"{fname}: pad {num}: implicit or ratio paste margin; must be an explicit "
                    "solder_paste_margin")
            else:
                p = _num(pm[1])
                paste.append((x, y, round(w + 2 * p, 4), round(h + 2 * p, 4)))
    for g in find_all(fp, "fp_rect") + find_all(fp, "fp_poly") + find_all(fp, "fp_circle"):
        lay = str((find(g, "layer") or [0, ""])[1])
        if lay not in ("F.Mask", "F.Paste"):
            continue
        fill = str((find(g, "fill") or [0, "no"])[1])
        if g[0] != "fp_rect" or fill not in ("yes", "solid"):
            add("LANDPATTERN", f"{fname}: {g[0]} on {lay}: only filled fp_rect is representable")
            continue
        s, e = find(g, "start"), find(g, "end")
        x0, y0, x1, y1 = _num(s[1]), _num(s[2]), _num(e[1]), _num(e[2])
        box = (round((x0 + x1) / 2, 4), round((y0 + y1) / 2, 4), round(abs(x1 - x0), 4), round(abs(y1 - y0), 4))
        (openings if lay == "F.Mask" else paste).append(box)
    return pads, openings, paste


def _close(a, b):
    return all(abs(p - q) <= LP_TOL for p, q in zip(a, b))


def _match_boxes(fname, what, want, have, ref, add):
    left = list(have)
    for w in want:
        hit = next((h for h in left if _close(h, w)), None)
        if hit is None:
            add("LANDPATTERN", f"{fname}: {what} {w} per {ref} not in footprint")
        else:
            left.remove(hit)
    for h in left:
        add("LANDPATTERN", f"{fname}: {what} {h} not in {ref}")


def land_pattern(fname, fp, ent, require, add, docs=None, frozen=False):
    lp = ent.get("land_pattern") if isinstance(ent, dict) else None
    if lp is None:
        if require:
            add("LANDPATTERN", f"{fname}: no maker land_pattern record in provenance.yaml")
        return
    if not isinstance(lp, dict) or any(not str(lp.get(k) or "").strip() for k in LP_KEYS):
        add("LANDPATTERN", f"{fname}: land_pattern needs non-empty {list(LP_KEYS)}")
        return
    ref = f"{lp['drawing']} rev {lp['rev']}"
    # document provenance: the cited document is a registered datasheet and
    # the page is a real page number
    if docs is not None and str(lp["document"]) not in docs:
        add("LANDPATTERN", f"{fname}: document {lp['document']!r} not in datasheets.yaml")
    for k in ("page", "stencil_page"):
        if k in lp and (isinstance(lp[k], bool) or not isinstance(lp[k], int) or lp[k] < 1):
            add("LANDPATTERN", f"{fname}: {k} {lp[k]!r} is not a page number")
    try:
        want = fpgen.expand(lp)
    except (KeyError, TypeError, ValueError) as e:
        add("LANDPATTERN", f"{fname}: land_pattern unreadable: {e}")
        return
    # holds: every paste hold needs an owned PASTE hold record; an open hold
    # fails a frozen library (and therefore fab eligibility)
    holds = ent.get("holds") or []
    if not isinstance(holds, list) or any(
            not isinstance(h, dict) or any(not str(h.get(k) or "").strip() for k in HOLD_KEYS) for h in holds):
        add("LANDPATTERN", f"{fname}: holds must be a list of {{{', '.join(HOLD_KEYS)}}}")
        holds = []
    if any(p["hold"] for p in want) and not any(str(h.get("id", "")).startswith("PASTE") for h in holds):
        add("LANDPATTERN", f"{fname}: paste held on pads {[p['num'] for p in want if p['hold']]} "
            "without an owned PASTE hold record")
    if frozen:
        for h in holds:
            add("LIB_HOLD", f"{fname}: open hold {h.get('id')} ({h.get('what')}; owner {h.get('owner')}, "
                f"until {h.get('until')}) in a frozen library")
    pads, openings, paste = fp_geometry(fp, fname, add)
    left = list(pads)
    for w in want:
        hit = next((h for h in left if h["num"] == w["num"] and
                    _close((h["x"], h["y"]) + tuple(h["cu"]), (w["x"], w["y"]) + tuple(w["cu"]))), None)
        if hit is None:
            add("LANDPATTERN", f"{fname}: pad {w['num']} copper at ({w['x']}, {w['y']}) size "
                f"{w['cu'][0]}x{w['cu'][1]} per {ref} not in footprint")
            continue
        left.remove(hit)
        if hit["shape"] != w["shape"]:
            add("LANDPATTERN", f"{fname}: pad {w['num']} shape {hit['shape']} != {w['shape']} per {ref}")
        elif w["r"] is not None and (hit["r"] is None or abs(hit["r"] - w["r"]) > LP_TOL):
            add("LANDPATTERN", f"{fname}: pad {w['num']} corner radius {hit['r']} != {w['r']} per {ref}")
    for h in left:
        add("LANDPATTERN", f"{fname}: pad {h['num']} copper at ({h['x']}, {h['y']}) size "
            f"{h['cu'][0]}x{h['cu'][1]} not in {ref}")
    _match_boxes(fname, "solder-mask opening", [o for w in want for o in w["openings"]], openings, ref, add)
    _match_boxes(fname, "paste aperture", [o for w in want for o in w["paste"]], paste, ref, add)


PIN_NAME_BAD = re.compile(r"^(?:True|False|None|[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)$")


def load_docs(lib, add):
    p = lib / "datasheets.yaml"
    if not p.exists():
        add("LANDPATTERN", "datasheets.yaml missing: land_pattern documents cannot be resolved")
        return {}
    d = strictyaml.load(p.read_text()) or {}
    docs = d.get("docs") if isinstance(d, dict) else None
    if not isinstance(docs, dict):
        add("LANDPATTERN", "datasheets.yaml: no docs map")
        return {}
    return {str(k) for k in docs}


def check(lib: pathlib.Path, projects, require_fields, require_lp=False, frozen=False):
    out = []
    add = lambda c, m: out.append({"code": c, "msg": m})  # noqa: E731
    psyms, pfps = load_prov(lib, add)
    docs = load_docs(lib, add) if require_lp else None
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
            elif any(not isinstance(r[1], str) or not isinstance(r[2], str) for r in table):
                add("PIN_TABLE", f"{name}: pin_table names/types must be strings (YAML coerced "
                    f"{[r[1] for r in table if not isinstance(r[1], str)]}); quote them")
            else:
                want = {str(r[0]): (str(r[1]), str(r[2])) for r in table}
                for num in sorted(set(want) | set(pins)):
                    if want.get(num) != pins.get(num):
                        add("PIN_TABLE", f"{name} pin {num}: symbol {pins.get(num)} != datasheet table {want.get(num)}")
        # native pin names: a YAML 1.1 coercion (ON -> True, 08 -> 8) leaves
        # a bool/number literal as the pin name; named-pin templates only
        tpl = pr.get("Sym_Template", "")
        if tpl not in TWO_PIN and tpl not in ("conn", "tp"):
            for num, (nm, _t) in sorted(pins.items()):
                if PIN_NAME_BAD.match(nm):
                    add("PIN_NAME", f"{name} pin {num}: name {nm!r} is a bool/number literal "
                        "(YAML coercion?); quote it in the symbol source")
        # stock pin convention for two-pin templates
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
        land_pattern(fname, fp, pfps.get(fname), require_lp, add, docs, frozen)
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
    ap.add_argument("--require-land-pattern", action="store_true")
    ap.add_argument("--frozen", action="store_true", help="library status frozen: open holds fail (LIB_HOLD)")
    ap.add_argument("--json")
    a = ap.parse_args()
    try:
        out = check(pathlib.Path(a.lib), a.projects, a.require_fields, a.require_land_pattern, a.frozen)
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
