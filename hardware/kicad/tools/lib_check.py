"""Library integrity check (plan §5).  Fail-closed.

    python3 lib_check.py <lib_dir> [--projects DIR ...] [--require-fields] [--json out]

Checks, per symbol in <lib_dir>/thermostat.kicad_sym:
  * FIELD_MISSING  required fields present and non-empty ("n/a" needs na_reason)
  * FP_MISSING     a Footprint "thermostat:X" exists in thermostat.pretty
  * PADMAP         symbol pin numbers == footprint pad numbers (set equality,
                   EP included; unnumbered/mechanical pads ignored)
  * PIN_TABLE      the critical set is lib/critical.yaml (independent of the
                   per-symbol flag; the flag must agree with it both ways).
                   A critical part needs a datasheet pin_table
                   [[number, name, type], ...] matching the symbol on all
                   three, both directions.  Duplicate pin numbers (native
                   symbol or table), a listed part not drawn, a drawn part
                   still pending, and (--frozen) any pending entry fail.
  * CONVENTION     a two-pin template part (Sym_Template r, c, d, led ...)
                   must have the pin numbers, names and electrical types of
                   the stock KiCad Device symbol it stands for, so stock
                   and JLC footprints map pad-for-pin (diode pad 1 = K).
                   A two-pin R/C/L/D/FB-reference part drawn without such a
                   template is also a CONVENTION finding.
                   The stock library must be present (fail-closed).
  * POLARITY       a diode glyph (triangles all one way) agrees with the pin
                   roles: K/K1.. pins attach beyond the triangle tip, A/A1..
                   pins behind its base.  Read from the native drawing, so
                   it holds after the generator is retired.
  * MODEL_PATH     every footprint model path is ${KIPRJMOD}/../lib/3d/...,
                   never ${KICAD*_3DMODEL_DIR} or absolute, and it resolves
                   from every project directory given
  * PROVENANCE     provenance.yaml exists, is schema 1, and has a complete
                   entry (source, licence, checked_by) for every symbol and
                   footprint; no entries for things that do not exist
  * LANDPATTERN    (--require-land-pattern; the product library) every
                   footprint carries a maker land-pattern record
                   {drawing, rev, document, page, pads}; the document is in
                   datasheets.yaml and the pages are within its page count.
                   Numbered copper pads equal the record pad-for-pad and
                   every plotted copper/mask/paste feature (layer, centre,
                   size, shape, corner radius; ±0.005 mm) equals
                   fpgen.features(record), both directions; declared
                   keep-outs equal the footprint's keep-out zones.  Any
                   other artwork on a fab layer (graphics, text or a zone on
                   *.Cu incl. inner layers, *.Mask, *.Paste, Edge.Cuts; a
                   pad on B.* or inner copper) is undeclared and fails.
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


def sym_pin_rows(sym):
    """[(number, name, type)] in file order, duplicates kept"""
    out = []
    for u in find_all(sym, "symbol"):
        for p in find_all(u, "pin"):
            nm = str(find(p, "name")[1])
            out.append((str(find(p, "number")[1]), "" if nm == "~" else nm, str(p[1])))
    return out


def sym_pins(sym):
    """{number: (name, type)} (use sym_pin_rows to see duplicates)"""
    return {n: (nm, t) for n, nm, t in sym_pin_rows(sym)}


def dups(nums):
    seen, out = set(), []
    for n in nums:
        if n in seen and n not in out:
            out.append(n)
        seen.add(n)
    return out


def load_critical(lib, add, required):
    """lib/critical.yaml: the independent list of critical parts (plan
    §5.1).  -> (set of names, {pending name: why}) or (None, {}) if absent
    and not required."""
    p = lib / "critical.yaml"
    if not p.exists():
        if required:
            add("PIN_TABLE", "critical.yaml missing: the critical-part list is independent of the "
                "per-symbol flag and is required")
        return None, {}
    d = strictyaml.load(p.read_text())
    crit = d.get("critical") if isinstance(d, dict) else None
    pend = d.get("pending") or [] if isinstance(d, dict) else []
    if (not isinstance(d, dict) or d.get("schema") != 1 or not isinstance(crit, list)
            or not all(isinstance(c, str) and c for c in crit) or not isinstance(pend, list)
            or any(not isinstance(x, dict) or not str(x.get("name") or "").strip()
                   or not str(x.get("why") or "").strip() for x in pend)):
        add("PIN_TABLE", "critical.yaml: need schema: 1, critical: [symbol names], "
            "pending: [{name, why}]")
        return set(), {}
    for n in dups(crit):
        add("PIN_TABLE", f"critical.yaml lists {n} twice")
    return set(crit), {str(x["name"]): str(x["why"]) for x in pend}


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


FAB = re.compile(r"^(?:[^.]+\.(?:Cu|Mask|Paste)|Edge\.Cuts)$")  # fullmatch: F.Cu, In1.Cu, *.Cu, B.Mask, ...
ARTWORK = ("fp_line", "fp_arc", "fp_circle", "fp_poly", "fp_rect", "fp_curve", "fp_text", "fp_textbox",
           "property", "image", "dimension", "barcode", "table")
PAD_LAYERS = ("F.Cu", "F.Mask", "F.Paste")


def _layers(node):
    out = [str(x) for x in (find(node, "layers") or [])[1:]]
    lay = find(node, "layer")
    if lay is not None:
        out.append(str(lay[1]))
    return out


def fp_geometry(fp, fname, add):
    """Read every fab-layer feature of a footprint (copper, solder mask,
    paste, board edge on any layer) the way KiCad plots it.
    -> (pads [{num, x, y, cu, shape, r}] numbered copper pads,
        features [(layer, x, y, w, h, kind, r)] all plotted pad features,
        zones [{name, layers, rules, polygon}] keep-out zones).
    Anything else on a fab layer (graphics, text, a copper zone), a pad on
    a layer other than F.Cu/F.Mask/F.Paste, a pad kind other than smd, a
    non-orthogonal rotation or an implicit mask/paste margin is a
    LANDPATTERN finding: the record cannot declare it, so it is undeclared
    artwork."""
    pads, feats, zones = [], [], []
    for node in fp[1:]:
        if not isinstance(node, list) or not node:
            continue
        head = node[0]
        if head in ARTWORK:
            bad = [lay for lay in _layers(node) if FAB.match(lay)]  # anchored both ends
            if bad:
                add("LANDPATTERN", f"{fname}: {head} on fab layer(s) {bad}: undeclared artwork "
                    "(a footprint's fab layers carry only the recorded pads and keep-outs)")
        elif head == "zone":
            lays = _layers(node)
            ko = find(node, "keepout")
            if ko is None:
                add("LANDPATTERN", f"{fname}: zone on {lays} is not a keep-out: undeclared copper")
                continue
            rules = {str(r[0]): str(r[1]) for r in ko[1:] if isinstance(r, list) and len(r) > 1}
            pts = find(find(node, "polygon") or [], "pts") or []
            poly = [(round(_num(p[1]), 4), round(_num(p[2]), 4)) for p in pts[1:]
                    if isinstance(p, list) and p and p[0] == "xy"]
            if len(poly) != len(pts) - 1:
                add("LANDPATTERN", f"{fname}: keep-out zone polygon has non-xy points (arcs)")
            name = find(node, "name")
            zones.append({"name": str(name[1]) if name else "", "layers": lays, "rules": rules, "polygon": poly})
        elif head == "pad":
            num, kind, shape = str(node[1]), str(node[2]), str(node[3])
            layers = [str(x) for x in (find(node, "layers") or [])[1:]]
            what = f"pad {num or '(unnumbered)'}"
            if kind == "np_thru_hole":
                # an alignment hole: unnumbered, round, pad = drill (no
                # copper ring), both masks with an explicit margin
                at, size, drill = find(node, "at"), find(node, "size"), find(node, "drill")
                m = find(node, "solder_mask_margin")
                dd = [_num(v) for v in drill[1:] if not isinstance(v, list)] if drill else []
                if num or shape != "circle" or len(dd) != 1 or abs(_num(size[1]) - dd[0]) > 1e-6 \
                        or abs(_num(size[2]) - dd[0]) > 1e-6 or sorted(layers) != ["*.Cu", "*.Mask"] or m is None:
                    add("LANDPATTERN", f"{fname}: {what} np_thru_hole: only an unnumbered round hole with "
                        "pad size = drill, layers *.Cu *.Mask and an explicit mask margin is representable")
                    continue
                feats += fpgen.npth_features(_num(at[1]), _num(at[2]), dd[0], _num(m[1]))
                continue
            if kind == "thru_hole":
                # a plated land: numbered, round finished hole, layers
                # *.Cu *.Mask (both outer sides), explicit mask margin, no
                # paste; copper/mask on F and B plus the hole (pseudo-layer
                # PTH) are compared with the record like any other feature
                at, size, drill = find(node, "at"), find(node, "size"), find(node, "drill")
                m = find(node, "solder_mask_margin")
                raw = [v for v in drill[1:] if not isinstance(v, list)] if drill else []
                dd = [_num(v) for v in raw] if len(raw) == 1 and re.fullmatch(r"-?\d+(\.\d+)?", str(raw[0])) else []
                off = find(drill, "offset") if drill else None
                rot = _num(at[3]) % 360 if at is not None and len(at) > 3 else 0.0
                if not num or shape not in ("circle", "oval", "rect") or len(dd) != 1 or off is not None \
                        or sorted(layers) != ["*.Cu", "*.Mask"] or m is None or rot % 90 > 1e-6:
                    add("LANDPATTERN", f"{fname}: {what} thru_hole: only a numbered circle/oval/rect pad with "
                        "one round centred drill, layers *.Cu *.Mask, an explicit mask margin and an "
                        "orthogonal rotation is representable")
                    continue
                x, y, w, h = _num(at[1]), _num(at[2]), _num(size[1]), _num(size[2])
                if round(rot) % 180 == 90:
                    w, h = h, w
                r = None if shape in fpgen.ROUND else 0.0
                pads.append({"num": num, "x": x, "y": y, "cu": (w, h), "shape": shape, "r": r})
                # layer policy (2f0dbd5 review 3): (remove_unused_layers yes)
                # drops the inner lands KiCad would otherwise flash; the
                # record always declares them, so that pad mismatches it.
                # keep_end_layers / zone_layer_connections are not representable.
                rul = find(node, "remove_unused_layers")
                if find(node, "keep_end_layers") is not None or find(node, "zone_layer_connections") is not None \
                        or (rul is not None and (len(rul) != 2 or str(rul[1]) not in ("yes", "no"))):
                    add("LANDPATTERN", f"{fname}: {what} thru_hole: keep_end_layers / zone_layer_connections "
                        "are not representable (the record's inner-layer policy is lands on every layer)")
                inner = not (rul is not None and str(rul[1]) == "yes")
                feats += fpgen.pth_features(shape, x, y, w, h, r, _num(m[1]), dd[0], inner)
                continue
            if kind != "smd":
                add("LANDPATTERN", f"{fname}: {what} is {kind}; only smd pads, plated round-hole lands and "
                    "npth alignment holes are representable in a land_pattern record")
                continue
            if shape not in fpgen.SHAPES:
                add("LANDPATTERN", f"{fname}: {what} shape {shape}: only {fpgen.SHAPES} are representable")
                continue
            if set(layers) - set(PAD_LAYERS) or len(set(layers)) != len(layers):
                add("LANDPATTERN", f"{fname}: {what} layers {layers}: only {PAD_LAYERS}, each once")
                continue
            at, size = find(node, "at"), find(node, "size")
            x, y = _num(at[1]), _num(at[2])
            rot = _num(at[3]) % 360 if len(at) > 3 else 0.0
            w, h = _num(size[1]), _num(size[2])
            if min(abs(rot - a) for a in (0, 90, 180, 270, 360)) > 1e-6:
                add("LANDPATTERN", f"{fname}: {what} rotated {rot:g} deg; "
                    "only 0/90/180/270 are representable against the maker drawing")
                continue
            if round(rot) % 180 == 90:
                w, h = h, w
            if num and "F.Cu" not in layers:
                add("LANDPATTERN", f"{fname}: numbered pad {num} has no F.Cu (layers {layers}): "
                    "a paste/mask-only pad is not a land")
                continue
            if not num and len(layers) != 1 or not num and layers[0] == "F.Cu":
                add("LANDPATTERN", f"{fname}: unnumbered pad at ({x}, {y}) on {layers}: an unnumbered pad "
                    "is one declared F.Mask opening or one F.Paste window, nothing else")
                continue
            mm = pm = None
            if "F.Mask" in layers:
                m = find(node, "solder_mask_margin")
                if m is None:
                    add("LANDPATTERN", f"{fname}: {what}: implicit solder-mask margin (board default); "
                        "the land pattern fixes it, so it must be explicit")
                    continue
                mm = _num(m[1])
            if "F.Paste" in layers:
                p = find(node, "solder_paste_margin")
                if p is None or find(node, "solder_paste_margin_ratio") is not None:
                    add("LANDPATTERN", f"{fname}: {what}: implicit or ratio paste margin; must be an "
                        "explicit solder_paste_margin")
                    continue
                pm = _num(p[1])
            rr = find(node, "roundrect_rratio")
            r = (_num(rr[1]) * min(w, h)) if (shape == "roundrect" and rr) else \
                (None if shape in fpgen.ROUND else 0.0)
            if shape == "circle" and abs(w - h) > 1e-9:
                add("LANDPATTERN", f"{fname}: {what} circle with unequal size {w} x {h}")
                continue
            # a clipped corner (e9a27b4 review 4): roundrect with rratio 0,
            # one corner, chamfer_ratio of the short side, unrotated
            chf, chr_, ch = find(node, "chamfer"), find(node, "chamfer_ratio"), None
            if chf is not None or chr_ is not None:
                corners = [str(v) for v in (chf or [])[1:]]
                ratio = _num(chr_[1]) if chr_ is not None and len(chr_) > 1 else 0.0
                if shape != "roundrect" or (r or 0.0) > 1e-9 or len(corners) != 1 \
                        or corners[0] not in fpgen.CHAMFER_CORNERS or not ratio > 0 or abs(rot) > 1e-6:
                    add("LANDPATTERN", f"{fname}: {what} chamfer {corners} ratio {ratio} on {shape} "
                        f"r {r} rot {rot:g}: only one clipped corner on an unrotated square-cornered land "
                        "is representable")
                    continue
                ch = (corners[0], fpgen.R(ratio * min(w, h)))
                shape, r = "rect", 0.0
            if num:
                pads.append({"num": num, "x": x, "y": y, "cu": (w, h), "shape": shape, "r": r, "chamfer": ch})
            feats += fpgen.pad_features(shape, x, y, w, h, r, layers, mm, pm, ch)
    return pads, feats, zones


def _close(a, b):
    return all(abs(p - q) <= LP_TOL for p, q in zip(a, b))


def _same_feat(a, b):
    if a[0] != b[0] or a[5] != b[5] or not _close(a[1:5], b[1:5]):
        return False
    if len(a) > 7 or len(b) > 7:  # chamfer (corner, leg, margin)
        if len(a) != len(b) or a[7][0] != b[7][0] or not _close(a[7][1:], b[7][1:]):
            return False
    return (a[6] is None and b[6] is None) or (a[6] is not None and b[6] is not None and abs(a[6] - b[6]) <= LP_TOL)


HOLD_OWNERS = ("hw-electronics", "hw-mechanical", "hw-firmware", "hw-ux", "hw-lead")
HOLD_GATES = ("phase 2 layout", "phase 2 placement", "fabrication readiness", "first article")
# a hold verified on the built board (lead ruling, #10: names-only pin
# numbering, switch orientation) is held until "first article" and says how
# in verify_at (e.g. "first-article X-ray or continuity"); verify_at only there
FIRST_ARTICLE = "first article"
DEV_ID = re.compile(r"^LIB-DEV-[A-Z0-9]+(?:-[A-Z0-9]+)*$")
SHA256 = re.compile(r"^[0-9a-f]{64}$")


def _page_count(doc):
    n = doc.get("pages") if isinstance(doc, dict) else None
    return n if isinstance(n, int) and not isinstance(n, bool) and n >= 1 else None


def _is_page(v):
    return isinstance(v, int) and not isinstance(v, bool) and v >= 1


def _uses_paste_none(lp):
    pads = lp.get("pads") if isinstance(lp.get("pads"), list) else []
    return lp.get("paste") == "none" or any(isinstance(s, dict) and s.get("paste") == "none" for s in pads)


def paste_note_binding(fname, lp, docs, add):
    """31d91a0 review F1: a no-paste citation is bound to THIS footprint's
    land document and exact revision, and to an approval registered with
    that document in datasheets.yaml (``no_paste: [{footprint, page,
    rev}]``), so a valid citation copied from another footprint, or one with
    a wrong revision, never removes a stencil.  The page must lie within the
    document's recorded page count (a missing count fails)."""
    pn = lp.get("paste_note")
    if not _uses_paste_none(lp):
        if pn is not None:
            add("LANDPATTERN", f"{fname}: paste_note present but no pad uses paste none")
        return
    if not isinstance(pn, dict):
        return  # fpgen.expand reports the untyped citation
    pdoc, prev, ppg = pn.get("document"), pn.get("rev"), pn.get("page")
    if pdoc != lp.get("document"):
        add("LANDPATTERN", f"{fname}: paste_note document {pdoc!r} is not this footprint's land document "
            f"{lp.get('document')!r}: a no-paste instruction is cited from the footprint's own drawing")
    if prev != lp.get("rev"):
        add("LANDPATTERN", f"{fname}: paste_note revision {prev!r} != the land drawing revision {lp.get('rev')!r}")
    pd = docs.get(str(pdoc))
    if pd is None:
        add("LANDPATTERN", f"{fname}: paste_note document {pdoc!r} not in datasheets.yaml")
        return
    n = _page_count(pd)
    if n is None:
        add("LANDPATTERN", f"{fname}: paste_note document {pdoc} has no valid page count (pages:)")
    elif not _is_page(ppg) or ppg > n:
        add("LANDPATTERN", f"{fname}: paste_note page {ppg!r} beyond {pdoc}'s {n} pages")
    if not isinstance(prev, str) or not prev.strip() or prev not in str(pd.get("doc", "")):
        add("LANDPATTERN", f"{fname}: paste_note revision {prev!r} is not the revision registered for "
            f"{pdoc} in datasheets.yaml ({pd.get('doc')!r})")
    appr = pd.get("no_paste")
    ok = isinstance(appr, list) and any(
        isinstance(a, dict) and set(a) == {"footprint", "page", "rev"} and a["footprint"] == fname
        and a["page"] == ppg and a["rev"] == prev for a in appr)
    if not ok:
        add("LANDPATTERN", f"{fname}: paste_note has no approved no-paste instruction for this footprint: "
            f"datasheets.yaml {pdoc} needs no_paste: [{{footprint: {fname}, page: {ppg}, rev: {prev!r}}}]")


