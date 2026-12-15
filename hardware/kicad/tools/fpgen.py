"""Footprint generator from transcribed maker land patterns (plan §5).

    python3 fpgen.py <lib_dir>            # (re)write generated footprints
    python3 fpgen.py <lib_dir> --out DIR  # write into DIR (CI drift check)

Source of truth: ``<lib_dir>/provenance.yaml``.  Every footprint entry with
``generator: fpgen`` carries a ``land_pattern`` record transcribed from the
maker's recommended land pattern and an ``envelope`` (package outline used
for the fab outline and the courtyard).  Three checks hold the footprint
to the record: lib_check LANDPATTERN (the .kicad_mod text: every fab-layer
feature, exact pad layer sets, no undeclared artwork), lp_plot (KiCad's own
Gerber plot of the footprint, feature for feature) and the regeneration
drift check.  What no tool can check is the transcription itself: the
reviewer compares each record with the cited page.

land_pattern keys:
  drawing, rev, document (id in datasheets.yaml), page    the land drawing
  stencil_page            the maker's solder-paste example page
  corner_r                corner radius of the PRINTED feature ("(R0.05)
                          TYP" -> 0.05; 0 = square): the land for nsmd, the
                          mask opening for smd, the metal for aperture
  paste_r                 stencil aperture corner radius (default corner_r)
  mask                    default solder-mask definition for every pad:
      {type: nsmd, margin: m}   non-solder-mask-defined: copper = the
                                printed land (radius corner_r), opening =
                                land + m all round
      {type: smd, under: u}     solder-mask-defined: the printed size is
                                the opening (radius corner_r); copper =
                                opening + u all round (radius corner_r + u)
      {type: aperture, size: [w, h], at: [dx, dy]}
                                copper = the printed metal; the mask opening
                                is a separate unnumbered F.Mask pad (radius
                                corner_r), for a maker opening that is not a
                                uniform offset of the metal
  paste                   default paste aperture for every pad:
      land                      aperture = the printed land (for smd: the
                                opening), via the pad's paste margin
      hold                      no aperture; the footprint must carry a
                                PASTE hold (owned; an open hold fails a
                                frozen library)
      none                      no aperture because the maker forbids
                                paste on the land (test-probe contacts);
                                needs paste_note: {document, page, rev,
                                note} citing the maker's instruction
                                (lib_check resolves document and page)
      {size: [w, h], at: [dx, dy]}           one explicit aperture
      {windows: [{size: [w, h], at: [dx, dy]}, ...]}
                                the maker's stencil windows (pad-relative);
                                explicit apertures are unnumbered F.Paste
                                pads with radius paste_r
  pads                    list of pad specs (below); a spec may override
                          mask, paste and shape (roundrect | rect | oval |
                          circle; circle needs w == h, e.g. a BGA ball land)
  keepouts                optional rule areas the maker requires (e.g. an
                          isolation barrier): [{name, layers: [..],
                          rules: {tracks, vias, pads, copperpour,
                          footprints}, polygon: [[x, y], ...]}]; emitted as
                          footprint keep-out zones, enforced by board DRC

Pad spec:
  {grid: dual, n, pitch, span, size: [w, h], pins: [..]}
        n positions in two columns at x = -span/2 (top to bottom) and
        x = +span/2 (bottom to top), pin 1 top left (KiCad y down).
        ``pins`` maps positions to pad numbers (null = no pad); default 1..n.
  {grid: chip, span, size: [w, h], pins: [a, b]}  two pads on the x axis
  {grid: row, n, start: [x, y], step: [dx, dy], size: [w, h], pins: [..]}
        n pads from start in equal steps (a module edge row); pins required
  {grid: array, rows: "ABC..", cols, pitch, size: [w, h], pins: [A2, ..]}
        a ball array centred on the origin, row A at the top, column 1 at
        the left (top view, KiCad y down); pins lists the balls present
  {num, at: [x, y], size: [w, h]}                 one explicit pad
  {npth: d, at: [x, y], mask_margin: m}           one unnumbered non-plated
        round hole (alignment/locating), pad size = drill (no copper), mask
        opening d + 2m on F and B; its hole is checked against KiCad's
        NPTH drill file by lp_plot (pseudo-layer NPTH)
  {num, at: [x, y], size: [w, h], drill: d, shape: circle|oval|rect}
        (or a grid spec with drill) plated through-hole lands: copper on
        F.Cu and B.Cu, NSMD mask on F.Mask and B.Mask, never paste (no
        paste key), round finished hole d on the PTH pseudo-layer (lp_plot
        checks it against KiCad's PTH drill file); default shape circle
Coordinates in mm, KiCad orientation (y down), pad size [x, y].  Pads are
emitted at rotation 0 with explicit solder_mask_margin and
solder_paste_margin (never the board default).

Fab-layer features (``features()``): (layer, x, y, w, h, kind, r) with kind
"rrect" (r = corner radius, 0 = square) or "oval" (r None).  KiCad plots a
pad margin m as: roundrect r -> r + m (min 0); rect -> rect for m <= 0 and
a rounded rect of radius m for m > 0 (the true offset); oval -> oval.
lp_plot confirms this rule against the pinned kicad-cli on every footprint.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import strictyaml  # noqa: E402

R = lambda v: round(float(v) + 0.0, 4)  # noqa: E731
COURTYARD = 0.25
SHAPES = ("roundrect", "rect", "oval", "circle")
ROUND = ("oval", "circle")  # no corner radius; circle needs w == h
KO_RULES = ("tracks", "vias", "pads", "copperpour", "footprints")
KO_LAYERS = {"*.Cu", "F.Cu", "B.Cu", "In1.Cu", "In2.Cu"}


class SpecError(ValueError):
    pass


def _positions(p):
    """one pad spec -> [(num, x, y, w, h)] (printed land geometry)"""
    g = p.get("grid")
    try:
        w, h = (float(v) for v in p["size"])
    except (KeyError, TypeError, ValueError) as e:
        raise SpecError(f"pad spec needs size [w, h]: {p}") from e
    out = []
    if g == "dual":
        n = int(p["n"])
        if n % 2:
            raise SpecError(f"dual grid needs an even n, got {n}")
        pitch, span = float(p["pitch"]), float(p["span"])
        pins = p.get("pins") or list(range(1, n + 1))
        if len(pins) != n:
            raise SpecError(f"dual grid: {len(pins)} pins for n={n}")
        k = n // 2
        for i in range(n):
            if pins[i] is None:
                continue
            if i < k:
                x, y = -span / 2, (i - (k - 1) / 2) * pitch
            else:
                x, y = span / 2, ((k - 1) / 2 - (i - k)) * pitch
            out.append((str(pins[i]), R(x), R(y), R(w), R(h)))
    elif g == "chip":
        span = float(p["span"])
        a, b = p.get("pins") or [1, 2]
        out.append((str(a), R(-span / 2), 0.0, R(w), R(h)))
        out.append((str(b), R(span / 2), 0.0, R(w), R(h)))
    elif g == "row":
        n = int(p["n"])
        x0, y0 = (float(v) for v in p["start"])
        dx, dy = (float(v) for v in p["step"])
        pins = p.get("pins")
        if not isinstance(pins, list) or len(pins) != n:
            raise SpecError(f"row grid needs pins: a list of {n} pad numbers")
        for i in range(n):
            out.append((str(pins[i]), R(x0 + i * dx), R(y0 + i * dy), R(w), R(h)))
    elif g == "array":
        rows, cols, pitch = str(p["rows"]), int(p["cols"]), float(p["pitch"])
        balls = p.get("pins")
        if not isinstance(balls, list) or not balls or len(set(map(str, balls))) != len(balls):
            raise SpecError("array grid needs pins: a list of distinct ball names (row letter + column)")
        for b in balls:
            b = str(b)
            r, c = b[:1], b[1:]
            if r not in rows or not c.isdigit() or not 1 <= int(c) <= cols:
                raise SpecError(f"array grid: ball {b} outside rows {rows} x columns 1..{cols}")
            out.append((b, R((int(c) - (cols + 1) / 2) * pitch), R((rows.index(r) - (len(rows) - 1) / 2) * pitch),
                        R(w), R(h)))
    elif g is None and "at" in p:
        x, y = (float(v) for v in p["at"])
        out.append((str(p["num"]), R(x), R(y), R(w), R(h)))
    else:
        raise SpecError(f"unknown pad spec {p}")
    return out


def inflate(shape, w, h, r, m):
    """KiCad's plotted shape of a pad (shape, w, h, corner r) with margin m
    -> (w', h', kind, r')."""
    w2, h2 = R(w + 2 * m), R(h + 2 * m)
    if shape in ROUND:
        return w2, h2, "oval", None
    if shape == "roundrect":
        return w2, h2, "rrect", R(max(0.0, r + m))
    return w2, h2, "rrect", R(m) if m > 0 else 0.0


def _windows(paste):
    if "windows" in paste:
        ws = paste["windows"]
        if not isinstance(ws, list) or not ws:
            raise SpecError("paste windows must be a non-empty list")
    else:
        ws = [paste]
    out = []
    for wdw in ws:
        try:
            pw, ph = (float(v) for v in wdw["size"])
            dx, dy = (float(v) for v in wdw.get("at", [0, 0]))
        except (KeyError, TypeError, ValueError) as e:
            raise SpecError(f"paste window needs size [w, h] (and optional at): {wdw}") from e
        out.append((dx, dy, pw, ph))
    return out


def expand(lp):
    """land_pattern record -> list of pad dicts:
    num, x, y, shape, cu (w, h), r (copper corner radius; None for oval),
    mask_margin / paste_margin (None = the layer is not on the pad), hold,
    extra [(layer, x, y, w, h, r)] unnumbered mask/paste pads (roundrect,
    r = 0 -> rect)."""
    if not isinstance(lp, dict) or not isinstance(lp.get("pads"), list):
        raise SpecError("land_pattern needs a pads list")
    try:
        corner = float(lp["corner_r"])
        paste_r = float(lp.get("paste_r", corner))
    except (KeyError, TypeError, ValueError) as e:
        raise SpecError("land_pattern needs corner_r (mm; 0 = square)") from e
    dmask, dpaste = lp.get("mask"), lp.get("paste", "land")
    if not isinstance(dmask, dict):
        raise SpecError("land_pattern needs a default mask {type: nsmd|smd|aperture, ...}")
    out = []
    for spec in lp["pads"]:
        if isinstance(spec, dict) and "npth" in spec:
            out.append(_npth(spec))
            continue
        if isinstance(spec, dict) and "drill" in spec:
            out += _pth(spec, dmask)
            continue
        mask = spec.get("mask", dmask)
        paste = spec.get("paste", dpaste)
        shape = spec.get("shape", "roundrect" if corner > 0 else "rect")
        if shape not in SHAPES:
            raise SpecError(f"pad shape {shape!r} not in {SHAPES}")
        mt = (mask or {}).get("type")
        for num, x, y, w, h in _positions(spec):
            d = {"num": num, "x": x, "y": y, "shape": shape, "extra": [], "hold": False}
            if mt == "nsmd":
                d["cu"], d["mask_margin"], cr = (w, h), R(mask["margin"]), corner
            elif mt == "smd":
                u = float(mask["under"])
                d["cu"], d["mask_margin"] = (R(w + 2 * u), R(h + 2 * u)), R(-u)
                cr = corner + u if corner > 0 else 0.0
            elif mt == "aperture":
                aw, ah = (float(v) for v in mask["size"])
                dx, dy = (float(v) for v in mask.get("at", [0, 0]))
                d["cu"], d["mask_margin"], cr = (w, h), None, corner
                d["extra"].append(("F.Mask", R(x + dx), R(y + dy), R(aw), R(ah), R(corner)))
            else:
                raise SpecError(f"pad {num}: mask type {mt!r} not nsmd|smd|aperture")
            cw, ch = d["cu"]
            if shape == "circle" and abs(cw - ch) > 1e-9:
                raise SpecError(f"pad {num}: circle needs equal width and height, got {cw} x {ch}")
            d["r"] = None if shape in ROUND else (R(min(cr, min(cw, ch) / 2)) if shape == "roundrect" else 0.0)
            if "chamfer" in spec:
                d["chamfer"] = _chamfer(spec["chamfer"], num, shape, mt, cw, ch)
            if paste == "land":
                if abs((w - cw) - (h - ch)) > 1e-6:
                    raise SpecError(f"pad {num}: paste 'land' needs a uniform copper-to-land offset")
                d["paste_margin"] = R((w - cw) / 2)
                if shape not in ROUND and abs(paste_r - corner) > 1e-9:
                    raise SpecError(f"pad {num}: paste 'land' prints radius corner_r; paste_r "
                                    f"{paste_r} differs, give explicit windows")
            elif paste == "hold":
                d["paste_margin"], d["hold"] = None, True
            elif paste == "none":
                # the maker forbids paste on this land (e.g. a test-probe
                # contact pad); the record must cite where, typed
                paste_citation(lp.get("paste_note"), num)
                d["paste_margin"] = None
            elif isinstance(paste, dict):
                d["paste_margin"] = None
                for dx, dy, pw, ph in _windows(paste):
                    d["extra"].append(("F.Paste", R(x + dx), R(y + dy), R(pw), R(ph), R(paste_r)))
            else:
                raise SpecError(f"pad {num}: paste {paste!r} not land|hold|none|{{size}}|{{windows}}")
            out.append(d)
    return out


PASTE_NOTE_KEYS = ("document", "page", "rev", "note")


CHAMFER_CORNERS = ("top_left", "top_right", "bottom_left", "bottom_right")


def _chamfer(c, num, shape, mt, w, h):
    """{corner: top_left|top_right|bottom_left|bottom_right, size: leg mm}:
    one 45-degree clipped corner on a square-cornered land (e9a27b4 review
    4: the maker's pin-1 land chamfer), in the footprint's y-down frame.
    KiCad stores it as roundrect (rratio 0) + chamfer_ratio + chamfer.  Only
    on a rect land with an NSMD (or no) mask: the plotted mask is then the
    chamfered land grown by the margin."""
    if not isinstance(c, dict) or set(c) != {"corner", "size"} or c["corner"] not in CHAMFER_CORNERS:
        raise SpecError(f"pad {num}: chamfer needs {{corner: one of {CHAMFER_CORNERS}, size: mm}}, got {c!r}")
    try:
        s = float(c["size"])
    except (TypeError, ValueError) as e:
        raise SpecError(f"pad {num}: chamfer size {c['size']!r} is not a number") from e
    if shape != "rect" or mt != "nsmd":
        raise SpecError(f"pad {num}: a chamfer is only representable on a rect land with an nsmd mask")
    if not 0 < s < min(w, h) / 2:
        raise SpecError(f"pad {num}: chamfer {s} must be > 0 and < half the short side of {w} x {h}")
    return (c["corner"], R(s))


def chamfer_poly(x, y, w, h, ch):
    """vertices (board mm, y down) of a w x h rect at (x, y) with corner
    ch[0] clipped by a leg of ch[1]"""
    corner, s = ch
    sx = 1 if corner.endswith("right") else -1
    sy = 1 if corner.startswith("bottom") else -1
    pts = []
    for cx, cy in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
        px, py = x + cx * w / 2, y + cy * h / 2
        if (cx, cy) == (sx, sy):
            # the clipped corner: two vertices, ordered along the outline
            a, b = (px - cx * s, py), (px, py - cy * s)
            pts += [a, b] if (cx * cy > 0) else [b, a]
        else:
            pts.append((px, py))
    return pts


def paste_citation(pn, num="?"):
    """a typed citation of the maker's no-paste instruction:
    {document: datasheets.yaml key, page: int >= 1, rev: text, note: text};
    anything else (a bool, a bare string, a missing or blank field, an extra
    key) is a SpecError.  lib_check resolves document and page."""
    if not isinstance(pn, dict) or set(pn) != set(PASTE_NOTE_KEYS):
        raise SpecError(f"pad {num}: paste 'none' needs paste_note {{{', '.join(PASTE_NOTE_KEYS)}}} "
                        f"citing the maker's no-paste instruction, got {pn!r}")
    if isinstance(pn["page"], bool) or not isinstance(pn["page"], int) or pn["page"] < 1:
        raise SpecError(f"pad {num}: paste_note page {pn['page']!r} is not a page number")
    for k in ("document", "rev", "note"):
        if not isinstance(pn[k], str) or not pn[k].strip():
            raise SpecError(f"pad {num}: paste_note {k} {pn[k]!r} is not a non-blank string")
    return pn


def _pth(spec, dmask):
    """a plated through-hole land: any numbered pad spec with ``drill: d``
    (a round finished hole).  Copper of the spec's size and shape on F.Cu
    and B.Cu, an NSMD mask opening on F.Mask and B.Mask, no paste (a THT
    joint is hand/selective/wave soldered, not stencil printed: a paste key
    is an error), the hole on the PTH pseudo-layer.  Layer policy: the land
    is kept on every inner copper layer ((remove_unused_layers no)); the
    record has no key to say otherwise, so an `inner` key is an error."""
    if "inner" in spec:
        raise SpecError(f"plated pad {spec}: inner lands are always present; no `inner` key is representable")
    if "paste" in spec:
        raise SpecError(f"plated pad {spec}: no paste key (a THT land is not stencil printed)")
    try:
        dia = float(spec["drill"])
    except (TypeError, ValueError) as e:
        raise SpecError(f"plated pad drill must be a diameter: {spec}") from e
    mask = spec.get("mask", dmask)
    if not isinstance(mask, dict) or mask.get("type") != "nsmd":
        raise SpecError(f"plated pad {spec}: mask must be nsmd {{type: nsmd, margin}}")
    shape = spec.get("shape", "circle")
    if shape not in ROUND + ("rect",):
        raise SpecError(f"plated pad shape {shape!r} not circle|oval|rect")
    out = []
    for num, x, y, w, h in _positions({k: v for k, v in spec.items() if k != "drill"}):
        if not num:
            raise SpecError("a plated pad is numbered")
        if shape == "circle" and abs(w - h) > 1e-9:
            raise SpecError(f"pad {num}: circle needs equal width and height, got {w} x {h}")
        if dia <= 0 or dia >= min(w, h):
            raise SpecError(f"pad {num}: drill {dia} must be > 0 and leave an annular ring in {w} x {h}")
        out.append({"num": num, "x": x, "y": y, "shape": shape, "cu": (w, h),
                    "r": None if shape in ROUND else 0.0, "mask_margin": R(mask["margin"]),
                    "paste_margin": None, "extra": [], "hold": False, "drill": R(dia)})
    return out


def pth_features(shape, x, y, w, h, r, m, dia, inner=True):
    """what KiCad plots for a plated round-hole pad on *.Cu *.Mask: copper
    and mask on both outer sides, the land on every inner copper layer
    (pseudo-layer In.Cu; 2f0dbd5 review 3: the record's layer policy is
    inner lands present, which is what (remove_unused_layers no) plots) and
    the hole (pseudo-layer PTH).  inner=False is what a pad with
    (remove_unused_layers yes) plots on an unconnected board; no record
    declares it, so such a pad mismatches its record."""
    return pad_features(shape, x, y, w, h, r, ["F.Cu", "B.Cu", "F.Mask", "B.Mask"] + (["In.Cu"] if inner else []),
                        m, None) + [("PTH", R(x), R(y), R(dia), R(dia), "hole", None)]


def _npth(spec):
    """{npth: d, at: [x, y], mask_margin: m}: an unnumbered non-plated round
    hole (an alignment or locating hole).  Pad size = drill (no copper);
    mask opening d + 2m on both sides."""
    try:
        dia = float(spec["npth"])
        x, y = (float(v) for v in spec["at"])
        m = float(spec["mask_margin"])
    except (KeyError, TypeError, ValueError) as e:
        raise SpecError(f"npth spec needs npth (diameter), at [x, y] and mask_margin: {spec}") from e
    if dia <= 0 or set(spec) - {"npth", "at", "mask_margin"}:
        raise SpecError(f"npth spec: bad diameter or unknown keys {sorted(set(spec) - {'npth', 'at', 'mask_margin'})}")
    return {"num": "", "x": R(x), "y": R(y), "shape": "circle", "cu": (R(dia), R(dia)), "r": None,
            "mask_margin": R(m), "paste_margin": None, "extra": [], "hold": False, "npth": True}


def npth_features(x, y, dia, m):
    """what KiCad plots for an NPTH with pad size = drill: a mask opening on
    each side and the hole (pseudo-layer NPTH, from the drill file)"""
    o = R(dia + 2 * m)
    return [("F.Mask", R(x), R(y), o, o, "oval", None), ("B.Mask", R(x), R(y), o, o, "oval", None),
            ("NPTH", R(x), R(y), R(dia), R(dia), "hole", None)]


def pad_features(shape, x, y, w, h, r, layers, mask_m, paste_m, chamfer=None):
    """features KiCad plots for one pad (numbered or not).  A chamfered land
    is (layer, x, y, w', h', "chamfer", None, (corner, leg, margin)): the
    copper polygon grown by the layer's margin (lp_plot checks the plotted
    outline against it)."""
    out = []
    for lay in layers:
        m = 0.0 if lay.endswith(".Cu") else (mask_m if lay.endswith(".Mask") else paste_m)
        if chamfer is not None:
            out.append((lay, R(x), R(y), R(w + 2 * m), R(h + 2 * m), "chamfer", None,
                        (chamfer[0], R(chamfer[1]), R(m))))
            continue
        w2, h2, kind, r2 = inflate(shape, w, h, r or 0.0, m)
        out.append((lay, R(x), R(y), w2, h2, kind, r2))
    return out


def features(lp):
    """all fab-layer features of the record (see module doc)"""
    out = []
    for d in expand(lp):
        if d.get("npth"):
            out += npth_features(d["x"], d["y"], d["cu"][0], d["mask_margin"])
            continue
        if d.get("drill"):
            out += pth_features(d["shape"], d["x"], d["y"], *d["cu"], d["r"], d["mask_margin"], d["drill"])
            continue
        lays = ["F.Cu"] + (["F.Mask"] if d["mask_margin"] is not None else []) + \
               (["F.Paste"] if d["paste_margin"] is not None else [])
        out += pad_features(d["shape"], d["x"], d["y"], *d["cu"], d["r"], lays,
                            d["mask_margin"], d["paste_margin"], d.get("chamfer"))
        for lay, x, y, w, h, r in d["extra"]:
            out += pad_features("roundrect" if r > 0 else "rect", x, y, w, h, r, [lay], 0.0, 0.0)
    return sorted(out, key=lambda f: (f[0], f[1], f[2], f[3], f[4]))


def keepouts(lp):
    """validated keepout records -> [{name, layers, rules, polygon}]"""
    out = []
    for k in lp.get("keepouts") or []:
        try:
            lays = [str(v) for v in k["layers"]]
            rules = {r: str(k["rules"][r]) for r in KO_RULES}
            poly = [(R(p[0]), R(p[1])) for p in k["polygon"]]
        except (KeyError, TypeError, ValueError, IndexError) as e:
            raise SpecError(f"keepout needs name, layers, rules {KO_RULES}, polygon: {e}") from e
        if not lays or set(lays) - KO_LAYERS or len(poly) < 3 or \
                any(v not in ("allowed", "not_allowed") for v in rules.values()):
            raise SpecError(f"keepout {k.get('name')}: bad layers/rules/polygon")
        out.append({"name": str(k.get("name", "")), "layers": lays, "rules": rules, "polygon": poly})
    return out


def land_digest(lp):
    """sha256 of the land a record describes: every numbered/npth pad
    (number, centre, shape, copper, radius, mask and paste margins, paste
    hold) plus every plotted fab-layer feature and the keep-outs.  It pins
    the land an entry in holds.yaml refers to; it changes when the land
    changes, not when notes or citations do."""
    # a chamfer is appended only where present, so lands without one keep
    # the digests already pinned in holds.yaml
    pads = sorted(([d["num"], d["x"], d["y"], d["shape"], list(d["cu"]), d["r"], d["mask_margin"],
                    d["paste_margin"], d["hold"], bool(d.get("npth"))]
                   + ([list(d["chamfer"])] if d.get("chamfer") else []) for d in expand(lp)), key=json.dumps)
    blob = json.dumps({"pads": pads, "features": [list(f) for f in features(lp)], "keepouts": keepouts(lp)},
                      sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode()).hexdigest()


def _f(v):
    s = f"{v:.4f}".rstrip("0").rstrip(".")
    return "0" if s in ("-0", "") else s


def _line(a, b, layer, width):
    return (f'\t(fp_line\n\t\t(start {_f(a[0])} {_f(a[1])})\n\t\t(end {_f(b[0])} {_f(b[1])})\n'
            f'\t\t(stroke\n\t\t\t(width {width})\n\t\t\t(type solid)\n\t\t)\n\t\t(layer "{layer}")\n\t)\n')


def _rect(x0, y0, x1, y1, layer, width, fill="no"):
    return (f'\t(fp_rect\n\t\t(start {_f(x0)} {_f(y0)})\n\t\t(end {_f(x1)} {_f(y1)})\n'
            f'\t\t(stroke\n\t\t\t(width {width})\n\t\t\t(type solid)\n\t\t)\n\t\t(fill {fill})\n'
            f'\t\t(layer "{layer}")\n\t)\n')


def _text(kind, value, x, y, layer, hide=False):
    return (f'\t(property "{kind}" "{value}"\n\t\t(at {_f(x)} {_f(y)} 0)\n\t\t(layer "{layer}")\n'
            + ("\t\t(hide yes)\n" if hide else "")
            + '\t\t(effects\n\t\t\t(font\n\t\t\t\t(size 1 1)\n\t\t\t\t(thickness 0.15)\n\t\t\t)\n\t\t)\n\t)\n')


def _pad(num, shape, x, y, w, h, r, layers, mask_m, paste_m, chamfer=None):
    if chamfer is not None:
        shape, r = "roundrect", 0.0
    s = (f'\t(pad "{num}" smd {shape}\n\t\t(at {_f(x)} {_f(y)})\n'
         f'\t\t(size {_f(w)} {_f(h)})\n\t\t(layers {" ".join(chr(34) + v + chr(34) for v in layers)})\n')
    if shape == "roundrect":
        s += f'\t\t(roundrect_rratio {_f(round(r / min(w, h), 4))})\n'
    if chamfer is not None:
        s += f'\t\t(chamfer_ratio {_f(round(chamfer[1] / min(w, h), 6))})\n\t\t(chamfer {chamfer[0]})\n'
    if mask_m is not None:
        s += f'\t\t(solder_mask_margin {_f(mask_m)})\n'
    if paste_m is not None:
        s += f'\t\t(solder_paste_margin {_f(paste_m)})\n'
    return s + "\t)\n"


def _zone(k):
    pts = " ".join(f"(xy {_f(x)} {_f(y)})" for x, y in k["polygon"])
    lays = " ".join(f'"{v}"' for v in k["layers"])
    rules = "".join(f"\t\t\t({r} {k['rules'][r]})\n" for r in KO_RULES)
    return (f'\t(zone\n\t\t(net 0)\n\t\t(net_name "")\n\t\t(layers {lays})\n\t\t(name "{k["name"]}")\n'
            f'\t\t(hatch full 0.5)\n\t\t(connect_pads\n\t\t\t(clearance 0)\n\t\t)\n\t\t(min_thickness 0.25)\n'
            f'\t\t(keepout\n{rules}\t\t)\n\t\t(placement\n\t\t\t(enabled no)\n\t\t\t(sheetname "")\n\t\t)\n'
            f'\t\t(fill\n\t\t\t(thermal_gap 0.5)\n\t\t\t(thermal_bridge_width 0.5)\n\t\t)\n'
            f'\t\t(polygon\n\t\t\t(pts\n\t\t\t\t{pts}\n\t\t\t)\n\t\t)\n\t)\n')


def render(name, ent):
    lp = ent["land_pattern"]
    pads = expand(lp)
    kos = keepouts(lp)
    ex, ey = (float(v) for v in ent["envelope"])
    boxes = [(p["x"], p["y"]) + tuple(p["cu"]) for p in pads] + \
            [e[1:5] for p in pads for e in p["extra"] if e[0] == "F.Mask"]
    xs = [b[0] - b[2] / 2 for b in boxes] + [b[0] + b[2] / 2 for b in boxes] + [-ex / 2, ex / 2]
    ys = [b[1] - b[3] / 2 for b in boxes] + [b[1] + b[3] / 2 for b in boxes] + [-ey / 2, ey / 2]
    cx0, cx1 = min(xs) - COURTYARD, max(xs) + COURTYARD
    cy0, cy1 = min(ys) - COURTYARD, max(ys) + COURTYARD
    cx0, cy0 = (round(v - 0.005, 2) for v in (cx0, cy0))
    cx1, cy1 = (round(v + 0.005, 2) for v in (cx1, cy1))
    holds = ent.get("holds") or []
    descr = (f"{ent.get('descr', name)}; land pattern {lp['drawing']} rev {lp['rev']} "
             f"({lp['document']} p{lp['page']}, stencil p{lp.get('stencil_page')}); generated by fpgen"
             + (f"; OPEN HOLDS: {', '.join(h['id'] for h in holds)}" if holds else ""))
    s = [f'(footprint "{name}"\n\t(version 20260206)\n\t(generator "thermostat-fpgen")\n'
         f'\t(layer "F.Cu")\n\t(descr "{descr}")\n']
    s.append(_text("Reference", "REF**", 0, cy0 - 0.8, "F.SilkS"))
    s.append(_text("Value", name, 0, cy1 + 0.8, "F.Fab"))
    s.append(f'\t(attr {"through_hole" if ent.get("mount") == "THT" else "smd"})\n')
    s.append('\t(duplicate_pad_numbers_are_jumpers no)\n')
    s.append(_rect(-ex / 2, -ey / 2, ex / 2, ey / 2, "F.Fab", 0.1))
    c = min(ex, ey) * 0.25
    p1 = next((p for p in pads if p["num"] == "1"), pads[0])
    # pin-1 cue: chamfer the body corner on pin 1's side (31d91a0 review F4:
    # the DPAK's pin 1 is at +x +y); on an axis where pin 1 is centred the
    # cue stays at -x / -y
    sx = 1 if p1["x"] > 1e-9 else -1
    sy = 1 if p1["y"] > 1e-9 else -1
    s.append(_line((sx * ex / 2, sy * (ey / 2 - c)), (sx * (ex / 2 - c), sy * ey / 2), "F.Fab", 0.1))
    s.append(_rect(cx0, cy0, cx1, cy1, "F.CrtYd", 0.05))
    dx = p1["x"] - p1["cu"][0] / 2 - 0.3
    s.append(f'\t(fp_circle\n\t\t(center {_f(dx)} {_f(p1["y"])})\n\t\t(end {_f(dx + 0.1)} {_f(p1["y"])})\n'
             f'\t\t(stroke\n\t\t\t(width 0.2)\n\t\t\t(type solid)\n\t\t)\n\t\t(fill yes)\n\t\t(layer "F.SilkS")\n\t)\n')
    for d in pads:
        if d.get("npth"):
            dia = d["cu"][0]
            s.append(f'\t(pad "" np_thru_hole circle\n\t\t(at {_f(d["x"])} {_f(d["y"])})\n'
                     f'\t\t(size {_f(dia)} {_f(dia)})\n\t\t(drill {_f(dia)})\n'
                     f'\t\t(layers "*.Cu" "*.Mask")\n\t\t(solder_mask_margin {_f(d["mask_margin"])})\n\t)\n')
            continue
        if d.get("drill"):
            s.append(f'\t(pad "{d["num"]}" thru_hole {d["shape"]}\n\t\t(at {_f(d["x"])} {_f(d["y"])})\n'
                     f'\t\t(size {_f(d["cu"][0])} {_f(d["cu"][1])})\n\t\t(drill {_f(d["drill"])})\n'
                     f'\t\t(layers "*.Cu" "*.Mask")\n\t\t(remove_unused_layers no)\n'
                     f'\t\t(solder_mask_margin {_f(d["mask_margin"])})\n\t)\n')
            continue
        lays = ["F.Cu"] + (["F.Mask"] if d["mask_margin"] is not None else []) + \
               (["F.Paste"] if d["paste_margin"] is not None else [])
        s.append(_pad(d["num"], d["shape"], d["x"], d["y"], *d["cu"], d["r"], lays,
                      d["mask_margin"], d["paste_margin"], d.get("chamfer")))
    for d in pads:
        for lay, x, y, w, h, r in d["extra"]:
            s.append(_pad("", "roundrect" if r > 0 else "rect", x, y, w, h, r, [lay],
                          0 if lay == "F.Mask" else None, 0 if lay == "F.Paste" else None))
    for k in kos:
        s.append(_zone(k))
    s.append('\t(embedded_fonts no)\n)\n')
    return "".join(s)


def generated(prov):
    return {k: v for k, v in (prov.get("footprints") or {}).items()
            if isinstance(v, dict) and v.get("generator") == "fpgen"}


def build(lib, out=None):
    prov = strictyaml.load((lib / "provenance.yaml").read_text())
    out = out or lib / "thermostat.pretty"
    out.mkdir(parents=True, exist_ok=True)
    names = []
    for name, ent in sorted(generated(prov).items()):
        (out / f"{name}.kicad_mod").write_text(render(name, ent))
        names.append(name)
    return names


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("lib")
    ap.add_argument("--out")
    a = ap.parse_args()
    names = build(pathlib.Path(a.lib), pathlib.Path(a.out) if a.out else None)
    print(f"fpgen: {len(names)} footprint(s)")


if __name__ == "__main__":
    sys.exit(main())
