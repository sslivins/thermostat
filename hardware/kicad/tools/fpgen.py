"""Footprint generator from transcribed maker land patterns (plan §5).

    python3 fpgen.py <lib_dir>            # (re)write generated footprints
    python3 fpgen.py <lib_dir> --out DIR  # write into DIR (CI drift check)

Source of truth: ``<lib_dir>/provenance.yaml``.  Every footprint entry with
``generator: fpgen`` carries a ``land_pattern`` record transcribed from the
maker's recommended land pattern and an ``envelope`` (package outline used
for the fab outline and the courtyard).  lib_check LANDPATTERN re-expands
the record and compares copper, solder-mask openings and paste apertures
of the committed footprint with it, so a hand edit, a stale file or an
import that differs from the record fails.  What no tool can check is the
transcription itself: the reviewer compares each record with the cited
page.  Regeneration is a drift check, not independent maker evidence.

land_pattern keys:
  drawing, rev, document (id in datasheets.yaml), page    the land drawing
  stencil_page            the maker's solder-paste example page
  corner_r                land corner radius from the drawing ("(R0.05)
                          TYP" -> 0.05; 0 = square corners)
  mask                    default solder-mask definition for every pad:
      {type: nsmd, margin: m}   non-solder-mask-defined: copper = the
                                printed land, opening = land + m all round
      {type: smd, under: u}     solder-mask-defined: the printed size is
                                the opening; copper = opening + u all round
                                (metal under mask)
      {type: aperture, size: [w, h], at: [dx, dy]}
                                copper = the printed metal; the mask opening
                                is a separate F.Mask rectangle (used where
                                the maker gives metal and opening as
                                different, non-uniform sizes)
  paste                   default paste aperture for every pad:
      land                      aperture = the printed land (for smd: the
                                opening), as on the maker's stencil page
      hold                      no aperture; the footprint must carry a
                                PASTE hold (owned, enforced: an open hold
                                fails a frozen library)
      {size: [w, h]}            explicit aperture centred on the pad
  pads                    list of pad specs (below); a spec may override
                          mask, paste and shape (roundrect | rect | oval)

Pad spec:
  {grid: dual, n, pitch, span, size: [w, h], pins: [..]}
        n positions in two columns at x = -span/2 (top to bottom) and
        x = +span/2 (bottom to top), pin 1 top left (KiCad y down).
        ``pins`` maps positions to pad numbers (null = no pad); default 1..n.
  {grid: chip, span, size: [w, h], pins: [a, b]}  two pads on the x axis
  {num, at: [x, y], size: [w, h]}                 one explicit pad
Coordinates in mm, KiCad orientation (y down), pad size [x, y].  Pads are
emitted at rotation 0 with explicit solder_mask_margin and
solder_paste_margin (never the board default).
"""
from __future__ import annotations

import argparse
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import strictyaml  # noqa: E402

R = lambda v: round(float(v) + 0.0, 4)  # noqa: E731
COURTYARD = 0.25
SHAPES = ("roundrect", "rect", "oval")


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
    elif g is None and "at" in p:
        x, y = (float(v) for v in p["at"])
        out.append((str(p["num"]), R(x), R(y), R(w), R(h)))
    else:
        raise SpecError(f"unknown pad spec {p}")
    return out