def check_holds(fname, holds, add):
    """-> the valid holds.  Each is exactly {id, what, owner, until} of
    non-blank strings (a YAML boolean is not an owner), owner a hw-* role
    and until a named gate (31d91a0 review F2)."""
    if not isinstance(holds, list):
        add("LANDPATTERN", f"{fname}: holds must be a list of {{{', '.join(HOLD_KEYS)}}}")
        return []
    good = []
    for h in holds:
        want = set(HOLD_KEYS) | ({"verify_at"} if isinstance(h, dict) and h.get("until") == FIRST_ARTICLE else set())
        if not isinstance(h, dict) or set(h) != want or any(
                not isinstance(h[k], str) or not h[k].strip() for k in want):
            add("LANDPATTERN", f"{fname}: holds must be a list of {{{', '.join(HOLD_KEYS)}}} "
                f"(non-blank strings; plus verify_at exactly when until is {FIRST_ARTICLE!r}), got {h!r}")
            continue
        if h["owner"] not in HOLD_OWNERS or h["until"] not in HOLD_GATES:
            add("LANDPATTERN", f"{fname}: holds {h['id']}: owner {h['owner']!r} must be one of {HOLD_OWNERS} "
                f"and until {h['until']!r} one of {HOLD_GATES}")
            continue
        if h["id"].startswith("LIB-DEV") and (not DEV_ID.match(h["id"]) or h["until"] != "fabrication readiness"):
            add("LANDPATTERN", f"{fname}: holds {h['id']}: a deviation hold is LIB-DEV-<ID> until "
                "fabrication readiness")
            continue
        good.append(h)
    return good


