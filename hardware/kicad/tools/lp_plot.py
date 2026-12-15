"""Plotted land-pattern check (2a-1 review F1/F2): KiCad's own Gerber output
of every footprint is compared with its maker land_pattern record.

    python3 lp_plot.py <lib_dir> --out DIR [--json FILE] [--only NAME ...]

Each footprint with a land_pattern record is placed alone on a synthetic
board (the pinned image's EuroCard template, stripped to its layer stack
and setup) and plotted with the pinned kicad-cli to F/B.Cu, F/B.Mask,
F/B.Paste and Edge.Cuts.  The Gerbers are parsed into flashed apertures
(rect, oval, circle, RoundRect macro: centre, size, corner radius) and
regions.  Expected, from fpgen.features() (the same feature list
lib_check compares the .kicad_mod against):

  F.Cu      one flash per numbered pad: copper size and corner radius
  F.Mask    one flash per pad opening and per declared aperture (fpgen
            emits a separate aperture as an unnumbered F.Mask pad)
  F.Paste   one flash per paste aperture / window (size and radius)
  B.Mask    the back openings of declared npth alignment holes and of
            plated (drill) lands
  B.Cu      one flash per plated (drill) land, as on F.Cu
  In1.Cu, In2.Cu   the synthetic board is four-layer: one flash per
            plated land on each inner layer (the record's layer policy:
            inner lands present; 2f0dbd5 review 3)
  NPTH, PTH pseudo-layers from kicad-cli's Excellon drill export
            (plated and non-plated files apart): one hole per declared
            npth, and one per plated land, at its finished diameter
  B.Paste, Edge.Cuts   nothing

Placement: kicad-cli's pick-and-place export (all parts, and --smd-only)
lists the footprint once, and in the SMD-only file iff the provenance mount
is SMD (2f0dbd5 review 2: a doubled class or exclude_from_pos_files on a
placed part shows here).

Regions are never expected (no footprint artwork is declared as a
filled shape), so any region is undeclared artwork.

Anything else on those layers (a draw, an undeclared flash or region, a
wrong size or radius, clear polarity) is LP_PLOT.  This is the
independent half of LANDPATTERN: lib_check reads the .kicad_mod text,
this reads what a fab would receive.  Synthetic plots are inspection
evidence for the library, not product plots.
"""
from __future__ import annotations

import argparse
import json
import pathlib
import re
import subprocess
import sys
import tempfile

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import fpgen  # noqa: E402
import strictyaml  # noqa: E402
from kisexp import Q, dumps, find, find_all, parse  # noqa: E402

TEMPLATE = pathlib.Path("/usr/share/kicad/template/EuroCard160mmX100mm/EuroCard160mmX100mm.kicad_pcb")
KEEP = ("version", "generator", "generator_version", "general", "paper", "layers", "setup", "net")
ORIGIN = (100.0, 100.0)
LAYERS = ["F.Cu", "In1.Cu", "In2.Cu", "B.Cu", "F.Mask", "B.Mask", "F.Paste", "B.Paste", "Edge.Cuts"]
INNER = ("In1.Cu", "In2.Cu")  # the synthetic board is four-layer; fpgen.features names them In.Cu
DRILLS = ["NPTH", "PTH"]  # pseudo-layers: KiCad's Excellon drill files
TOL = 0.005