def expand(lp):
    """land_pattern record -> list of pad dicts:
    num, x, y, cu (w, h), shape, r (copper corner radius), mask_margin (None =
    no F.Mask on the pad), openings [(x, y, w, h)], apertures (F.Mask
    rectangles), paste_margin (None = no F.Paste on the pad), paste_extra
    (unnumbered paste pads), paste [(x, y, w, h)] effective, hold (bool)."""
    if not isinstance(lp, dict) or not isinstance(lp.get("pads"), list):
        raise SpecError("land_pattern needs a pads list")
    try:
        corner = float(lp["corner_r"])
    except (KeyError, TypeError, ValueError) as e:
        raise SpecError("land_pattern needs corner_r (mm; 0 = square)") from e
    dmask, dpaste = lp.get("mask"), lp.get("paste", "land")
    if not isinstance(dmask, dict):
        raise SpecError("land_pattern needs a default mask {type: nsmd|smd|aperture, ...}")
    out = []
    for spec in lp["pads"]:
        mask = spec.get("mask", dmask)
        paste = spec.get("paste", dpaste)
        shape = spec.get("shape", "roundrect" if corner > 0 else "rect")
        if shape not in SHAPES:
            raise SpecError(f"pad shape {shape!r} not in {SHAPES}")
        mt = (mask or {}).get("type")
        for num, x, y, w, h in _positions(spec):
            d = {"num": num, "x": x, "y": y, "shape": shape, "apertures": [], "paste_extra": [],
                 "hold": False}
            if mt == "nsmd":
                m = float(mask["margin"])
                d["cu"], d["mask_margin"] = (w, h), R(m)
                d["openings"] = [(x, y, R(w + 2 * m), R(h + 2 * m))]
            elif mt == "smd":
                u = float(mask["under"])
                d["cu"], d["mask_margin"] = (R(w + 2 * u), R(h + 2 * u)), R(-u)
                d["openings"] = [(x, y, w, h)]
            elif mt == "aperture":
                aw, ah = (float(v) for v in mask["size"])
                dx, dy = (float(v) for v in mask.get("at", [0, 0]))
                d["cu"], d["mask_margin"] = (w, h), None
                d["apertures"] = [(R(x + dx), R(y + dy), R(aw), R(ah))]
                d["openings"] = list(d["apertures"])
            else:
                raise SpecError(f"pad {num}: mask type {mt!r} not nsmd|smd|aperture")
            cw, ch = d["cu"]
            d["r"] = None if shape == "oval" else (R(min(corner, min(cw, ch) / 2)) if shape == "roundrect" else 0.0)
            if paste == "land":
                d["paste_margin"] = R((w - cw) / 2)
                if abs((w - cw) - (h - ch)) > 1e-6:
                    raise SpecError(f"pad {num}: paste 'land' needs a uniform copper-to-land offset")
                d["paste"] = [(x, y, w, h)]
            elif paste == "hold":
                d["paste_margin"], d["paste"], d["hold"] = None, [], True
            elif isinstance(paste, dict) and "size" in paste:
                pw, ph = (float(v) for v in paste["size"])
                d["paste_margin"] = None
                d["paste_extra"] = [(x, y, R(pw), R(ph))]
                d["paste"] = list(d["paste_extra"])
            else:
                raise SpecError(f"pad {num}: paste {paste!r} not land|hold|{{size}}")
            out.append(d)
    return out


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


def _pad(d):
    layers = ['"F.Cu"']
    if d["mask_margin"] is not None:
        layers.append('"F.Mask"')
    if d["paste_margin"] is not None:
        layers.append('"F.Paste"')
    w, h = d["cu"]
    s = (f'\t(pad "{d["num"]}" smd {d["shape"]}\n\t\t(at {_f(d["x"])} {_f(d["y"])})\n'
         f'\t\t(size {_f(w)} {_f(h)})\n\t\t(layers {" ".join(layers)})\n')
    if d["shape"] == "roundrect":
        s += f'\t\t(roundrect_rratio {_f(round(d["r"] / min(w, h), 4))})\n'
    if d["mask_margin"] is not None:
        s += f'\t\t(solder_mask_margin {_f(d["mask_margin"])})\n'
    if d["paste_margin"] is not None:
        s += f'\t\t(solder_paste_margin {_f(d["paste_margin"])})\n'
    return s + "\t)\n"


def render(name, ent):
    lp = ent["land_pattern"]
    pads = expand(lp)
    ex, ey = (float(v) for v in ent["envelope"])
    boxes = [(p["x"], p["y"]) + tuple(p["cu"]) for p in pads] + [a for p in pads for a in p["apertures"]]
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
    s.append(_line((-ex / 2, -ey / 2 + c), (-ex / 2 + c, -ey / 2), "F.Fab", 0.1))
    s.append(_rect(cx0, cy0, cx1, cy1, "F.CrtYd", 0.05))
    p1 = next((p for p in pads if p["num"] == "1"), pads[0])
    dx = p1["x"] - p1["cu"][0] / 2 - 0.3
    s.append(f'\t(fp_circle\n\t\t(center {_f(dx)} {_f(p1["y"])})\n\t\t(end {_f(dx + 0.1)} {_f(p1["y"])})\n'
             f'\t\t(stroke\n\t\t\t(width 0.2)\n\t\t\t(type solid)\n\t\t)\n\t\t(fill yes)\n\t\t(layer "F.SilkS")\n\t)\n')
    for d in pads:
        for x, y, w, h in d["apertures"]:
            s.append(_rect(x - w / 2, y - h / 2, x + w / 2, y + h / 2, "F.Mask", 0, "yes"))
    for d in pads:
        s.append(_pad(d))
    for d in pads:
        for x, y, w, h in d["paste_extra"]:
            s.append(f'\t(pad "" smd rect\n\t\t(at {_f(x)} {_f(y)})\n\t\t(size {_f(w)} {_f(h)})\n'
                     f'\t\t(layers "F.Paste")\n\t)\n')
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