REG_OPEN = {"id", "footprint", "status", "owner", "until"}
REG_OPEN_DEV = REG_OPEN | {"document", "page", "land_sha256"}
REG_CLEARED = REG_OPEN | {"cleared_by", "land_sha256", "note"}
REG_CLEARED_DEV = REG_CLEARED | {"document", "page"}
LEAD_ISSUE = 10
REPO = "sslivins/thermostat"
CLEAR_LINE = re.compile(r"^CLEAR-HOLD: (\S+) land_sha256=([0-9a-f]{64})[ \t]*$", re.M)


def _cleared_by_ok(cb):
    """{issue: 10, comment: <positive int>}: the authorised #10 comment that
    carries the CLEAR-HOLD line.  Nothing else clears a hold."""
    return isinstance(cb, dict) and set(cb) == {"issue", "comment"} and cb["issue"] == LEAD_ISSUE \
        and isinstance(cb["comment"], int) and not isinstance(cb["comment"], bool) and cb["comment"] > 0


def registry_keys(text):
    """every (id, footprint) a holds registry text lists, any schema the
    registry has had (deviations.yaml schema 1 open/resolved; holds.yaml
    schema 2 open/cleared; schema 3 holds with status)"""
    d = yaml.safe_load(text)
    keys = set()
    if not isinstance(d, dict):
        return keys
    for k in ("open", "resolved", "cleared", "holds"):
        for e in d.get(k) or []:
            if isinstance(e, dict) and isinstance(e.get("id"), str) and isinstance(e.get("footprint"), str):
                keys.add((e["id"], e["footprint"]))
    return keys