def parse_excellon(text):
    """KiCad Excellon (mm, decimal, absolute) -> the parse_gerber shape,
    holes as flash kind "hole".  A whitelist parser (be1286c F3): every
    line must be one of the records below; anything else (a slot G85, a
    route G00/G01/M15/M16, a modal or partial coordinate, inch units, an
    unknown header or body command) is reported in "unknown" and fails."""
    out = {"flash": [], "region": [], "draw": 0, "clear": 0, "unknown": []}
    tools, cur, body, metric, ended = {}, None, False, False, False
    for raw in text.splitlines():
        s = raw.strip()
        if not s or s.startswith(";"):
            continue  # blank line or comment (KiCad's TF attributes)
        if ended:
            out["unknown"].append(f"record after M30: {s}")
            continue
        if not body:
            if s in ("M48", "FMAT,2"):
                continue
            if re.fullmatch(r"METRIC(,(TZ|LZ))?", s):
                metric = True
                continue
            m = re.fullmatch(r"T(\d+)C(\d+(?:\.\d+)?)", s)
            if m:
                tools[int(m.group(1))] = float(m.group(2))
                continue
            if s == "%":
                body = True
                continue
            out["unknown"].append(f"header record {s}")
            continue
        if s in ("G90", "G05"):
            continue
        if s == "M30":
            ended = True
            continue
        m = re.fullmatch(r"T(\d+)", s)
        if m:
            cur = int(m.group(1))
            if cur not in tools:
                out["unknown"].append(f"tool T{cur} selected but not defined")
            continue
        m = re.fullmatch(r"X(-?\d+(?:\.\d+)?)Y(-?\d+(?:\.\d+)?)", s)
        if m:
            if cur not in tools:
                out["unknown"].append(f"hole with no tool: {s}")
                continue
            d = tools[cur]
            x, y = float(m.group(1)), float(m.group(2))
            out["flash"].append((round(x - ORIGIN[0], 4), round(-y - ORIGIN[1], 4), d, d, None, "hole"))
            continue
        out["unknown"].append(f"body record {s}")
    if not metric:
        out["unknown"].append("no METRIC header (units unknown)")
    if not ended:
        out["unknown"].append("no M30 end of program")
    return out


def board_text(fp_text):
    tree = parse(TEMPLATE.read_text())
    head = [c for c in tree[1:] if isinstance(c, list) and c and c[0] in KEEP]
    # four copper layers (2f0dbd5 review 3): a plated land must also plot
    # on In1.Cu and In2.Cu (KiCad 10 layer ids 4 and 6)
    lays = next(c for c in head if c[0] == "layers")
    names = [str(v[1]) for v in lays[1:] if isinstance(v, list) and len(v) > 1]
    if "In1.Cu" not in names:
        i = next(k for k, v in enumerate(lays) if isinstance(v, list) and len(v) > 1 and str(v[1]) == "B.Cu")
        lays[i:i] = [["4", Q("In1.Cu"), "signal"], ["6", Q("In2.Cu"), "signal"]]  # copper in stack order, B.Cu last
    fp = parse(fp_text)
    at = find(fp, "at")
    if at is None:
        fp.insert(2, ["at", f"{ORIGIN[0]:g}", f"{ORIGIN[1]:g}"])
    else:
        at[1:] = [f"{ORIGIN[0]:g}", f"{ORIGIN[1]:g}"]
    return dumps(["kicad_pcb"] + head + [fp]) + "\n"


CU4 = ["F.Cu", "In1.Cu", "In2.Cu", "B.Cu"]


def _drc_not_allowed(brd, rpt):
    """kicad-cli DRC of brd -> the items_not_allowed violations (list), or
    a str error"""
    r = subprocess.run(["kicad-cli", "pcb", "drc", "--format", "json", "--severity-all", "--units", "mm",
                        "--output", str(rpt), str(brd)], capture_output=True, text=True)
    if not rpt.exists():
        return f"kicad-cli pcb drc rc {r.returncode}: {(r.stderr or r.stdout)[-300:]}"
    try:
        data = json.loads(rpt.read_text())
    except ValueError as e:
        return f"DRC report unreadable: {e}"
    vs = list(data.get("violations") or [])
    return [v for v in vs if v.get("type") == "items_not_allowed"]


def keepout_drc(name, mod, lp, td, add):
    """738580e review 3: each keep-out rule area is enforced by KiCad's own
    DRC on the four-layer board, layer by layer.  The footprint is placed
    with KiCad's native loader (pcbnew.FootprintLoad from the library, at
    ORIGIN), so the rule area lands where KiCad puts it.  The footprint
    alone must trip nothing (its own pin lands are the only copper the area
    allows); then one board per copper layer carries a 0.2 mm no-net track
    across the area's centroid: DRC must report items_not_allowed exactly
    on the layers the record lists (*.Cu = all four) when the record
    forbids tracks.  -> {area/layer: flagged} for the report."""
    kos = fpgen.keepouts(lp)
    if not kos:
        return None
    shell = td / f"{name}-shell.kicad_pcb"
    shell.write_text(board_text(mod.read_text()))
    b0 = td / f"{name}-ko.kicad_pcb"
    # pcbnew's SWIG wrappers misbehave on a second LoadBoard in one process,
    # so the native placement runs in a child interpreter per footprint.
    r = subprocess.run([sys.executable, __file__, "--place", str(shell), str(mod.parent), name,
                        str(b0)], capture_output=True, text=True)
    if r.returncode != 0 or not b0.exists():
        add(f"{name}: keep-out DRC: native placement failed: {(r.stderr or r.stdout).strip()[-300:]}")
        return None
    base = b0.read_text().rstrip()  # KiCad's own placement; probes are appended as board tracks
    v = _drc_not_allowed(b0, td / f"{name}-ko.json")
    if isinstance(v, str):
        add(f"{name}: keep-out DRC: {v}")
        return None
    if v:
        add(f"{name}: keep-out DRC: the footprint alone trips items_not_allowed "
            f"({'; '.join(str(x.get('description')) for x in v)[:200]})")
    res = {}
    for k, ko in enumerate(kos):
        want_layers = set(CU4) if "*.Cu" in ko["layers"] else set(ko["layers"])
        cx = sum(p[0] for p in ko["polygon"]) / len(ko["polygon"])
        cy = sum(p[1] for p in ko["polygon"]) / len(ko["polygon"])
        x, y = ORIGIN[0] + cx, ORIGIN[1] + cy
        for li, lay in enumerate(CU4):
            seg = (f'\t(segment\n\t\t(start {x - 0.1:.4f} {y:.4f})\n\t\t(end {x + 0.1:.4f} {y:.4f})\n'
                   f'\t\t(width 0.1)\n\t\t(layer "{lay}")\n\t\t(net 0)\n'
                   f'\t\t(uuid "00000000-0000-4000-8000-{k:06d}{li:06d}")\n\t)\n')
            brd = td / f"{name}-ko{k}-{lay.replace('.', '_')}.kicad_pcb"
            brd.write_text(base[:-1] + seg + ")\n")
            v = _drc_not_allowed(brd, brd.with_suffix(".json"))
            if isinstance(v, str):
                add(f"{name}: keep-out DRC {lay}: {v}")
                continue
            flagged = bool(v)
            want = lay in want_layers and ko["rules"]["tracks"] == "not_allowed"
            res[f"{ko['name']}/{lay}"] = flagged
            if flagged != want:
                add(f"{name}: keep-out '{ko['name']}' {lay}: a track across it is "
                    f"{'flagged' if flagged else 'NOT flagged'} by DRC, expected "
                    f"{'flagged' if want else 'allowed'} (record layers {ko['layers']}, tracks "
                    f"{ko['rules']['tracks']})")
    return res

_NUM = re.compile(r"X(-?\d+)|Y(-?\d+)")