def git_hold_baseline(lib):
    """fbb4b40 review 1 (lead ruling): the holds that may never disappear.
    The union of every registry state from the merge base with origin/main
    through every branch commit that touched it (holds.yaml, or its earlier
    name deviations.yaml), so a hold registered and later deleted on the
    branch is caught as well.  Returns (keys, error); fail-closed on any git
    failure."""
    import subprocess
    lib = pathlib.Path(lib).resolve()

    cwd = [lib]  # becomes the top level: pathspecs are relative to -C

    def git(*a):
        r = subprocess.run(["git", "-C", str(cwd[0]), *a], capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError(f"git {' '.join(a)}: {(r.stderr or r.stdout).strip()[-200:]}")
        return r.stdout
    try:
        top = pathlib.Path(git("rev-parse", "--show-toplevel").strip()).resolve()
        rel = lib.relative_to(top).as_posix()
        cwd[0] = top
        base = git("merge-base", "HEAD", "origin/main").strip()
        paths = [f"{rel}/holds.yaml", f"{rel}/deviations.yaml"]
        revs = [base] + git("rev-list", f"{base}..HEAD", "--", *paths).split()
    except (RuntimeError, ValueError, OSError) as e:
        return None, f"hold baseline unavailable ({e}); CI needs the full history and origin/main"
    keys = set()
    for rev in revs:
        for p in paths:
            try:
                keys |= registry_keys(git("show", f"{rev}:{p}"))
            except RuntimeError:
                continue  # the file did not exist at that revision
    return {"base": base, "revisions": len(revs), "keys": sorted(keys)}, None


AUTH_LINE = re.compile(r"^AUTHORISER-CHANGE: (add|remove) ([A-Za-z0-9][A-Za-z0-9-]*)[ \t]*$", re.M)


def parse_authorisers(text):
    """hold_authorisers.yaml text -> (set of logins, changes list) or
    (None, None) when the file is not schema 1 with a non-empty list"""
    d = strictyaml.load(text) if text is not None else None
    if not isinstance(d, dict) or d.get("schema") != 1 or not set(d) <= {"schema", "authorisers", "changes"} \
            or not isinstance(d.get("authorisers"), list) or not d["authorisers"] \
            or any(not isinstance(x, str) or not x.strip() for x in d["authorisers"]):
        return None, None
    return {x.strip() for x in d["authorisers"]}, d.get("changes", [])


def load_authorisers(lib):
    p = pathlib.Path(lib) / "hold_authorisers.yaml"
    return parse_authorisers(p.read_text() if p.exists() else None)[0]


def git_authoriser_baseline(lib):
    """738580e review 1 (lead ruling): approvers are read from the merge base
    with origin/main only; edits on the PR head count only through an
    authorised AUTHORISER-CHANGE comment (effective_authorisers).  The file
    is anchored on main (#16); a merge base without it FAILS CLOSED (ffc7e9c
    review 1: a candidate-selected first allowlist is not a trust root, so
    branch commits are never consulted).  -> (sorted logins, error)."""
    import subprocess
    lib = pathlib.Path(lib).resolve()

    def git(cwd, *a):
        r = subprocess.run(["git", "-C", str(cwd), *a], capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError(f"git {' '.join(a)}: {(r.stderr or r.stdout).strip()[-200:]}")
        return r.stdout
    try:
        top = pathlib.Path(git(lib, "rev-parse", "--show-toplevel").strip()).resolve()
        path = f"{lib.relative_to(top).as_posix()}/hold_authorisers.yaml"
        base = git(top, "merge-base", "HEAD", "origin/main").strip()
    except (RuntimeError, ValueError, OSError) as e:
        return None, f"approver baseline unavailable ({e}); CI needs the full history and origin/main"
    try:
        text = git(top, "show", f"{base}:{path}")
    except RuntimeError:
        return None, (f"approver baseline: hold_authorisers.yaml is absent at the merge base {base[:12]}; "
                      "approvers come only from main (fail closed; branch commits are not a trust root)")
    s, _ = parse_authorisers(text)
    if s is None:
        return None, f"approver baseline: hold_authorisers.yaml at the merge base {base[:12]} is invalid"
    return sorted(s), None


def effective_authorisers(lib, baseline, fetch, add):
    """the approver set the hold and consignment checks use: the baseline
    (merge base) set, plus each head-side addition or removal that an
    AUTHORISER-CHANGE: add|remove <login> line authorises, in a #10 comment
    (listed under changes:) by a BASELINE approver, verified through the
    API.  An unauthorised edit is a finding and is ignored.  None (no
    baseline, invalid file) fails every clear and policy change closed."""
    C = "AUTHORISERS"
    if baseline is None:
        add(C, "hold_authorisers.yaml: no approver baseline (merge base) supplied: approvers are read only "
            "from the merge base, so every clear and policy change fails")
        return None
    base = set(baseline)
    p = pathlib.Path(lib) / "hold_authorisers.yaml"
    head, ch = parse_authorisers(p.read_text() if p.exists() else None)
    if head is None:
        add(C, "hold_authorisers.yaml missing or invalid (schema: 1, authorisers: [logins], changes: [...])")
        return base
    if not isinstance(ch, list) or any(not _cleared_by_ok(c) for c in ch):
        add(C, f"hold_authorisers.yaml: changes must be a list of {{issue: {LEAD_ISSUE}, comment: <id>}}, "
            f"got {ch!r}")
        ch = []
    want = [("add", x) for x in sorted(head - base)] + [("remove", x) for x in sorted(base - head)]
    if not want:
        return base
    lines, why = set(), []
    for c in ch:
        cid = c["comment"]
        if fetch is None:
            why.append(f"no verification source for comment {cid}")
            continue
        try:
            r = fetch(cid)
        except Exception as x:  # noqa: BLE001 -- any lookup failure leaves the edit unauthorised
            why.append(f"comment {cid}: GitHub API lookup failed ({type(x).__name__}: {str(x)[:120]})")
            continue
        if not isinstance(r, dict) or str(r.get("id")) != str(cid):
            why.append(f"comment {cid}: unreadable or wrong response")
            continue
        if not str(r.get("issue_url", "")).endswith(f"/repos/{REPO}/issues/{LEAD_ISSUE}"):
            why.append(f"comment {cid} is not on {REPO}#{LEAD_ISSUE}")
            continue
        login = (r.get("user") or {}).get("login") if isinstance(r.get("user"), dict) else None
        if login not in base:
            why.append(f"comment {cid} author {login!r} is not a merge-base approver")
            continue
        lines |= set(AUTH_LINE.findall(str(r.get("body") or "")))
    eff = set(base)
    for op, who in want:
        if (op, who) in lines:
            (eff.add if op == "add" else eff.discard)(who)
        else:
            add(C, f"hold_authorisers.yaml: {op} {who!r} differs from the merge-base approvers {sorted(base)} "
                f"without an authorised 'AUTHORISER-CHANGE: {op} {who}' comment: ignored"
                + (f" ({'; '.join(why)})" if why else ""))
    if not eff:
        add(C, "hold_authorisers.yaml: the effective approver list is empty")
        return None
    return eff


def github_comment_fetcher(repo=REPO, token=None):
    """GET /repos/{repo}/issues/comments/{id} with the workflow token
    (read-only); raises on any failure (the caller keeps the hold open)"""
    import urllib.request

    def fetch(cid):
        req = urllib.request.Request(f"https://api.github.com/repos/{repo}/issues/comments/{int(cid)}",
                                     headers={"Accept": "application/vnd.github+json",
                                              "User-Agent": "thermostat-lib-check"})
        if token:
            req.add_header("Authorization", f"Bearer {token}")
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r)
    return fetch


def verify_clear(e, dig, fetch, authorisers):
    """[] when the cleared_by comment authorises exactly this clear: it is a
    comment on issue LEAD_ISSUE of REPO, by an allowlisted author, with the
    line 'CLEAR-HOLD: <id> land_sha256=<digest>' for this id and the land as
    it is now.  Every failure (lookup included) is a finding."""
    cid = e["cleared_by"]["comment"]
    if authorisers is None:
        return ["no effective approver list (merge-base hold_authorisers.yaml)"]
    if fetch is None:
        return [f"no verification source for comment {cid} (GitHub API or recorded response)"]
    try:
        c = fetch(cid)
    except Exception as x:  # noqa: BLE001 -- any lookup failure keeps the hold open
        return [f"comment {cid}: GitHub API lookup failed ({type(x).__name__}: {str(x)[:120]})"]
    out = []
    if not isinstance(c, dict):
        return [f"comment {cid}: unreadable response"]
    if str(c.get("id")) != str(cid):
        out.append(f"comment {cid}: response is comment {c.get('id')}")
    if not str(c.get("issue_url", "")).endswith(f"/repos/{REPO}/issues/{LEAD_ISSUE}"):
        out.append(f"comment {cid} is not on {REPO}#{LEAD_ISSUE} (issue_url {c.get('issue_url')})")
    login = (c.get("user") or {}).get("login") if isinstance(c.get("user"), dict) else None
    if login not in authorisers:
        out.append(f"comment {cid} author {login!r} is not in hold_authorisers.yaml")
    lines = set(CLEAR_LINE.findall(str(c.get("body") or "")))
    if (e["id"], e["land_sha256"]) not in lines:
        out.append(f"comment {cid} has no line 'CLEAR-HOLD: {e['id']} land_sha256={e['land_sha256']}' "
                   f"(found {sorted(lines) or 'none'})")
    if dig is not None and dig != e["land_sha256"]:
        out.append(f"the land is now {dig}, not the cleared {e['land_sha256']}")
    return out

ATTR_CLASS = ("smd", "through_hole")
# tokens that drop a footprint from the placement (pos) files or the BOM:
# only bare test pads and fiducials (no part is placed) may carry them
ATTR_EXCLUDE = ("exclude_from_pos_files", "exclude_from_bom")
POS_EXCLUDE_OK = re.compile(r"(TestPoint_Pad|Fiducial)_[A-Za-z0-9_.-]+")


def bare_pad_exempt(fname, fp):
    """fbb4b40 review 2 (lead ruling): THE one definition of a bare test pad
    or fiducial, shared by placement_attr (static) and lp_plot.placement
    (the pinned kicad-cli pos export).  Exempt iff: the name is on the
    allowlist (POS_EXCLUDE_OK), there is at least one pad, and every pad is
    an smd pad with a positive size on exactly one copper side (F.Cu or
    B.Cu), a mask opening on that side, and no paste.  Returns
    (exempt, why_not)."""
    if not POS_EXCLUDE_OK.fullmatch(fname):
        return False, f"name not on the allowlist {POS_EXCLUDE_OK.pattern}"
    pads = [p for p in find_all(fp, "pad") if isinstance(p, list) and len(p) > 2]
    if not pads:
        return False, "no pads"
    for p in pads:
        num = str(p[1]) or "(unnumbered)"
        if str(p[2]) != "smd":
            return False, f"pad {num} is {p[2]}, not smd"
        size = find(p, "size")
        try:
            w, h = float(size[1]), float(size[2])
        except (TypeError, IndexError, ValueError):
            w = h = 0.0
        if not (w > 0 and h > 0):
            return False, f"pad {num} has no copper geometry (size {size and size[1:]})"
        lay = [str(v) for v in (find(p, "layers") or [])[1:]]
        cu = [x for x in lay if x.endswith(".Cu")]
        if cu not in (["F.Cu"], ["B.Cu"]):
            return False, f"pad {num} copper {cu}: need exactly one of F.Cu / B.Cu"
        side = cu[0][0]
        if f"{side}.Mask" not in lay:
            return False, f"pad {num} has no {side}.Mask opening"
        # e9a27b4 review 3: the mask layer alone is not an opening; the
        # effective aperture (pad size + 2 x the pad's local margin, else the
        # footprint's, else 0) must be positive in both axes
        mm = find(p, "solder_mask_margin") or find(fp, "solder_mask_margin")
        try:
            m = float(mm[1]) if mm else 0.0
        except (TypeError, IndexError, ValueError):
            return False, f"pad {num} solder_mask_margin {mm and mm[1:]} is not a number"
        if not (w + 2 * m > 0 and h + 2 * m > 0):
            return False, (f"pad {num} mask aperture {w + 2 * m:.3f} x {h + 2 * m:.3f} mm "
                           f"(size {w} x {h}, margin {m}) is closed")
        if any(x.endswith(".Paste") or x == "*.Paste" for x in lay) or any(x.startswith("*.") for x in lay):
            return False, f"pad {num} layers {lay}: paste or wildcard layers"
    return True, ""


def placement_attr(fname, fp, require_lp):
    """2f0dbd5 review 2: the footprint's placement attributes.  Exactly one
    class token, and it is the one the pads make it (a plated hole ->
    through_hole, else smd); KiCad otherwise honours whichever it reads last.
    exclude_from_pos_files / exclude_from_bom only on the allowlist
    (POS_EXCLUDE_OK: bare test pads and fiducials, which have only
    smd copper+mask pads and no paste), so a placed part cannot leave the
    pick-and-place file.  Any other attr token (board_only, dnp, ...) fails.
    A bare pad may omit the class; elsewhere a missing class fails in the
    product library only (generated fixture libraries predate the rule)."""
    pads = [p for p in find_all(fp, "pad") if isinstance(p, list) and len(p) > 2]
    tht = any(str(p[2]) == "thru_hole" for p in pads)
    want = "through_hole" if tht else "smd"
    attrs = [a for a in fp if isinstance(a, list) and a and a[0] == "attr"]
    toks = [str(a) for at in attrs for a in at[1:]]
    shown = " ".join(toks) or None
    cls = [a for a in toks if a in ATTR_CLASS]
    exc = [a for a in toks if a in ATTR_EXCLUDE]
    other = [a for a in toks if a not in ATTR_CLASS + ATTR_EXCLUDE]
    out = []
    if len(attrs) > 1 or len(set(toks)) != len(toks):
        out.append(f"{fname}: attr {shown}: one attr list, each token once")
    if other:
        out.append(f"{fname}: attr {shown}: tokens {other} are not allowed (only one of {list(ATTR_CLASS)}, "
                   "plus the exclusions for an allowlisted bare pad)")
    bare, why = bare_pad_exempt(fname, fp)
    if exc and not bare:
        out.append(f"{fname}: attr {shown}: {exc} only on an allowlisted bare test pad or fiducial "
                   f"(bare_pad_exempt: {why}); a placed part stays in the placement and BOM outputs")
    if len(cls) > 1:
        out.append(f"{fname}: attr {shown}: more than one placement class; exactly one of {list(ATTR_CLASS)}")
    elif cls and cls[0] != want:
        out.append(f"{fname}: attr {shown} but its pads make it {want}")
    elif not cls and (tht or (require_lp and not bare)):
        out.append(f"{fname}: attr {shown} but its pads make it {want}")
    return out


def hold_registry(lib, pfps, add, baseline=None, fetch=None, authorisers=None):
    """lib/holds.yaml (schema 3) is the independent, permanent list of every
    footprint hold (fbb4b40 review 1 and the lead's ruling on it):

      * every entry has status open or cleared; an open entry matches a hold
        on the footprint (id, owner, until) and a LIB-DEV entry also pins the
        deviated land (document, page, land_sha256);
      * a hold is never deleted: every (id, footprint) in the baseline
        (git_hold_baseline, or the fixture's) must still be listed;
      * status cleared needs cleared_by {issue: 10, comment: N} where comment
        N, fetched from the GitHub API (or a recorded response in fixtures),
        is on #10, is by an author in hold_authorisers.yaml and carries
        'CLEAR-HOLD: <id> land_sha256=<digest>' for this id and the land as
        it is now.  A lookup failure fails.  Only then may the footprint drop
        the hold (and its deviation)."""
    p = lib / "holds.yaml"
    if not p.exists():
        add("LANDPATTERN", "holds.yaml missing: the hold registry is required")
        return
    d = strictyaml.load(p.read_text())
    rows = d.get("holds") if isinstance(d, dict) else None
    if not isinstance(d, dict) or d.get("schema") != 3 or set(d) != {"schema", "holds"} \
            or not isinstance(rows, list):
        add("LANDPATTERN", "holds.yaml: need schema: 3, holds: [...] (each entry status open|cleared)")
        return
    if baseline is None:
        add("LANDPATTERN", "holds.yaml: no hold baseline (merge base) supplied: deletions cannot be "
            "ruled out, so the registry check fails")
    seen = set()
    reg_open = set()
    for e in rows:
        st = e.get("status") if isinstance(e, dict) else None
        dev_id = isinstance(e, dict) and isinstance(e.get("id"), str) and e["id"].startswith("LIB-DEV")
        if st == "open":
            keys = REG_OPEN_DEV if dev_id else REG_OPEN
        elif st == "cleared":
            keys = REG_CLEARED_DEV if dev_id else REG_CLEARED
        else:
            add("LANDPATTERN", f"holds.yaml: entry status must be open or cleared, got {e!r}")
            continue
        if e.get("until") == FIRST_ARTICLE:
            keys = keys | {"verify_at"}
        if set(e) != keys or any(not isinstance(e[k], str) or not e[k].strip() for k in ("id", "footprint")) \
                or ("verify_at" in keys and (not isinstance(e["verify_at"], str) or not e["verify_at"].strip())):
            add("LANDPATTERN", f"holds.yaml {st}: entry must be {sorted(keys)}, got {e!r}")
            continue
        if dev_id and not DEV_ID.match(e["id"]):
            add("LANDPATTERN", f"holds.yaml {st}: {e['id']}: a deviation must be LIB-DEV-<ID>")
            continue
        key = (e["id"], e["footprint"])
        if key in seen:
            add("LANDPATTERN", f"holds.yaml: {e['id']} on {e['footprint']} listed more than once")
        seen.add(key)
        ent = pfps.get(e["footprint"])
        if not isinstance(ent, dict):
            add("LANDPATTERN", f"holds.yaml {st} {e['id']}: footprint {e['footprint']} not in provenance.yaml")
            continue
        lp = ent.get("land_pattern") if isinstance(ent.get("land_pattern"), dict) else {}
        try:
            dig = fpgen.land_digest(lp) if lp else None
        except (KeyError, TypeError, ValueError):
            dig = None  # land_pattern() reports the unreadable record
        dev = lp.get("deviation")
        on_fp = {h.get("id"): h for h in (ent.get("holds") or []) if isinstance(h, dict)}
        tag = f"holds.yaml {st} {e['id']} ({e['footprint']})"
        if st == "open":
            reg_open.add(key)
            h = on_fp.get(e["id"])
            if h is None:
                add("LANDPATTERN", f"{tag}: open hold not on the footprint: a hold clears only by status "
                    "cleared with cleared_by an authorised #10 CLEAR-HOLD comment")
            elif (h.get("owner"), h.get("until"), h.get("verify_at")) != (e["owner"], e["until"], e.get("verify_at")):
                add("LANDPATTERN", f"{tag}: the footprint hold's owner/until/verify_at {h.get('owner')!r}/"
                    f"{h.get('until')!r}/{h.get('verify_at')!r} differ from the registry")
            if dev_id:
                if not isinstance(dev, dict) or dev.get("id") != e["id"]:
                    add("LANDPATTERN", f"{tag}: open deviation not recorded on the footprint (deviation and "
                        "LIB-DEV hold of the same id)")
                if e["until"] != "fabrication readiness":
                    add("LANDPATTERN", f"{tag}: a deviation is held until 'fabrication readiness'")
                if (lp.get("document"), lp.get("page")) != (e["document"], e["page"]):
                    add("LANDPATTERN", f"{tag}: the land record cites {lp.get('document')} p{lp.get('page')}, "
                        f"the open deviation {e['document']} p{e['page']}")
                if dig is not None and dig != e["land_sha256"]:
                    add("LANDPATTERN", f"{tag}: the deviated land changed (land_sha256 {dig}); "
                        "a changed deviated land is re-recorded and reviewed")
            continue
        if not _cleared_by_ok(e["cleared_by"]):
            add("LANDPATTERN", f"{tag}: cleared_by must be {{issue: {LEAD_ISSUE}, comment: <comment id>}}, "
                f"got {e['cleared_by']!r}: the hold stays open")
        else:
            for m in verify_clear(e, dig, fetch, authorisers):
                add("LANDPATTERN", f"{tag}: clear not authorised: {m}: the hold stays open")
        if e["id"] in on_fp or (dev_id and dev is not None):
            add("LANDPATTERN", f"{tag}: cleared but the footprint still carries the hold or its deviation")
        if not isinstance(e["note"], str) or not e["note"].strip():
            add("LANDPATTERN", f"{tag}: note missing")
    if baseline is not None:
        for hid, fp in sorted(set(map(tuple, baseline)) - seen):
            add("LANDPATTERN", f"holds.yaml: hold {hid} on {fp} is in the baseline (merge base or a branch "
                "commit) but no longer listed: holds are never deleted, they move to status cleared")
    for fname, ent in sorted(pfps.items()):
        for h in (ent.get("holds") or []) if isinstance(ent.get("holds"), list) else []:
            if isinstance(h, dict) and (h.get("id"), fname) not in reg_open:
                add("LANDPATTERN", f"{fname}: hold {h.get('id')!r} not registered as open in holds.yaml")
        lp = ent.get("land_pattern")
        dev = lp.get("deviation") if isinstance(lp, dict) else None
        if isinstance(dev, dict) and (dev.get("id"), fname) not in reg_open:
            add("LANDPATTERN", f"{fname}: deviation {dev.get('id')!r} not registered as open in holds.yaml")


POLICY_FIELDS = ("status", "maker", "distributor", "ruling")
POLICY_LINE = re.compile(r"^POLICY-CHANGE: (\S+) (status|maker|distributor|ruling)=(.+?)[ \t]*$", re.M)


def policy_states(text):
    """critical.yaml text -> {MPN: {status, maker, distributor, ruling}}
    (the fields the consignment policy protects; an entry without status
    is active, the form it had before the field existed)"""
    d = strictyaml.load(text)
    g = d.get("consigned") if isinstance(d, dict) else None
    out = {}
    for mpn, e in (g.items() if isinstance(g, dict) else []):
        e = e if isinstance(e, dict) else {}
        out[str(mpn)] = {k: e.get(k, "active" if k == "status" else None) for k in POLICY_FIELDS}
    return out


def git_policy_baseline(lib):
    """1cf360b review 1 (lead ruling): the reference state of every consigned
    entry: the merge base with origin/main if it has the entry, else the
    first branch commit that has it.  -> ({MPN: state}, error); fail-closed."""
    import subprocess
    lib = pathlib.Path(lib).resolve()

    def git(cwd, *a):
        r = subprocess.run(["git", "-C", str(cwd), *a], capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError(f"git {' '.join(a)}: {(r.stderr or r.stdout).strip()[-200:]}")
        return r.stdout
    try:
        top = pathlib.Path(git(lib, "rev-parse", "--show-toplevel").strip()).resolve()
        path = f"{lib.relative_to(top).as_posix()}/critical.yaml"
        base = git(top, "merge-base", "HEAD", "origin/main").strip()
        revs = [base] + git(top, "rev-list", "--reverse", f"{base}..HEAD", "--", path).split()
    except (RuntimeError, ValueError, OSError) as e:
        return None, f"consignment policy baseline unavailable ({e}); CI needs the full history and origin/main"
    ref = {}
    for rev in revs:
        try:
            states = policy_states(git(top, "show", f"{rev}:{path}"))
        except RuntimeError:
            continue  # the file did not exist at that revision
        for mpn, st in states.items():
            ref.setdefault(mpn, st)
    return ref, None


def consign_policy(lib, baseline, fetch, add, authorisers=None):
    """critical.yaml consigned: is merge-base protected (1cf360b review 1 and
    the lead's ruling): an entry is never deleted, and a protected field that
    differs from the reference state needs an authorised POLICY-CHANGE line."""
    C = "CONSIGN_POLICY"
    p = lib / "critical.yaml"
    d = strictyaml.load(p.read_text()) if p.exists() else None
    g = d.get("consigned") if isinstance(d, dict) else None
    if not isinstance(g, dict):
        g = {}  # lib_catalog CATALOG_SUPPLY reports the missing map; baseline entries fail below
    if baseline is None:
        add(C, "critical.yaml consigned: no policy baseline (merge base) supplied: deletions and changes "
            "cannot be ruled out, so the policy check fails")
        baseline = {}
    for mpn in sorted(set(baseline) - set(map(str, g))):
        add(C, f"critical.yaml consigned: {mpn} is in the policy baseline but no longer listed: entries are "
            "never deleted (status: removed with an authorised POLICY-CHANGE comment)")
    for mpn, e in g.items():
        mpn = str(mpn)
        if not isinstance(e, dict):
            add(C, f"consigned {mpn}: entry must be a map")
            continue
        bad = [k for k in POLICY_FIELDS if not isinstance(e.get(k), str) or not e[k].strip()]
        if bad:
            add(C, f"consigned {mpn}: {bad} must be non-empty strings (got "
                f"{ {k: e.get(k) for k in bad} }); a YAML boolean or number is not a policy value")
            continue
        if e["status"] not in ("active", "removed"):
            add(C, f"consigned {mpn}: status {e['status']!r} is not active or removed")
        ch = e.get("changes")
        if not isinstance(ch, list) or any(not _cleared_by_ok(c) for c in ch):
            add(C, f"consigned {mpn}: changes must be a list of {{issue: {LEAD_ISSUE}, comment: <id>}}, got {ch!r}")
            continue
        ref = baseline.get(mpn)
        if ref is None:
            continue  # new on this commit: it becomes its own reference
        diff = [k for k in POLICY_FIELDS if e[k] != ref.get(k)]
        if not diff:
            continue
        lines, why = set(), []
        if authorisers is None:
            why.append("no effective approver list (merge-base hold_authorisers.yaml)")
        for c in ch if authorisers is not None else []:
            cid = c["comment"]
            if fetch is None:
                why.append(f"no verification source for comment {cid}")
                continue
            try:
                r = fetch(cid)
            except Exception as x:  # noqa: BLE001 -- any lookup failure keeps the change unauthorised
                why.append(f"comment {cid}: GitHub API lookup failed ({type(x).__name__}: {str(x)[:120]})")
                continue
            if not isinstance(r, dict) or str(r.get("id")) != str(cid):
                why.append(f"comment {cid}: unreadable or wrong response")
                continue
            if not str(r.get("issue_url", "")).endswith(f"/repos/{REPO}/issues/{LEAD_ISSUE}"):
                why.append(f"comment {cid} is not on {REPO}#{LEAD_ISSUE}")
                continue
            login = (r.get("user") or {}).get("login") if isinstance(r.get("user"), dict) else None
            if login not in authorisers:
                why.append(f"comment {cid} author {login!r} is not in hold_authorisers.yaml")
                continue
            lines |= {(m, f, v.strip()) for m, f, v in POLICY_LINE.findall(str(r.get("body") or ""))}
        for k in diff:
            if (mpn, k, e[k]) not in lines:
                add(C, f"consigned {mpn}: {k} {e[k]!r} differs from the reference {ref.get(k)!r} without an "
                    f"authorised 'POLICY-CHANGE: {mpn} {k}={e[k]}' comment"
                    + (f" ({'; '.join(why)})" if why else ""))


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
    # every cited page exists in it (datasheets.yaml pages: from pdfinfo)
    doc = docs.get(str(lp["document"])) if docs is not None else None
    if docs is not None and doc is None:
        add("LANDPATTERN", f"{fname}: document {lp['document']!r} not in datasheets.yaml")
    for k in ("page", "stencil_page"):
        if k not in lp:
            continue
        if isinstance(lp[k], bool) or not isinstance(lp[k], int) or lp[k] < 1:
            add("LANDPATTERN", f"{fname}: {k} {lp[k]!r} is not a page number")
        elif docs is not None and doc is not None:
            n = doc.get("pages") if isinstance(doc, dict) else None
            if isinstance(n, bool) or not isinstance(n, int) or n < 1:
                add("LANDPATTERN", f"{fname}: document {lp['document']} has no page count (pages:)")
            elif lp[k] > n:
                add("LANDPATTERN", f"{fname}: {k} {lp[k]} beyond {lp['document']}'s {n} pages")
    if docs is not None:
        paste_note_binding(fname, lp, docs, add)
    try:
        want = fpgen.expand(lp)
        want_f = fpgen.features(lp)
        want_ko = fpgen.keepouts(lp)
    except (KeyError, TypeError, ValueError) as e:
        add("LANDPATTERN", f"{fname}: land_pattern unreadable: {e}")
        return
    # holds: every paste hold needs an owned PASTE hold record; an open hold
    # fails a frozen library (and therefore fab eligibility)
    raw_holds = ent.get("holds") or []
    holds = check_holds(fname, raw_holds, add)
    # a land not taken from the maker (lead ruling: IPC-7351B when the maker
    # document is unobtainable) is a recorded deviation {id LIB-DEV-<ID>,
    # basis, calc} with an owned hold of the same id, so it blocks fab
    # eligibility; holds.yaml lists it independently (registry check)
    dev = lp.get("deviation")
    if dev is not None:
        if not isinstance(dev, dict) or set(dev) != {"id", "basis", "calc"} or any(
                not isinstance(dev[k], str) or not dev[k].strip() for k in dev) \
                or not DEV_ID.match(dev["id"]):
            add("LANDPATTERN", f"{fname}: deviation must be {{id: LIB-DEV-<ID>, basis, calc}} (non-blank strings)")
        elif not any(h["id"] == dev["id"] for h in holds):
            add("LANDPATTERN", f"{fname}: deviation {dev['id']} has no owned hold of the same id")
    for h in holds:
        if h["id"].startswith("LIB-DEV") and not (isinstance(dev, dict) and dev.get("id") == h["id"]):
            add("LANDPATTERN", f"{fname}: hold {h['id']} has no deviation of the same id")
    if any(p["hold"] for p in want) and not any(str(h.get("id", "")).startswith("PASTE") for h in holds):
        add("LANDPATTERN", f"{fname}: paste held on pads {[p['num'] for p in want if p['hold']]} "
            "without an owned PASTE hold record")
    if frozen:
        for h in holds:
            add("LIB_HOLD", f"{fname}: open hold {h.get('id')} ({h.get('what')}; owner {h.get('owner')}, "
                f"until {h.get('until')}) in a frozen library")
    pads, feats, zones = fp_geometry(fp, fname, add)
    # numbered copper: number, centre, size, shape, radius
    left = list(pads)
    for w in [p for p in want if not p.get("npth")]:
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
    # every plotted feature on every fab layer: layer, centre, size, shape
    # and corner radius, both directions (mask openings, paste windows)
    left = list(feats)
    for w in want_f:
        hit = next((h for h in left if _same_feat(h, w)), None)
        if hit is None:
            add("LANDPATTERN", f"{fname}: {w[0]} {w[5]} at ({w[1]}, {w[2]}) {w[3]} x {w[4]} r {w[6]} "
                f"per {ref} not in footprint")
        else:
            left.remove(hit)
    for h in left:
        add("LANDPATTERN", f"{fname}: {h[0]} {h[5]} at ({h[1]}, {h[2]}) {h[3]} x {h[4]} r {h[6]} "
            f"not in {ref}")
    # keep-outs: exactly the declared ones
    left = list(zones)
    for k in want_ko:
        hit = next((z for z in left if z["layers"] == k["layers"] and z["rules"] == k["rules"]
                    and len(z["polygon"]) == len(k["polygon"])
                    and all(_close(a, b) for a, b in zip(z["polygon"], k["polygon"]))), None)
        if hit is None:
            add("LANDPATTERN", f"{fname}: declared keep-out {k['name']!r} ({k['layers']}, {k['rules']}) "
                "missing or different in the footprint")
        else:
            left.remove(hit)
    for z in left:
        add("LANDPATTERN", f"{fname}: keep-out zone {z['name']!r} on {z['layers']} not declared in {ref}")

PIN_NAME_BAD = re.compile(r"^(?:True|False|None|[-+]?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?)$")
ROLE = re.compile(r"^([AK])\d*$")


def _triangles(sym):
    """closed axis-aligned triangles in the drawing: [(axis, base, tip)],
    axis 0 = points along x, 1 = along y; base/tip are coordinates on it"""
    out = []
    for u in find_all(sym, "symbol"):
        for pl in find_all(u, "polyline"):
            pts = [(float(p[1]), float(p[2])) for p in find_all(find(pl, "pts") or [], "xy")]
            if len(pts) != 4 or not _close(pts[0], pts[3]):
                continue
            a, b, c = pts[:3]
            for (p, q), tip in (((a, b), c), ((b, c), a), ((a, c), b)):
                for ax in (0, 1):
                    o = 1 - ax
                    if (_close([p[ax]], [q[ax]]) and not _close([p[ax]], [tip[ax]])
                            and min(p[o], q[o]) < tip[o] < max(p[o], q[o])):
                        out.append((ax, p[ax], tip[ax], min(p[o], q[o]), max(p[o], q[o])))
    return out


def glyph_polarity(sym):
    """POLARITY (native, survives the generator's retirement): a diode
    glyph's triangle points at the cathode.  Checked per triangle, so one
    reversed arm of an array cannot hide behind the others:
      - a role pin (K, K1, A, A2 ...) lying in the cross-section of one or
        more triangles is judged against each of them: K beyond the tip, A
        behind the base.  A pin in the cross-section of opposed triangles
        on the same axis is a bidirectional (back-to-back) glyph: skipped.
      - a role pin outside every cross-section (the common pin of an
        array, joined by a bus) is judged against every triangle; mixed
        directions there are themselves a contradiction."""
    tris = _triangles(sym)
    if not tris:
        return []
    msgs = []
    for u in find_all(sym, "symbol"):
        for p in find_all(u, "pin"):
            nm = str(find(p, "name")[1])
            m = ROLE.match(nm)
            if not m or str(p[1]) == "no_connect":
                continue
            at = [float(find(p, "at")[1]), float(find(p, "at")[2])]
            cover = [t for t in tris if t[3] - 1e-6 <= at[1 - t[0]] <= t[4] + 1e-6]
            if cover and len({(t[0], (t[2] > t[1]) - (t[2] < t[1])) for t in cover}) > 1:
                continue  # bidirectional pair on this pin's line
            judge = cover or tris
            for ax, b, tp, lo, hi in judge:
                d = (tp > b) - (tp < b)
                x = at[ax] * d
                side = "K" if x > tp * d else "A" if x < b * d else "?"
                if side != m.group(1):
                    msgs.append(f"pin {find(p, 'number')[1]} {nm} is drawn on the "
                                f"{'cathode (tip)' if side == 'K' else 'anode (base)' if side == 'A' else 'body'} "
                                f"side of the diode glyph at {'xy'[1 - ax]}={lo:g}..{hi:g}")
    return msgs

def pin1_cue(fname, fp):
    """PIN1_CUE (31d91a0 review F4): the F.Fab orientation cue (the
    diagonal chamfer line of the body outline) lies on pin 1's side of the
    footprint origin on every axis where pin 1 is off-centre.  Read from the
    native footprint."""
    p1 = None
    for pad in find_all(fp, "pad"):
        if str(pad[1]) and str(pad[2]) != "np_thru_hole":
            at = find(pad, "at")
            pos = (_num(at[1]), _num(at[2]))
            if str(pad[1]) == "1":
                p1 = pos
                break
            p1 = p1 or pos
    if p1 is None:
        return []
    cues = []
    for ln in find_all(fp, "fp_line"):
        if "F.Fab" not in _layers(ln):
            continue
        a, b = find(ln, "start"), find(ln, "end")
        (x0, y0), (x1, y1) = (_num(a[1]), _num(a[2])), (_num(b[1]), _num(b[2]))
        if abs(x1 - x0) > 1e-6 and abs(y1 - y0) > 1e-6:
            cues.append(((x0 + x1) / 2, (y0 + y1) / 2))
    if not cues:
        return [f"{fname}: no F.Fab pin-1 cue (chamfer line)"]
    out = []
    for mx, my in cues:
        wrong = [ax for ax, pv, mv in (("x", p1[0], mx), ("y", p1[1], my)) if abs(pv) > 1e-9 and pv * mv <= 0]
        if wrong:
            out.append(f"{fname}: F.Fab pin-1 cue at ({mx:g}, {my:g}) is not on pin 1's side "
                       f"(pin 1 at ({p1[0]:g}, {p1[1]:g}); axis {', '.join(wrong)})")
    return out


def load_docs(lib, add):
    p = lib / "datasheets.yaml"
    if not p.exists():
        add("LANDPATTERN", "datasheets.yaml missing: land_pattern documents cannot be resolved")
        return {}
    d = strictyaml.load(p.read_text())
    # one strict schema shared with ds_text.py (1cf360b review 2): a quoted
    # "true" or a string page count is an error, never coerced
    import ds_schema
    for m in ds_schema.errors(d):
        add("LANDPATTERN", m)
    docs = d.get("docs") if isinstance(d, dict) else None
    if not isinstance(docs, dict):
        return {}
    return {str(k): v for k, v in docs.items()}


def check(lib: pathlib.Path, projects, require_fields, require_lp=False, frozen=False,
          hold_baseline=None, hold_fetch=None, policy_baseline=None, authoriser_baseline=None):
    out = []
    add = lambda c, m: out.append({"code": c, "msg": m})  # noqa: E731
    psyms, pfps = load_prov(lib, add)
    docs = load_docs(lib, add) if require_lp else None
    crit_list, pending = load_critical(lib, add, require_lp)
    for n, why in sorted(pending.items()):
        if frozen:
            add("PIN_TABLE", f"critical part {n} pending ({why}) in a frozen library")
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
        rows = sym_pin_rows(sym)
        pins = sym_pins(sym)
        for n in dups([r[0] for r in rows]):
            add("PIN_TABLE", f"{name}: native symbol has pin number {n} more than once "
                f"({[r[1:] for r in rows if r[0] == n]})")
        ent = psyms.get(name)
        has_ent = ent is not None
        if not has_ent:
            add("PROVENANCE", f"symbol {name}: no provenance entry")
            ent = {}
        # critical datasheet pin table; the critical set is the independent
        # list, the per-symbol flag must agree with it both ways
        flag = ent.get("critical") is True
        listed = crit_list is not None and name in crit_list
        if has_ent and crit_list is not None and flag != listed:
            add("PIN_TABLE", f"{name}: provenance critical flag {flag} but critical.yaml "
                f"{'lists' if listed else 'does not list'} it")
        if has_ent and (flag or listed):
            table = ent.get("pin_table")
            if not isinstance(table, list) or not table or any(
                    not isinstance(r, list) or len(r) != 3 for r in table):
                add("PIN_TABLE", f"{name}: critical part needs pin_table [[number, name, type], ...]")
            elif any(not isinstance(r[1], str) or not isinstance(r[2], str) for r in table):
                add("PIN_TABLE", f"{name}: pin_table names/types must be strings (YAML coerced "
                    f"{[r[1] for r in table if not isinstance(r[1], str)]}); quote them")
            elif dups([str(r[0]) for r in table]):
                add("PIN_TABLE", f"{name}: pin_table has pin number(s) {dups([str(r[0]) for r in table])} "
                    "more than once")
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
        # diode glyph direction vs the verified pin roles (darray, two-pin)
        for msg in glyph_polarity(sym):
            add("POLARITY", f"{name}: {msg}")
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
    for k in sorted((crit_list or set()) - names):
        add("PIN_TABLE", f"critical.yaml lists {k}, which is not in the library "
            "(move it to pending: with a reason until it is drawn)")
    for k in sorted(set(pending) & names):
        add("PIN_TABLE", f"critical.yaml: {k} is drawn but still pending; list it under critical:")
    for k in sorted(set(psyms) - names):
        add("PROVENANCE", f"provenance entry for symbol {k} which is not in the library")
    for k in sorted(set(pfps) - set(fps)):
        add("PROVENANCE", f"provenance entry for footprint {k} which is not in the library")
    if require_lp:
        auth = effective_authorisers(lib, authoriser_baseline, hold_fetch, add)
        hold_registry(lib, {k: v for k, v in pfps.items() if isinstance(v, dict)}, add,
                      hold_baseline, hold_fetch, auth)
        consign_policy(lib, policy_baseline, hold_fetch, add, auth)
    for fname, fp in fps.items():
        if fname not in pfps:
            # PROVENANCE already fails; the land-pattern record lives in the
            # same (missing) entry, so do not repeat it as LANDPATTERN
            add("PROVENANCE", f"footprint {fname}: no provenance entry")
        else:
            land_pattern(fname, fp, pfps.get(fname), require_lp, add, docs, frozen)
            if require_lp and "envelope" in (pfps.get(fname) or {}):
                # a declared body outline carries the pin-1 cue
                for msg in pin1_cue(fname, fp):
                    add("PIN1_CUE", msg)
            for msg in placement_attr(fname, fp, require_lp):
                add("LANDPATTERN", msg)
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
    ap.add_argument("--hold-baseline", default="git",
                    help="'git' (merge base with origin/main plus branch history) or a JSON file "
                         "{keys: [[id, footprint], ...]}")
    ap.add_argument("--hold-comments", help="JSON {comment_id: recorded API response} instead of the "
                    "live GitHub API (fixtures)")
    ap.add_argument("--json")
    a = ap.parse_args()
    pre = []
    baseline = fetch = pbase = abase = None
    if a.require_land_pattern:
        if a.hold_baseline == "git":
            bl, err = git_hold_baseline(a.lib)
            pb, perr = git_policy_baseline(a.lib)
            ab, aerr = git_authoriser_baseline(a.lib)
            bl = dict(bl or {}, policy=pb, authorisers=ab) if not err else bl
            err = err or perr or aerr
        else:
            try:
                bl, err = json.loads(pathlib.Path(a.hold_baseline).read_text()), None
            except (OSError, ValueError) as e:
                bl, err = None, f"hold baseline {a.hold_baseline}: {e}"
        if err:
            pre.append({"code": "LANDPATTERN", "msg": err})
        else:
            baseline = bl["keys"]
            pbase = bl.get("policy")  # None (absent): CONSIGN_POLICY fails closed
            abase = bl.get("authorisers")  # None (absent): AUTHORISERS fails closed
            print(f"hold baseline: {len(baseline)} hold(s) from {bl.get('revisions', '?')} revision(s), "
                  f"merge base {bl.get('base', 'n/a')}")
        if a.hold_comments:
            rec = json.loads(pathlib.Path(a.hold_comments).read_text())
            fetch = lambda cid: rec[str(cid)]  # noqa: E731  (KeyError: lookup failed)
        else:
            fetch = github_comment_fetcher(os.environ.get("GITHUB_REPOSITORY") or REPO,
                                           os.environ.get("GITHUB_TOKEN"))
    try:
        out = pre + check(pathlib.Path(a.lib), a.projects, a.require_fields, a.require_land_pattern, a.frozen,
                          baseline, fetch, pbase, abase)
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