def parse_gerber(text):
    """-> {"flash": [(x, y, w, h, r|None, kind)], "region": [bbox], "draw": n,
           "clear": n}  (board mm, KiCad y-down, relative to ORIGIN)"""
    fs = re.search(r"%FSLAX(\d)(\d)Y(\d)(\d)\*%", text)
    dec = int(fs.group(2)) if fs else 6
    scale = 10 ** dec
    aps = {}
    # KiCad's free-polygon macros (a chamfered pad's mask): one outline
    # primitive with literal vertices and the rotation as $1
    free = {}
    for m in re.finditer(r"%AM(FreePoly\d+)\*\s*4,1,(\d+),([-\d.,\s]+),\$1\*%", text):
        v = [float(s) for s in m.group(3).replace("\n", "").split(",") if s.strip()]
        n = int(m.group(2))
        if len(v) == 2 * (n + 1):
            free[m.group(1)] = [(v[2 * i], v[2 * i + 1]) for i in range(n)]
    for m in re.finditer(r"%ADD(\d+)([A-Za-z_][\w.]*),?([^*%]*)\*%", text):
        code, kind, params = int(m.group(1)), m.group(2), m.group(3)
        p = [float(v) for v in params.split("X") if v]
        aps[code] = (kind, p)
    out = {"flash": [], "region": [], "draw": 0, "clear": 0, "unknown": []}
    cur, x, y = None, 0.0, 0.0
    in_region, pts = False, []
    for raw in re.split(r"\*", text):
        s = raw.strip().strip("%").strip()
        if not s:
            continue
        if s.startswith("LPC"):
            out["clear"] += 1
            continue
        if s == "G36":
            in_region, pts = True, []
            continue
        if s == "G37":
            in_region = False
            if pts:
                xs, ys = [p[0] for p in pts], [p[1] for p in pts]
                out["region"].append((round((min(xs) + max(xs)) / 2, 4), round((min(ys) + max(ys)) / 2, 4),
                                      round(max(xs) - min(xs), 4), round(max(ys) - min(ys), 4), len(pts)))
            continue
        m = re.fullmatch(r"(?:G54)?D(\d+)", s)
        if m and int(m.group(1)) >= 10:
            cur = int(m.group(1))
            continue
        m = re.match(r"((?:[XY]-?\d+)+)(D0[123])$", s)
        if not m:
            continue
        for a, b in _NUM.findall(m.group(1)):
            if a:
                x = int(a) / scale
            if b:
                y = int(b) / scale
        bx, by = round(x - ORIGIN[0], 4), round(-y - ORIGIN[1], 4)
        op = m.group(2)
        if in_region:
            pts.append((bx, by))
            continue
        if op == "D01":
            out["draw"] += 1
        elif op == "D03":
            kind, p = aps.get(cur, ("?", []))
            if kind == "R":
                out["flash"].append((bx, by, p[0], p[1], 0.0, "rect"))
            elif kind == "O":
                out["flash"].append((bx, by, p[0], p[1], None, "oval"))
            elif kind == "C":
                out["flash"].append((bx, by, p[0], p[0], None, "circle"))
            elif kind == "RoundRect" and len(p) >= 9:
                r = p[0]
                cx = [p[1], p[3], p[5], p[7]]
                cy = [p[2], p[4], p[6], p[8]]
                # corner-circle centres are in Gerber orientation (y up)
                ox, oy = (min(cx) + max(cx)) / 2, -(min(cy) + max(cy)) / 2
                out["flash"].append((round(bx + ox, 4), round(by + oy, 4),
                                     round(max(cx) - min(cx) + 2 * r, 4),
                                     round(max(cy) - min(cy) + 2 * r, 4), round(r, 4), "roundrect"))
            elif (re.fullmatch(r"Outline([4-8])P", kind) and len(p) == 2 * int(kind[7]) + 1) or kind in free:
                # a polygon flash: Outline<n>P (n vertices + rotation; a
                # chamfered land's copper and paste) or a FreePoly macro
                # (+ rotation; its mask); vertices are Gerber y-up offsets
                vs = free[kind] if kind in free else [(p[2 * i], p[2 * i + 1]) for i in range(len(p) // 2)]
                if abs(p[-1]) > 1e-9:
                    out["unknown"].append(f"aperture D{cur} {kind} rotated {p[-1]}")
                    continue
                pts = [(round(bx + vx, 4), round(by - vy, 4)) for vx, vy in vs]
                xs, ys = [q[0] for q in pts], [q[1] for q in pts]
                out["flash"].append((round((min(xs) + max(xs)) / 2, 4), round((min(ys) + max(ys)) / 2, 4),
                                     round(max(xs) - min(xs), 4), round(max(ys) - min(ys), 4), None, "poly", pts))
            else:
                out["unknown"].append(f"aperture D{cur} {kind} {p}")
    return out


def _seg_dist(px, py, a, b):
    ax, ay = a
    bx, by = b
    dx, dy = bx - ax, by - ay
    t = 0.0 if dx == dy == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return ((px - ax - t * dx) ** 2 + (py - ay - t * dy) ** 2) ** 0.5


def chamfer_match(want, pts):
    """a plotted polygon is the record's chamfered land grown by margin m:
    with m = 0 the vertices are exactly the clipped rect's; with m > 0
    every vertex lies m from the clipped copper outline (KiCad's rounded
    growth, chords of the corner arcs), so a missing or moved clip fails"""
    _lay, x, y, w2, h2, _k, _r, (corner, leg, m) = want
    cu = fpgen.chamfer_poly(x, y, w2 - 2 * m, h2 - 2 * m, (corner, leg))
    if m == 0:
        return len(pts) == len(cu) and all(any(abs(a - c) <= TOL and abs(b - d) <= TOL for c, d in cu)
                                           for a, b in pts)
    edges = list(zip(cu, cu[1:] + cu[:1]))
    return len(pts) > len(cu) and all(abs(min(_seg_dist(a, b, e0, e1) for e0, e1 in edges) - m) <= TOL
                                      for a, b in pts)


def got_features(g, lay):
    out = []
    for x, y, w, h, r, kind, *pts in g["flash"]:
        if kind == "poly":
            out.append((lay, x, y, w, h, "poly", None, pts[0]))
            continue
        if kind == "hole":
            out.append((lay, x, y, w, h, "hole", None))
        elif kind == "oval" or kind == "circle":
            out.append((lay, x, y, w, h, "oval", None))
        else:
            out.append((lay, x, y, w, h, "rrect", r))
    return out


def _same(a, b):
    """a: plotted, b: expected"""
    if b[5] == "chamfer":
        return a[0] == b[0] and a[5] == "poly" and all(abs(p - q) <= TOL for p, q in zip(a[1:5], b[1:5])) \
            and chamfer_match(b, a[7])
    if a[0] != b[0] or a[5] != b[5] or any(abs(p - q) > TOL for p, q in zip(a[1:5], b[1:5])):
        return False
    if a[6] is None or b[6] is None:
        return a[6] is None and b[6] is None
    return abs(a[6] - b[6]) <= TOL


def compare(name, exp, got, add):
    for lay in LAYERS + DRILLS:
        g = got.get(lay)
        if g is None:
            continue
        if g["draw"]:
            add(f"{name}: {lay}: {g['draw']} drawn stroke(s) (undeclared artwork: lines/arcs/outlines)")
        if g["clear"]:
            add(f"{name}: {lay}: clear-polarity (negative) artwork")
        for u in g["unknown"]:
            add(f"{name}: {lay}: unsupported {u}")
        for h in g["region"]:
            add(f"{name}: {lay}: undeclared region bbox {h[:4]} ({h[4]} vertices)")
        left = got_features(g, lay)
        for w in [f for f in exp if f[0] == lay or (lay in INNER and f[0] == "In.Cu")]:
            w = (lay,) + tuple(w[1:])
            hit = next((h for h in left if _same(h, w)), None)
            if hit is None:
                add(f"{name}: {lay}: expected {w[5]} at ({w[1]}, {w[2]}) {w[3]} x {w[4]} r {w[6]} not plotted")
            else:
                left.remove(hit)
        for h in left:
            add(f"{name}: {lay}: undeclared {h[5]} at ({h[1]}, {h[2]}) {h[3]} x {h[4]} r {h[6]}")

def _pos_rows(brd, dest, smd_only):
    args = ["kicad-cli", "pcb", "export", "pos", "--output", str(dest), "--format", "csv", "--units", "mm",
            "--side", "both"] + (["--smd-only"] if smd_only else []) + [str(brd)]
    r = subprocess.run(args, capture_output=True, text=True)
    if r.returncode:
        return None, f"rc {r.returncode}: {(r.stderr or r.stdout)[-300:]}"
    rows = [ln for ln in dest.read_text().splitlines()[1:] if ln.strip()]
    return rows, None


def placement(name, brd, gd, ent, add, fp=None):
    """2f0dbd5 review 2, the actual placement output: kicad-cli's
    pick-and-place file must list the part (one row), and the SMD-only file
    must list it iff the provenance mount is SMD.  The expectation is the
    record's mount, not the footprint's attr text.  fbb4b40 review 2: the
    one exception is lib_check.bare_pad_exempt (the same predicate as the
    static check) with exclude_from_pos_files: then BOTH files must have
    zero rows, and a zero-row file is the valid result."""
    import lib_check
    want_smd = (ent.get("mount") if isinstance(ent, dict) else None) != "THT"
    toks = [str(a) for at in (fp or []) if isinstance(at, list) and at and at[0] == "attr" for a in at[1:]]
    excluded = "exclude_from_pos_files" in toks
    exempt = excluded and fp is not None and lib_check.bare_pad_exempt(name, fp)[0]
    out = {"exempt_zero_rows": exempt}
    for smd_only in (False, True):
        rows, err = _pos_rows(brd, gd / f"pos{'-smd' if smd_only else ''}.csv", smd_only)
        key = "smd_only" if smd_only else "all"
        if err:
            add(f"{name}: kicad-cli pos export ({key}) {err}")
            return out
        out[key] = len(rows)
        want = 0 if exempt else ((1 if want_smd else 0) if smd_only else 1)
        if len(rows) != want:
            add(f"{name}: placement file ({key}) lists {len(rows)} row(s), expected {want} "
                f"(mount {'SMD' if want_smd else 'THT'}): the part {'is missing from' if len(rows) < want else 'is wrongly in'} "
                "the pick-and-place output")
    return out


def run(lib, out, only=None):
    prov = strictyaml.load((lib / "provenance.yaml").read_text())
    fps = prov.get("footprints") or {}
    findings, report = [], {}
    add = lambda m: findings.append({"code": "LP_PLOT", "msg": m})  # noqa: E731
    out.mkdir(parents=True, exist_ok=True)
    for f in sorted((lib / "thermostat.pretty").glob("*.kicad_mod")):
        name = f.stem
        if only and name not in only:
            continue
        ent = fps.get(name)
        lp = ent.get("land_pattern") if isinstance(ent, dict) else None
        if lp is None:
            add(f"{name}: no land_pattern record (cannot compare the plot)")
            continue
        try:
            exp = fpgen.features(lp)
        except (KeyError, TypeError, ValueError) as e:
            add(f"{name}: land_pattern unreadable: {e}")
            continue
        with tempfile.TemporaryDirectory(prefix="elec-sch-lp-") as td:
            td = pathlib.Path(td)
            brd = td / f"{name}.kicad_pcb"
            brd.write_text(board_text(f.read_text()))
            gd = out / name
            gd.mkdir(parents=True, exist_ok=True)
            r = subprocess.run(["kicad-cli", "pcb", "export", "gerbers", "--output", str(gd) + "/",
                                "--layers", ",".join(LAYERS), "--no-protel-ext", str(brd)],
                               capture_output=True, text=True)
            if r.returncode:
                add(f"{name}: kicad-cli gerber export rc {r.returncode}: {(r.stderr or r.stdout)[-300:]}")
                continue
            got = {}
            for lay in LAYERS:
                g = list(gd.glob(f"*-{lay.replace('.', '_')}.gbr"))
                got[lay] = parse_gerber(g[0].read_text()) if g else None
                if not g:
                    add(f"{name}: {lay}: no Gerber produced")
            got = {k: v for k, v in got.items() if v is not None}
            # holes: KiCad's Excellon output, plated and non-plated apart
            dd = gd / "drill"
            dd.mkdir(exist_ok=True)
            r = subprocess.run(["kicad-cli", "pcb", "export", "drill", "--output", str(dd) + "/",
                                "--format", "excellon", "--excellon-separate-th", "--excellon-units", "mm",
                                "--excellon-zeros-format", "decimal", str(brd)],
                               capture_output=True, text=True)
            if r.returncode:
                add(f"{name}: kicad-cli drill export rc {r.returncode}: {(r.stderr or r.stdout)[-300:]}")
                continue
            for lay in DRILLS:
                files = list(dd.glob(f"*-{lay}.drl"))
                got[lay] = parse_excellon(files[0].read_text()) if files else \
                    {"flash": [], "region": [], "draw": 0, "clear": 0, "unknown": []}
            compare(name, exp, got, add)
            pos = placement(name, brd, gd, ent, add, parse(f.read_text()))
            ko = keepout_drc(name, f, lp, td, add)
            report[name] = {k: {"flash": v["flash"], "region": v["region"], "draw": v["draw"]}
                            for k, v in got.items()}
            report[name]["pos"] = pos
            if ko is not None:
                report[name]["keepout_drc"] = ko
    return findings, report


def _place(shell, libdir, name, out):
    import pcbnew
    mm = pcbnew.FromMM
    b = pcbnew.LoadBoard(shell)
    for fp in list(b.GetFootprints()):
        b.Remove(fp)
    fp = pcbnew.FootprintLoad(libdir, name)
    if fp is None:
        sys.exit(f"pcbnew.FootprintLoad({libdir}, {name}) failed")
    fp.SetPosition(pcbnew.VECTOR2I(mm(ORIGIN[0]), mm(ORIGIN[1])))
    b.Add(fp)
    pcbnew.SaveBoard(out, b)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("lib")
    ap.add_argument("--out", required=True)
    ap.add_argument("--json")
    ap.add_argument("--only", nargs="*")
    a = ap.parse_args()
    findings, report = run(pathlib.Path(a.lib), pathlib.Path(a.out), a.only)
    (pathlib.Path(a.out) / "lp_plot.json").write_text(json.dumps(report, indent=1) + "\n")
    if a.json:
        pathlib.Path(a.json).write_text(json.dumps(findings, indent=1) + "\n")
    for x in findings:
        print(f"{x['code']}: {x['msg']}")
    print(f"lp_plot: {len(report)} footprint(s) plotted, {len(findings)} finding(s)")
    sys.exit(1 if findings else 0)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--place"]:
        _place(*sys.argv[2:6])
        sys.exit(0)
    main()
