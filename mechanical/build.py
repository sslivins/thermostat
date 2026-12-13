# Thermostat enclosure skeleton: parametric FreeCAD model, checks and exports.
#
# Run headless with FreeCAD 1.0.2 (see docker/Dockerfile and run.sh):
#   CANDIDATES=P35,P40,P40U freecadcmd build.py
#
# Units: mm. Origin: wall plane (z = 0) at the centre of the wall plate, which
# is also the nominal centre of a single-gang box. +x right and +y up as seen
# from the room, +z out of the wall toward the room.
#
# Every dimension lives in the "Params" spreadsheet (inputs and derived
# formulas); every solid below binds its size and placement to spreadsheet
# aliases by expression, so editing a cell in the FreeCAD GUI and pressing
# recompute updates the model. Slot counts are fixed by this script.

import csv
import hashlib
import json
import math
import os
import sys

import FreeCAD as App
import Part
import Import
import Mesh
import MeshPart

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in dir() else os.getcwd()
if not os.path.exists(os.path.join(HERE, "params", "base.csv")):
    HERE = os.environ.get("MECH_DIR", os.getcwd())
OUT = os.path.join(HERE, "out")
sys.path.insert(0, HERE)
import id_fx as idfx  # noqa: E402  futuristic ID directions D1-D4 (id_variant 4..7)
EPS_VOL = 1e-3  # mm^3; solids sharing faces give ~0 common volume

SHEET = "Params"


def P(alias):
    return f"{SHEET}.{alias}"


# ---------------------------------------------------------------- parameters

def load_params(candidate):
    rows = []
    with open(os.path.join(HERE, "params", "base.csv"), newline="") as f:
        for r in csv.DictReader(f):
            rows.append(dict(r))
    over = {}
    notes = {}
    # v1.9: an ID variant "P40_B" inherits every "P40" override, then applies its own
    chain = [candidate.split("_")[0], candidate] if "_" in candidate else [candidate]
    with open(os.path.join(HERE, "params", "candidates.csv"), newline="") as f:
        crows = list(csv.DictReader(f))
    for c in chain:
        for r in crows:
            if r["candidate"] == c:
                over[r["alias"]] = r["value"]
                notes[r["alias"]] = r["note"]
    if not any(r["candidate"] == candidate for r in crows):
        over = {}
    if not over:
        raise SystemExit(f"unknown candidate {candidate}")
    for r in rows:
        if r["alias"] in over:
            r["value"] = over.pop(r["alias"])
            r["status"] = "candidate"
            r["note"] = notes[r["alias"]]
    if over:
        raise SystemExit(f"overrides for unknown aliases: {sorted(over)}")
    return rows


def make_sheet(doc, rows):
    sh = doc.addObject("Spreadsheet::Sheet", SHEET)
    for col, title in zip("ABCDE", ["alias", "value", "unit", "status", "note"]):
        sh.set(f"{col}1", title)
    for i, r in enumerate(rows, start=2):
        sh.set(f"A{i}", r["alias"])
        sh.set(f"B{i}", r["value"])
        sh.setAlias(f"B{i}", r["alias"])
        sh.set(f"C{i}", r["unit"])
        sh.set(f"D{i}", r["status"])
        sh.set(f"E{i}", "'" + r["note"])
    doc.recompute()
    return sh


def sheet_values(sh, rows):
    vals = {}
    for r in rows:
        v = sh.get(r["alias"])
        if hasattr(v, "Value"):
            v = v.Value
        vals[r["alias"]] = float(v)
    return vals


# ------------------------------------------------------------ geometry utils

def box(doc, name, L, W, H, x, y, z):
    """Part::Box bound to expressions: size L (x), W (y), H (z), corner (x,y,z)."""
    o = doc.addObject("Part::Box", name)
    for prop, e in (("Length", L), ("Width", W), ("Height", H),
                    (".Placement.Base.x", x), (".Placement.Base.y", y),
                    (".Placement.Base.z", z)):
        o.setExpression(prop, str(e))
    return o


def cbox(doc, name, w, h, d, cx, cy, z0):
    """Box centred on (cx, cy) in x/y, from z0 upward by d."""
    return box(doc, name, w, h, d, f"({cx}) - ({w})/2", f"({cy}) - ({h})/2", z0)


def cyl(doc, name, d, length, x, y, z, axis="z"):
    o = doc.addObject("Part::Cylinder", name)
    o.setExpression("Radius", f"({d})/2")
    o.setExpression("Height", str(length))
    if axis == "y":
        o.Placement.Rotation = App.Rotation(App.Vector(1, 0, 0), -90)
    elif axis == "x":
        o.Placement.Rotation = App.Rotation(App.Vector(0, 1, 0), 90)
    o.setExpression(".Placement.Base.x", str(x))
    o.setExpression(".Placement.Base.y", str(y))
    o.setExpression(".Placement.Base.z", str(z))
    return o


def fuse(doc, name, shapes):
    o = doc.addObject("Part::MultiFuse", name)
    o.Shapes = shapes
    o.Refine = True
    return o


def cut(doc, name, base, tool):
    o = doc.addObject("Part::Cut", name)
    o.Base = base
    o.Tool = tool
    o.Refine = True
    return o


def slot_x(doc, name, length, d, cx, cy, z0, t):
    """Slot elongated along x (stadium), through thickness t in z."""
    b = cbox(doc, name + "_b", length, d, t, cx, cy, z0)
    c1 = cyl(doc, name + "_c1", d, t, f"({cx}) - ({length})/2", cy, z0)
    c2 = cyl(doc, name + "_c2", d, t, f"({cx}) + ({length})/2", cy, z0)
    return fuse(doc, name, [b, c1, c2])


# -------------------------------------------------------------------- model

def build(doc, v):
    parts = {}
    tools = []
    big = 50  # mm overshoot for through-cuts

    # --- wall plate ----------------------------------------------------------
    plate_blank = cbox(doc, "PlateBlank", P("plate_s"), P("plate_s"), P("plate_t"), 0, 0, 0)
    ptools = [cbox(doc, "WireOpening", P("open_w"), P("open_h"), P("plate_t") + " + 2",
                   0, P("open_y"), -1)]
    for s, sy in (("T", P("box_pitch") + "/2"), ("B", "-" + P("box_pitch") + "/2")):
        ptools.append(slot_x(doc, f"BoxSlot{s}", P("box_slot"), P("box_hole_d"), 0, sy,
                             -1, P("plate_t") + " + 2"))
    for s, sx in (("L", "-" + P("anchor_x")), ("R", P("anchor_x"))):
        ptools.append(cyl(doc, f"Anchor{s}", P("anchor_d"), P("plate_t") + " + 2",
                          sx, P("anchor_y"), -1))
    # R_S plate pocket (concept s14.11); extended in y when the option D can is fitted (s14.14/s14.15)
    py0, py1, pt = (("optd_pocket_y0", "optd_pocket_y1", "optd_pocket_t") if v["optd_enable"] >= 0.5
                    else ("rs_pocket_y0", "rs_pocket_y1", "rs_pocket_t"))
    ptools.append(box(doc, "RSPlatePocket", f"{P('rs_pocket_x1')} - {P('rs_pocket_x0')}",
                      f"{P(py1)} - {P(py0)}", f"{P(pt)} + 1", P("rs_pocket_x0"), P(py0),
                      f"{P('plate_t')} - {P(pt)}"))
    if v["rad_enable"] >= 0.5:
        # v2.0/v2.1 ABS-P (contract v0.9 B17, MISC31): absorber pocket in the plate face behind the radar
        # tab; v2.1 rectangle with a circular bite that keeps a plate land under the right anchor screw head
        # (replaces the v2.0 rectangular notch that cut into the A121 projection)
        az = f"{P('plate_t')} - {P('abs_pocket_t')}"
        prect = box(doc, "AbsPocketRect", f"{P('abs_x1')} - {P('abs_x0')}", f"{P('abs_yn')} - {P('abs_y0')}",
                    f"{P('abs_pocket_t')} + 1", P("abs_x0"), P("abs_y0"), az)
        pland = cyl(doc, "AbsHeadLand", P("abs_land_d"), f"{P('plate_t')} + 2", P("anchor_x"), P("anchor_y"), -1)
        ptools.append(cut(doc, "AbsPocket", prect, pland))
        a_r = Part.makeBox(v["abs_x1"] - v["abs_x0"], v["abs_yn"] - v["abs_y0"], v["abs_stack_max"],
                           App.Vector(v["abs_x0"], v["abs_y0"], v["plate_t"] - v["abs_pocket_t"]))
        a_c = Part.makeCylinder(v["abs_land_d"] / 2, v["plate_t"] + 2, App.Vector(v["anchor_x"], v["anchor_y"], -1))
        ab = doc.addObject("Part::Feature", "Absorber")
        ab.Shape = a_r.cut(a_c).removeSplitter()  # modelled at the stack maximum on the nominal floor
        parts["Absorber"] = ab
    plate = cut(doc, "WallPlate", plate_blank, fuse(doc, "PlateTools", ptools))
    parts["WallPlate"] = plate

    # Screw head keepouts (steel; also used by the antenna check)
    heads = []
    for s, (sx, sy) in {"BoxT": ("0", P("box_pitch") + "/2"),
                        "BoxB": ("0", "-" + P("box_pitch") + "/2"),
                        "AncL": ("-" + P("anchor_x"), P("anchor_y")),
                        "AncR": (P("anchor_x"), P("anchor_y"))}.items():
        heads.append(cyl(doc, f"Head{s}", P("screw_head_d"), P("screw_head_h"), sx, sy, P("plate_t")))
    parts["ScrewHeads"] = fuse(doc, "ScrewHeads", heads)

    # --- terminal board on the plate (envelopes) ------------------------------
    tb_z = f"{P('plate_t')} + {P('tb_standoff')}"
    parts["TerminalBoard"] = box(doc, "TerminalBoard", P("tb_w"), P("tb_h"), P("tb_t"),
                                 "-" + P("tb_w") + "/2", P("tb_y0"), tb_z)
    parts["Terminals"] = box(doc, "Terminals", f"{P('term_n')}*{P('term_pitch')}", P("term_d"),
                             P("term_h"), f"-{P('term_n')}*{P('term_pitch')}/2", P("tb_y0"),
                             f"{tb_z} + {P('tb_t')}")
    parts["ContactZone"] = box(doc, "ContactZone", P("cz_w"), P("cz_h"),
                               f"{P('z_mb0')} - ({tb_z} + {P('tb_t')})",
                               "-" + P("cz_w") + "/2", f"{P('tb_y0')} + {P('tb_h')} - {P('cz_h')} - 1",
                               f"{tb_z} + {P('tb_t')}")

    # --- main board ---------------------------------------------------------
    mb_main = box(doc, "MB_main", P("mb_w"), P("mb_h"), P("mb_t"), "-" + P("mb_w") + "/2",
                  P("mb_y0"), P("z_mb0"))
    mb_tab = box(doc, "MB_sensorTab", P("tab_w"), f"{P('mb_y0')} - {P('tab_y0')} + 0.01",
                 P("mb_t"), "-" + P("tab_w") + "/2", P("tab_y0"), P("z_mb0"))
    mb_btn = box(doc, "MB_buttonTab", P("btntab_w"), f"{P('mb_y0')} - (-{P('inner')}/2 + 4) + 0.01",
                 P("mb_t"), f"{P('btn_x')} - {P('btntab_w')}/2", f"-{P('inner')}/2 + 4", P("z_mb0"))
    mb_parts = [mb_main, mb_tab, mb_btn]
    if v["rad_enable"] >= 0.5:
        # B17 radar tab (v2.0 CR-3, contract v0.9: x +25..+37, down to y -50.3; outline as the v1.9 PIR tab)
        mb_parts.append(box(doc, "MB_radTab", P("rad_tab_w"), f"{P('mb_y0')} - {P('rad_tab_y0')} + 0.01",
                            P("mb_t"), f"{P('rad_tab_x')} - {P('rad_tab_w')}/2", P("rad_tab_y0"), P("z_mb0")))
    mb = fuse(doc, "MainBoard", mb_parts)
    holes = [cyl(doc, f"MBHole{i}", "2.2", f"{P('mb_t')} + 2", f"{sx}{P('boss_x')}", P(yy), f"{P('z_mb0')} - 1")
             for i, (sx, yy) in enumerate((("-", "boss_yt"), ("", "boss_yt"), ("-", "boss_yb"), ("", "boss_yb")))]
    parts["MainBoard"] = cut(doc, "MainBoardDrilled", mb, fuse(doc, "MBHoles", holes))

    # R_S + TCO1 sleeved group envelope on the board back (contract v0.8 F11; electronics owns)
    sl = P("rs_sleeve_t")
    parts["RS_Group"] = box(doc, "RS_Group", f"{P('rs_l')} + 2*{sl}",
                            f"{P('rs_y0')} + {P('rs_d')} - {P('tco1_y0')} + 2*{sl}",
                            f"{P('rs_d')} + 2*{sl}", f"{P('rs_x0')} - {sl}", f"{P('tco1_y0')} - {sl}",
                            f"{P('z_mb0')} - {P('rs_standoff')} - {P('rs_d')} - {sl}")
    # Option D: board-mounted steel can (fence + lid) around the group, open face on the board
    if v["optd_enable"] >= 0.5:
        ct = P("optd_can_t")
        cw = f"{P('optd_can_x1')} - {P('optd_can_x0')}"
        chh = f"{P('optd_can_y1')} - {P('optd_can_y0')}"
        can_o = box(doc, "RS_CanOuter", cw, chh, f"{P('z_mb0')} - {P('optd_can_z0')}",
                    P("optd_can_x0"), P("optd_can_y0"), P("optd_can_z0"))
        can_i = box(doc, "RS_CanInner", f"{cw} - 2*{ct}", f"{chh} - 2*{ct}",
                    f"{P('z_mb0')} - {P('optd_can_z0')} - {ct} + 1",
                    f"{P('optd_can_x0')} + {ct}", f"{P('optd_can_y0')} + {ct}", f"{P('optd_can_z0')} + {ct}")
        parts["RS_Can"] = cut(doc, "RS_Can", can_o, can_i)

    # Height-zone envelopes on the main board (proposals for the interface contract)
    tall_x0 = f"{P('tb_w')}/2 + 1"
    tall_w = f"{P('mb_w')}/2 - ({tall_x0})"
    tall_z0 = f"{P('plate_t')} + {P('back_clr')}"
    parts["Zone_BackTallR"] = box(doc, "Zone_BackTallR", tall_w, f"{P('tall_y1')} - {P('tall_y0')}",
                                  f"{P('z_mb0')} - ({tall_z0})", tall_x0, P("tall_y0"), tall_z0)
    if v["tall_left"] >= 0.5:
        parts["Zone_BackTallL"] = box(doc, "Zone_BackTallL", tall_w, f"{P('tall_y1')} - {P('tall_y0')}",
                                      f"{P('z_mb0')} - ({tall_z0})", f"-{P('mb_w')}/2",
                                      P("tall_y0"), tall_z0)
    parts["Zone_FrontUnderPanel"] = cbox(doc, "Zone_FrontUnderPanel", P("panel_ctp_w"), P("panel_ctp_h"),
                                         P("front_comp_h"), 0, P("panel_cy"), P("z_mb1"))
    parts["Zone_Antenna"] = box(doc, "Zone_Antenna", f"{P('ant_x1')} - {P('ant_x0')}",
                                f"{P('ant_y1')} - {P('ant_y0')}", f"{P('z_pan1')} - {P('plate_t')}",
                                P("ant_x0"), P("ant_y0"), P("plate_t"))
    # 15 F cell reference envelope (metal can), lying along y in the right tall zone
    parts["Cell15F"] = cyl(doc, "Cell15F", P("cell_d"), P("cell_l"),
                           f"{tall_x0} + ({tall_w})/2", f"-{P('cell_l')}/2",
                           f"{P('z_mb0')} - {P('cell_d')}/2 - 0.3", axis="y")
    parts["SensorSHT4x"] = cbox(doc, "SensorSHT4x", "1.5", "1.5", "0.5", 0, P("sht_y"), P("z_mb1"))

    # --- panel envelope -----------------------------------------------------
    parts["Panel"] = cbox(doc, "Panel", P("panel_ctp_w"), P("panel_ctp_h"), P("panel_t"),
                          0, P("panel_cy"), P("z_pan0"))

    # --- body ---------------------------------------------------------------
    outer = cbox(doc, "BodyOuter", P("face"), P("face"), P("depth"), 0, 0, 0)
    cavity = cbox(doc, "BodyCavity", P("inner"), P("inner"), P("z_pan1"), 0, 0, -1)
    cavity.setExpression("Height", f"{P('z_pan1')} + 1")
    # v1.7: window = active area (w x h) + margins, centred on the active area (panel_cy + aa_dy)
    window = cbox(doc, "Window", P("window"), P("window_h"), P("front_t") + " + 2", 0,
                  f"{P('panel_cy')} + {P('aa_dy')}",
                  f"{P('z_pan1')} - 1")
    pocket = cbox(doc, "PanelPocket", f"{P('panel_ctp_w')} + 2*{P('pocket_clr')}",
                  f"{P('panel_ctp_h')} + 2*{P('pocket_clr')}", P("panel_t"), 0, P("panel_cy"), P("z_pan0"))
    shell = cut(doc, "BodyShell", outer, fuse(doc, "BodyVoids", [cavity, window]))

    adds = []
    for i, (sx, yy) in enumerate((("-", "boss_yt"), ("", "boss_yt"), ("-", "boss_yb"), ("", "boss_yb"))):
        adds.append(cyl(doc, f"Boss{i}", P("boss_d"), f"{P('z_pan1')} - {P('z_mb1')} + 0.01",
                        f"{sx}{P('boss_x')}", P(yy), P("z_mb1")))
    chx = f"{P('ch_w')}/2 + {P('ch_wall_t')}"
    ch_d = f"{P('z_pan1')} - {P('ch_z0')} + 0.01"
    baffle = box(doc, "Baffle", f"2*({chx})", P("baffle_t"), ch_d, f"-({chx})", P("baffle_y0"), P("ch_z0"))
    adds.append(baffle)
    for s, x0 in (("L", f"-({chx})"), ("R", f"{P('ch_w')}/2")):
        adds.append(box(doc, f"ChamberWall{s}", P("ch_wall_t"), f"{P('baffle_y0')} + {P('inner')}/2 + 0.01",
                        ch_d, x0, f"-{P('inner')}/2 - 0.01", P("ch_z0")))
    adds.append(box(doc, "ChamberRear", f"2*({chx})", f"{P('baffle_y1')} + {P('inner')}/2 + 0.01",
                    P("ch_wall_t"), f"-({chx})", f"-{P('inner')}/2 - 0.01", P("ch_z0")))
    if v["optd_enable"] >= 0.5:
        # v1.7 O31 ruling: front wall within 15 mm of the can thickened inward to >= 2.0 where
        # nothing sits behind it (above the panel pocket); the bezel strip on the glass stays front_t.
        adds.append(box(doc, "FrontPadCan", f"{P('optd_can_x1')} - {P('optd_can_x0')} + 30",
                        f"{P('inner')}/2 - ({P('panel_cy')} + {P('panel_ctp_h')}/2 + {P('pocket_clr')}) + 0.01",
                        f"{P('optd_front_pad_t')} + 0.01", f"{P('optd_can_x0')} - 15",
                        f"{P('panel_cy')} + {P('panel_ctp_h')}/2 + {P('pocket_clr')}",
                        f"{P('z_pan1')} - {P('optd_front_pad_t')}"))
    if v["rad_enable"] >= 0.5:
        # v2.0 W1F radome: the chin front wall thickened inward locally so the window is rad_win_t thick
        # with its outer face flush with the chin (z = depth); runs down into the chin floor.
        # abs() keeps the feature valid if front_t ever exceeds rad_win_t (e.g. the front_t + 1 smoke
        # test); the W1F thickness rule then fails, as it should.
        pt_ = f"abs({P('rad_win_t')} - {P('front_t')})"
        adds.append(box(doc, "RadomePad", f"{P('rad_pad_x1')} - {P('rad_pad_x0')}",
                        f"{P('rad_pad_y1')} + {P('inner')}/2 + 0.01", f"{pt_} + 0.01",
                        P("rad_pad_x0"), f"-{P('inner')}/2 - 0.01", f"{P('z_pan1')} - {pt_}"))
    body_solid = fuse(doc, "BodySolid", [shell] + adds)

    vt = []
    # sensor tab and button-tab slots through the baffle region
    vt.append(box(doc, "TabSlot", f"{P('tab_w')} + 2*{P('slot_clr')}", f"{P('baffle_t')} + 2",
                  f"{P('mb_t')} + 2*{P('slot_clr')}", f"-{P('tab_w')}/2 - {P('slot_clr')}",
                  f"{P('baffle_y0')} - 1", f"{P('z_mb0')} - {P('slot_clr')}"))
    # chamber inlets: underside slots
    zin0 = f"{P('ch_z0')} + {P('ch_wall_t')} + 1"
    zin_len = f"{P('z_pan1')} - 1 - ({zin0})"
    for i in range(6):
        xc = f"({i} - 2.5)*5"
        vt.append(box(doc, f"VentIn{i}", P("vent_w"), f"{P('body_wall')} + 2", zin_len,
                      f"{xc} - {P('vent_w')}/2", f"-{P('face')}/2 - 1", zin0))
    # chamber outlets: front chin slots
    for i in range(6):
        xc = f"({i} - 2.5)*5"
        vt.append(box(doc, f"VentChin{i}", P("vent_w"), f"{P('chin_h')} - 4", f"{P('front_t')} + 2",
                      f"{xc} - {P('vent_w')}/2", f"-{P('inner')}/2 + 2", f"{P('z_pan1')} - 1"))
    # main cavity intakes: lower side walls, above the baffle
    for s, x0 in (("L", f"-{P('face')}/2 - 1"), ("R", f"{P('inner')}/2 - 1")):
        for i in range(4):
            vt.append(box(doc, f"VentSide{s}{i}", f"{P('body_wall')} + 2", P("vent_w"), "10",
                          x0, f"{P('baffle_y1')} + 3 + {i}*4", f"{P('z_mb0')} - 5"))
    # exhaust: top slots
    for i in range(10):
        xc = f"({i} - 4.5)*6"
        vt.append(box(doc, f"VentTop{i}", P("vent_w"), f"{P('body_wall')} + 2", f"{P('depth')} - 8",
                      f"{xc} - {P('vent_w')}/2", f"{P('inner')}/2 - 1", "4"))
    # ambient light window (v1.9: D3 at (als_x, als_y), F6 +/-31) and recovery pin hole
    vt.append(cyl(doc, "ALSWindow", P("als_d"), f"{P('front_t')} + 2", P("als_x"),
                  P("als_y") if v["rad_enable"] >= 0.5 else f"-{P('inner')}/2 + {P('chin_h')}/2",
                  f"{P('z_pan1')} - 1"))
    if v["rad_enable"] >= 0.5:
        # v2.0 A121 envelope (v2.1: 5.2 along x, 5.5 along y; at the typical height 0.821, contract d1 7.90
        # nominal), and the beam zone (two-plane frustum from the package edge at the A121 top to the
        # window inner face; H-plane along x, E-plane along y)
        hn = v["rad_h_typ"]
        z0 = v["z_mb1"] + hn
        zw = v["depth"] - v["rad_win_t"]
        rd = doc.addObject("Part::Feature", "Radar")
        rd.Shape = Part.makeBox(v["rad_pkg_x"], v["rad_pkg_y"], hn,
                                App.Vector(v["rad_x"] - v["rad_pkg_x"] / 2, v["rad_y"] - v["rad_pkg_y"] / 2, v["z_mb1"]))
        parts["Radar"] = rd
        a = v["rad_ap_half"]
        hx = a + (zw - z0) * math.tan(math.radians(v["rad_hpbw_x"] / 2))
        hy = a + (zw - z0) * math.tan(math.radians(v["rad_hpbw_y"] / 2))
        cx, cy = v["rad_x"], v["rad_y"]
        w0 = rect_wire(cx - a, cx + a, cy - a, cy + a, z0)
        w1 = rect_wire(cx - hx, cx + hx, cy - hy, cy + hy, zw - 0.001)
        bm = doc.addObject("Part::Feature", "Zone_RadarBeam")
        bm.Shape = Part.makeLoft([w0, w1], True, True)
        parts["Zone_RadarBeam"] = bm
    vt.append(cyl(doc, "RecoveryPinHole", P("pinhole_d"), f"{P('body_wall')} + 2", P("btn_x"),
                  f"-{P('face')}/2 - 1", f"{P('z_mb0')} + {P('mb_t')}/2", axis="y"))
    body = cut(doc, "Body", body_solid, fuse(doc, "BodyCuts", vt))
    parts["Body"] = body
    _ = pocket  # pocket is the cavity itself in this skeleton (panel held by lip + bosses)
    doc.removeObject(pocket.Name)
    return parts


# ------------------------------------------------------------- ID variants

def rrect_wire(x0, x1, y0, y1, r, z):
    """Closed rounded-rectangle wire in the plane z (8 edges; r > 0)."""
    V = App.Vector
    c = math.cos(math.pi / 4)
    e = []
    corners = [((x1 - r, y0 + r), -90), ((x1 - r, y1 - r), 0), ((x0 + r, y1 - r), 90), ((x0 + r, y0 + r), 180)]
    for (cx, cy), a0 in corners:
        a = math.radians(a0)
        p1 = V(cx + r * math.cos(a), cy + r * math.sin(a), z)
        pm = V(cx + r * math.cos(a + math.pi / 4), cy + r * math.sin(a + math.pi / 4), z)
        p2 = V(cx + r * math.cos(a + math.pi / 2), cy + r * math.sin(a + math.pi / 2), z)
        if e:
            e.append(Part.LineSegment(e[-1].Vertexes[-1].Point, p1).toShape())
        e.append(Part.Arc(p1, pm, p2).toShape())
    e.append(Part.LineSegment(e[-1].Vertexes[-1].Point, e[0].Vertexes[0].Point).toShape())
    return Part.Wire(Part.__sortEdges__(e))


def rrect_prism(x0, x1, y0, y1, r, z0, z1):
    return Part.Face(rrect_wire(x0, x1, y0, y1, r, z0)).extrude(App.Vector(0, 0, z1 - z0))


def rect_wire(x0, x1, y0, y1, z):
    V = App.Vector
    return Part.makePolygon([V(x0, y0, z), V(x1, y0, z), V(x1, y1, z), V(x0, y1, z), V(x0, y0, z)])


def flare(bb, c, ztop, over=0.2):
    """45 deg chamfer tool for the face edge of a rectangular opening (bounding box bb)."""
    w1 = rect_wire(bb.XMin, bb.XMax, bb.YMin, bb.YMax, ztop - c)
    k = c + over
    w2 = rect_wire(bb.XMin - k, bb.XMax + k, bb.YMin - k, bb.YMax + k, ztop + over)
    return Part.makeLoft([w1, w2], True, True)


def apply_id(doc, parts, v):
    """v1.9 ID variants B/C/D as computed (non-parametric) shapes on top of the P40 skeleton.
    The skeleton objects stay in the document; the ID body/plate are Part::Feature copies."""
    k = int(round(v["id_variant"]))
    if k == 0:
        return {}
    if k >= 4:
        return idfx.apply_fx(doc, parts, v, globals())
    V = App.Vector
    h, d, wall = v["face"] / 2, v["depth"], v["body_wall"]
    hi = v["inner"] / 2
    g = lambda n: doc.getObject(n).Shape  # noqa: E731
    adds = [g(n) for n in ("Boss0", "Boss1", "Boss2", "Boss3", "Baffle", "ChamberWallL", "ChamberWallR",
                           "ChamberRear", "FrontPadCan", "RadomePad") if doc.getObject(n)]
    tool_names = ["TabSlot"] + [f"VentIn{i}" for i in range(6)] + \
                 [f"VentSide{s}{i}" for s in "LR" for i in range(4)] + [f"VentTop{i}" for i in range(10)] + \
                 ["RecoveryPinHole"]
    if k < 3:
        tool_names += [f"VentChin{i}" for i in range(6)] + ["ALSWindow"]
    tools = [g(n) for n in tool_names if doc.getObject(n)]
    extra = {}

    # outer
    if k == 1:
        outer = Part.makeBox(2 * h, 2 * h, d, V(-h, -h, 0))
        cavity = Part.makeBox(2 * hi, 2 * hi, v["z_pan1"] + 1, V(-hi, -hi, -1))
    else:
        R = v["id_corner_r"]
        c, cb = (v["id_front_c"], v["id_front_cb"]) if k == 2 else (0.4, 0.4)
        base = rrect_prism(-h, h, -h, h, R, 0, d - c)
        top = Part.makeLoft([rrect_wire(-h, h, -h, h, R, d - c),
                             rrect_wire(-h + c, h - c, -h + cb, h - c, R - c, d)], True, True)
        outer = base.fuse(top).removeSplitter()
        rv = v["id_reveal"]
        ring = Part.makeBox(2 * h + 10, 2 * h + 10, v["id_reveal_h"] + 1, V(-h - 5, -h - 5, -1)).cut(
            rrect_prism(-h + rv, h - rv, -h + rv, h - rv, R - rv, -2, v["id_reveal_h"] + 1))
        outer = outer.cut(ring)
        # inner corners tighter than outer - wall: the corner wall gets thicker (>= body_wall) and the
        # square main-board corners (contract outline, no radius) clear the cavity
        Ri = min(v["id_inner_r"], R - wall)
        cavity = rrect_prism(-hi, hi, -hi, hi, Ri, -1, v["z_pan1"])
    wcy = v["panel_cy"] + v["aa_dy"]
    ww, wh = v["window"] / 2, v["window_h"] / 2
    window = Part.makeBox(2 * ww, 2 * wh, v["front_t"] + 2, V(-ww, wcy - wh, v["z_pan1"] - 1))
    shell = outer.cut(cavity).cut(window)
    if k == 2:
        shell = shell.cut(flare(window.BoundBox, v["id_win_c"], d))
    body = shell.fuse(adds).removeSplitter()
    for t in tools:
        body = body.cut(t)
    if k < 3:
        # B/C: 0.3 x 45 deg on the chin slot and ALS edges at the face
        sc = v["id_slot_c"]
        for i in range(6):
            body = body.cut(flare(g(f"VentChin{i}").BoundBox, sc, d))
        ar = v["als_d"] / 2
        body = body.cut(Part.makeCone(ar, ar + sc + 0.2, sc + 0.2, V(v["als_x"], v["als_y"], d - sc)))
        # flush dark light pipe in the ALS window (render part; maker part is electronics')
        extra["ALSPipe"] = Part.makeCylinder(ar - 0.05, 6.0, V(v["als_x"], v["als_y"], d - 6.0))
    else:
        # D: cover-lens pocket (render only). v2.0: the radar stays behind the chin; a glass cover over
        # the radar would itself need a half-wave thickness and no ink (not modelled; D is not produced)
        gl = v["id_glass"] / 2
        body = body.cut(rrect_prism(-gl - 0.1, gl + 0.1, -gl - 0.1, gl + 0.1, 3.0, d - v["id_glass_t"], d + 1))
        extra["IDGlass"] = rrect_prism(-gl, gl, -gl, gl, 3.0, d - v["id_glass_t"], d)
    body = body.removeSplitter()
    fb = doc.addObject("Part::Feature", "BodyID")
    fb.Shape = body
    parts["Body"] = fb
    plate = parts["WallPlate"].Shape
    if k >= 2:
        ps = v["plate_s"] / 2
        plate = plate.common(rrect_prism(-ps, ps, -ps, ps, 1.5, -1, v["plate_t"] + 1)).removeSplitter()
        fp = doc.addObject("Part::Feature", "WallPlateID")
        fp.Shape = plate
        parts["WallPlate"] = fp
    for n, s in extra.items():
        o = doc.addObject("Part::Feature", n)
        o.Shape = s
        parts[n] = o
    return extra


# ------------------------------------------------------------------- checks

REAL = ["WallPlate", "ScrewHeads", "TerminalBoard", "Terminals", "MainBoard", "Cell15F",
        "SensorSHT4x", "Panel", "Body"]
# Intended contact pairs (touching faces or mating zones): common volume ignored.
ALLOWED = {
    frozenset(("ContactZone", "TerminalBoard")), frozenset(("ContactZone", "MainBoard")),
    frozenset(("SensorSHT4x", "MainBoard")),
    frozenset(("Zone_BackTallR", "Cell15F")), frozenset(("Zone_BackTallR", "MainBoard")),
    frozenset(("Zone_BackTallL", "MainBoard")),
    frozenset(("Zone_FrontUnderPanel", "MainBoard")),
    frozenset(("ScrewHeads", "WallPlate")),
    frozenset(("Radar", "MainBoard")), frozenset(("Zone_RadarBeam", "Radar")),
    frozenset(("Absorber", "WallPlate")),
    frozenset(("RS_Can", "MainBoard")),  # can fence is soldered to the board back face
    # antenna keepout is a volume that may contain the board and plastic, not metal
    frozenset(("Zone_Antenna", "MainBoard")), frozenset(("Zone_Antenna", "Body")),
    frozenset(("Zone_Antenna", "WallPlate")), frozenset(("Zone_Antenna", "TerminalBoard")),
}


def checks(parts, v):
    res = {"interference": [], "rules": []}
    names = sorted(parts)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if frozenset((a, b)) in ALLOWED:
                continue
            sa, sb = parts[a].Shape, parts[b].Shape
            if not sa.BoundBox.intersect(sb.BoundBox):
                continue
            vol = sa.common(sb).Volume
            if vol > EPS_VOL:
                res["interference"].append({"a": a, "b": b, "volume_mm3": round(vol, 3)})

    def rule(name, value, limit, ok, kind="calculated", nd=3):
        # nd=None keeps the value unrounded (strict-limit rules, e.g. the F10 d1 band)
        res["rules"].append({"rule": name, "value": value if nd is None else round(value, nd), "limit": limit,
                             "pass": bool(ok), "evidence": kind})

    # Negative control: the detector must flag a known overlap (main board pushed
    # back onto the terminals by term_clr + 0.5 mm).
    probe = parts["MainBoard"].Shape.copy()
    probe.translate(App.Vector(0, 0, -(v["term_clr"] + 0.5)))
    ctrl = probe.common(parts["Terminals"].Shape).Volume
    res["detector_control"] = {"overlap_mm3": round(ctrl, 3), "pass": ctrl > EPS_VOL}

    # Antenna keepout distance to metal (panel frame, 15 F cell can, screw heads): info for hw-electronics
    za = parts["Zone_Antenna"].Shape
    res["antenna_metal_distance_mm"] = {n: round(za.distToShape(parts[n].Shape)[0], 2)
                                        for n in ("Panel", "Cell15F", "ScrewHeads")}

    half = v["face"] / 2
    rule("plate covers box holes with edge margin (mm)",
         v["plate_s"] / 2 - (v["box_pitch"] / 2 + v["box_hole_d"] / 2), f">= {v['hole_edge_min']}",
         v["plate_s"] / 2 - (v["box_pitch"] / 2 + v["box_hole_d"] / 2) >= v["hole_edge_min"] - 1e-6)
    wcy = v["panel_cy"] + v["aa_dy"]
    lips = [(v["panel_ctp_w"] - v["window"]) / 2,
            (v["panel_cy"] + v["panel_ctp_h"] / 2) - (wcy + v["window_h"] / 2),
            (wcy - v["window_h"] / 2) - (v["panel_cy"] - v["panel_ctp_h"] / 2)]
    rule("bezel lip over cover-glass border, min of sides/top/bottom (mm)", min(lips), ">= 1.0", min(lips) >= 1.0)
    rule("sensor chamber inner height (mm)", v["chin_h"], f">= {v['chin_min']}", v["chin_h"] >= v["chin_min"] - 1e-6)
    rule("boss fits in side band: inner/2 - (boss_x + boss_d/2) (mm)",
         v["inner"] / 2 - (v["boss_x"] + v["boss_d"] / 2), ">= 0.5",
         v["inner"] / 2 - (v["boss_x"] + v["boss_d"] / 2) >= 0.5)
    rule("FDM wall >= min (mm)", min(v["body_wall"], v["ch_wall_t"], v["front_t"]),
         f">= {v['fdm_min_wall']}", min(v["body_wall"], v["ch_wall_t"], v["front_t"]) >= v["fdm_min_wall"])
    rule("FDM vent slot >= min (mm)", v["vent_w"], f">= {v['fdm_min_slot']}", v["vent_w"] >= v["fdm_min_slot"])
    rule("main-board bottom edge above hot_y_min? (mm, board edge - hot_y_min; heat sources must stay above hot_y_min)",
         v["mb_y0"] - v["hot_y_min"], "info", True, "requirement")
    rule("UX face target 85-100 mm (mm)", v["face"], "<= 100", v["face"] <= 100)

    # R_S group / option D can clearances (nominal CAD; tolerances in concept s14.11/s14.15)
    def dist(a, b):
        return parts[a].Shape.distToShape(parts[b].Shape)[0]
    if "RS_Can" in parts:
        for b, lim in (("Body", 2.0), ("WallPlate", 1.0), ("ScrewHeads", 1.0)):
            d_ = dist("RS_Can", b)
            rule(f"option D can to {b} nominal air (mm)", d_, f">= {lim}", d_ >= lim - 1e-6, "CAD-check")
        d_ = dist("RS_Group", "RS_Can")
        rule("R_S/TCO1 sleeved group to can inner face (mm)", d_, ">= 1.0", d_ >= 1.0 - 1e-6, "CAD-check")
        for b in ("TerminalBoard", "ContactZone"):
            d_ = dist("RS_Can", b)
            rule(f"option D can to {b} (mm, info)", d_, "info", True, "CAD-check")
        # O31 ruling: plastic walls within 15 mm of the can >= 2.0 mm, or as thick as geometry allows
        near = v["optd_near_mm"]
        walls = [("body top wall over the can", v["body_wall"], True),
                 ("plate pocket floor under the can", v["plate_t"] - v["optd_pocket_t"], True),
                 ("front wall above the panel (pad)", v["front_t"] + v["optd_front_pad_t"], True),
                 ("bezel strip on the cover glass (geometry-limited)", v["front_t"], False)]
        for n, t, enforced in walls:
            rule(f"wall within {near:.0f} mm of the can: {n} (mm)", t, ">= 2.0" if enforced else "info (O31 min)",
                 (t >= 2.0 - 1e-6) if enforced else True, "CAD-check")
        rule("body side wall: distance from can to the right inner face (mm, > near means out of scope)",
             v["inner"] / 2 - v["optd_can_x1"], f"info (> {near:.0f})", True, "calculated")
        pad = parts["Body"].Document.getObject("FrontPadCan").Shape
        d_ = pad.distToShape(parts["Panel"].Shape)[0]
        rule("front pad to panel (mm)", d_, ">= 0.2", d_ >= 0.2 - 1e-6, "CAD-check")
    else:
        for b in ("Body", "WallPlate", "ScrewHeads"):
            d_ = dist("RS_Group", b)
            rule(f"R_S/TCO1 sleeved group to {b} air (mm)", d_, f">= {v['rs_air']}",
                 d_ >= v["rs_air"] - 1e-6, "CAD-check")

    if "Radar" in parts:
        # v2.0 CR-3 W1F flush radome (contract v0.9 B17, F10)
        doc_ = parts["Body"].Document
        hn = v["rad_h_typ"]
        z0 = v["z_mb1"] + hn
        col = Part.makeBox(0.2, 0.2, v["depth"] + 2, App.Vector(v["rad_x"] - 0.1, v["rad_y"] - 0.1, -1))
        cb_ = parts["Body"].Shape.common(col).BoundBox
        # D: render-only glass pocket over the chin (0.38 wall); not a W1F window, so every W1F / d1 rule is info
        # (FX id_variant >= 4 keeps the real W1F window, so it is checked strictly)
        isD = 2.5 <= v["id_variant"] < 3.5
        tD = " [D: non-W1F render-only, info]" if isD else ""
        rule("W1F window thickness on the radar axis, CAD (mm)" + tD,
             cb_.ZMax - cb_.ZMin, f"= {v['rad_win_t']} +/- 0.02",
             isD or abs(cb_.ZMax - cb_.ZMin - v["rad_win_t"]) < 0.02, "CAD-check")
        rule("W1F outer face flush with the chin, z (mm)" + tD, cb_.ZMax,
             f"= depth {v['depth']:.2f}", isD or abs(cb_.ZMax - v["depth"]) < 0.02, "CAD-check")
        # F10 chain (v2.1): boss-tip seating plane (= board front face z_mb1) -> window inner face, minus the
        # A121 height above the board front face, minus local bow. No board-thickness term; the window
        # thickness and outer face are not in the chain.
        btip = min(doc_.getObject(f"Boss{i}").Shape.BoundBox.ZMin for i in range(4))
        m_b = cb_.ZMin - btip
        rule("F10 M_b: boss-tip plane to window inner face on the radar axis, CAD (mm)" + tD, m_b,
             f"nominal; process allocation +/- {v['rad_mech_tol']} [E]", True, "CAD-check", nd=None)
        rule("boss-tip plane = board front face z_mb1 (mm, |diff|)" , abs(btip - v["z_mb1"]), "<= 1e-6",
             abs(btip - v["z_mb1"]) <= 1e-6, "CAD-check", nd=None)
        d1 = m_b - hn
        d1_min = (m_b - v["rad_mech_tol"]) - (v["rad_h_max"] + v["rad_bow"])
        d1_max = (m_b + v["rad_mech_tol"]) - (v["rad_h_min"] - v["rad_bow"])
        rule("d1 A121 top to window inner face, nominal at typ 0.821 (mm; contract 7.90)" + tD, d1,
             f"{v['rad_d1_lo']} .. {v['rad_d1_hi']}", isD or v["rad_d1_lo"] <= d1 <= v["rad_d1_hi"], "CAD-check", nd=None)
        rule("d1 worst-case min = (M_b - mech) - (h_max + bow) (mm, unrounded, strict)" + tD, d1_min,
             f">= {v['rad_d1_lo']}", isD or d1_min >= v["rad_d1_lo"], "calculated", nd=None)
        rule("d1 worst-case max = (M_b + mech) - (h_min - bow) (mm, unrounded, strict)" + tD, d1_max,
             f"<= {v['rad_d1_hi']}", isD or d1_max <= v["rad_d1_hi"], "calculated", nd=None)
        u = v["rad_gauge_u"]
        rule(f"F10 measured-d1 acceptance band (guard band U = {u} [E]) (mm, info)",
             v["rad_d1_hi"] - v["rad_d1_lo"] - 2 * u,
             f"accept {v['rad_d1_lo'] + u:.3f} .. {v['rad_d1_hi'] - u:.3f}; reject outside {v['rad_d1_lo']} .. {v['rad_d1_hi']}",
             True, "calculated", nd=None)
        tol = d1_max - d1  # upper excursion for the aperture growth checks below
        bb = parts["Zone_RadarBeam"].Shape.BoundBox
        rule("half-power aperture at the window inner face, x (H-plane) (mm)", bb.XLength,
             f">= {v['rad_ap_min_x']}", bb.XLength >= v["rad_ap_min_x"] - 1e-3, "CAD-check")
        rule("half-power aperture at the window inner face, y (E-plane) (mm)", bb.YLength,
             f">= {v['rad_ap_min_y']}", bb.YLength >= v["rad_ap_min_y"] - 1e-3, "CAD-check")
        for b in ("Body", "Panel", "MainBoard"):
            d_ = parts["Zone_RadarBeam"].Shape.distToShape(parts[b].Shape)[0]
            if b == "MainBoard":
                rule("beam zone to main board (mm, info: starts on the A121)", d_, "info", True, "CAD-check")
            else:
                rule(f"beam zone to {b}, nominal (mm)", d_, "> 0", d_ > 1e-4, "CAD-check")
        rule("aperture (nominal) to the chin floor inner face (mm)", bb.YMin + v["inner"] / 2, ">= 0.3",
             bb.YMin + v["inner"] / 2 >= 0.3, "CAD-check")
        pk = v["panel_cy"] - v["panel_ctp_h"] / 2 - v["pocket_clr"]
        rule("aperture (nominal) to the panel pocket edge (mm)", pk - bb.YMax, ">= 0.3", pk - bb.YMax >= 0.3, "CAD-check")
        rule("radome pad edges outside the aperture: x0, x1, y1 margins (mm, min)",
             min(bb.XMin - v["rad_pad_x0"], v["rad_pad_x1"] - bb.XMax, v["rad_pad_y1"] - bb.YMax), ">= 0.1",
             min(bb.XMin - v["rad_pad_x0"], v["rad_pad_x1"] - bb.XMax, v["rad_pad_y1"] - bb.YMax) >= 0.1, "CAD-check")
        hx_hi = v["rad_ap_half"] + (d1 + tol) * math.tan(math.radians(v["rad_hpbw_x"] / 2))
        hy_hi = v["rad_ap_half"] + (d1 + tol) * math.tan(math.radians(v["rad_hpbw_y"] / 2))
        rule(f"aperture x at worst-case d1 max (mm, info; y is {2 * hy_hi:.2f})", 2 * hx_hi, "info", True, "calculated")
        # keep-out: no face opening (vents, ALS) within the rad_keep_d circle
        kr = v["rad_keep_d"] / 2
        dm = 1e9
        for n in [f"VentChin{i}" for i in range(6)] + ["ALSWindow"]:
            o = doc_.getObject(n)
            if o is None:
                continue
            ob = o.Shape.BoundBox
            dx = max(ob.XMin - v["rad_x"], 0, v["rad_x"] - ob.XMax)
            dy = max(ob.YMin - v["rad_y"], 0, v["rad_y"] - ob.YMax)
            dm = min(dm, math.hypot(dx, dy))
        rule(f"nearest face opening to the radar axis (mm; keep-out radius {kr})", dm, f">= {kr}", dm >= kr, "CAD-check")
        # display window bottom edge (incl. the C 45 deg window chamfer at the face) vs the keep-out circle top
        wb = v["panel_cy"] + v["aa_dy"] - v["window_h"] / 2 - (v["id_win_c"] if 1.5 <= v["id_variant"] < 2.5 else
                                                               v["fx_win_c"] if idfx.is_fx(v) else 0)
        rule("display window edge at the face to the keep-out circle (mm)", wb - (v["rad_y"] + kr), ">= 0.3",
             wb - (v["rad_y"] + kr) >= 0.3, "calculated")
        if v["id_variant"] >= 1.5:
            hy_o = v["rad_ap_half"] + (v["depth"] - z0) * math.tan(math.radians(v["rad_hpbw_y"] / 2))
            m = (v["rad_y"] - hy_o) - (-v["face"] / 2 + v["id_front_cb"])
            rule("C: beam edge at the outer face above the bottom bevel line (mm)", m, ">= 0.5", m >= 0.5, "calculated")
            hy_w = v["rad_ap_half"] + (v["depth"] - z0 + tol) * math.tan(math.radians(v["rad_hpbw_y"] / 2))
            m2 = (v["rad_y"] - hy_w) - (-v["face"] / 2 + v["id_front_cb"])
            rule("C: same at worst-case d1 max (mm)", m2, ">= 0.3", m2 >= 0.3, "calculated")
        # ABS-P plate pocket (v2.1: depth 1.9 +/- 0.1 [E]; stack max 1.76)
        pk_min = v["abs_pocket_t"] - v["abs_pocket_tol"]
        pk_max = v["abs_pocket_t"] + v["abs_pocket_tol"]
        fl = v["plate_t"] - pk_max
        rule("ABS-P plate pocket floor at the deepest pocket (mm)", fl, ">= 1.0", fl >= 1.0 - 1e-9, "calculated", nd=None)
        rule("ABS-P pocket depth max vs contract (mm)", pk_max, "<= 2.0", pk_max <= 2.0 + 1e-9, "calculated", nd=None)
        rule("ABS-P stack max 1.76 vs shallowest pocket: height proud of the plate face (mm, <= 0)",
             v["abs_stack_max"] - pk_min, "<= 0", v["abs_stack_max"] <= pk_min + 1e-9, "calculated", nd=None)
        rule("ABS-P nominal stack (t + PSA) recess below the plate face (mm, info)",
             v["abs_pocket_t"] - v["abs_t"] - v["abs_psa"], "info", True, "calculated")
        zt = parts["Absorber"].Shape.BoundBox.ZMax
        rule("ABS-P modelled absorber top (stack max, nominal floor) below the plate face, CAD (mm)",
             v["plate_t"] - zt, ">= 0", zt <= v["plate_t"] + 1e-9, "CAD-check")
        rule("ABS-P air from the absorber top (worst) to the tab back z_mb0 (mm)",
             v["z_mb0"] - (v["plate_t"] - pk_min + v["abs_stack_max"]), ">= 11.6",
             v["z_mb0"] - (v["plate_t"] - pk_min + v["abs_stack_max"]) >= 11.6, "calculated")
        rule("ABS-P pocket to the plate bottom edge (mm)", v["abs_y0"] + v["plate_s"] / 2, ">= 1.0",
             v["abs_y0"] + v["plate_s"] / 2 >= 1.0, "calculated")
        for b, lim in (("ScrewHeads", 0.5), ("TerminalBoard", 0.5), ("MainBoard", 1.0)):
            d_ = parts["Absorber"].Shape.distToShape(parts[b].Shape)[0]
            rule(f"ABS-P absorber to {b} (mm)", d_, f">= {lim}", d_ >= lim - 1e-6, "CAD-check")
        # v2.1 coverage by real solid intersection: the A121 package projected along -z onto the absorber,
        # grown by the +/-0.1 placement tolerance (and then by a uniform margin e), must lie wholly inside it
        abs_s = parts["Absorber"].Shape
        zb = abs_s.BoundBox
        rs_ = parts["Radar"].Shape.BoundBox  # the modelled package (5.2 x 5.5)

        def covered(e):
            g = v["rad_body_tol"] + v["rad_place_tol"] + v["abs_pos_tol"] + e
            pr = Part.makeBox(rs_.XLength + 2 * g, rs_.YLength + 2 * g, zb.ZLength - 0.02,
                              App.Vector(rs_.XMin - g, rs_.YMin - g, zb.ZMin + 0.01))
            return abs_s.common(pr).Volume / pr.Volume

        # electronics' requirement (#8 7679169822): projection x 28.25..33.75, y -42.20..-48.00 grown by 2.5 on
        # every side, checked against the absorber shrunk by the +/-0.2 die-cut/placement tolerance
        c0 = covered(0.0)
        rule("ABS-P covers the A121 projection (body +/-0.05, place +/-0.1, absorber +/-0.2) (intersection / projection)",
             c0, ">= 0.99999", c0 >= 0.99999, "CAD-check", nd=6)
        cr = covered(v["abs_cov_e"])
        rule(f"ABS-P covers the required rectangle = toleranced projection + {v['abs_cov_e']} every side (intersection / required)",
             cr, ">= 0.99999", cr >= 0.99999, "CAD-check", nd=6)
        e_ok = 0.0
        for k in range(1, 81):
            if covered(k * 0.05) < 0.99999:
                break
            e_ok = k * 0.05
        rule("ABS-P largest uniform growth fully covered (mm; info)", e_ok, f">= {v['abs_cov_e']}",
             e_ok >= v["abs_cov_e"] - 1e-9, "CAD-check")
        rule("ABS-P absorber plan area (mm2, info; back-lobe adequacy is P-RAD2: 36.9 dB no-wall / 27.1 dB with-wall two-way)",
             abs_s.Volume / zb.ZLength, "info", True, "CAD-check")
    if idfx.is_fx(v):
        idfx.fx_checks(parts, v, res)
    if 1.5 <= v["id_variant"] < 3.5:
        # F3: variant C edge treatment vs the O31 walls near the can and the plate corners
        rule("C: top-front corner wall normal to the 45 deg chamfer, inner corner to chamfer (mm)",
             (v["body_wall"] + v["front_t"] + v["optd_front_pad_t"] - v["id_front_c"]) / math.sqrt(2),
             ">= 2.0", (v["body_wall"] + v["front_t"] + v["optd_front_pad_t"] - v["id_front_c"]) / math.sqrt(2) >= 2.0,
             "calculated")
        rule("C: wall at the rear reveal (mm)", v["body_wall"] - v["id_reveal"], ">= 2.0 (O31)",
             v["body_wall"] - v["id_reveal"] >= 2.0 - 1e-6, "calculated")
        ri = min(v["id_inner_r"], v["id_corner_r"] - v["body_wall"])
        rule("C: inner corner radius <= outer - wall, so the corner wall >= body_wall (mm)", ri,
             f"<= {v['id_corner_r'] - v['body_wall']:.1f}", ri <= v["id_corner_r"] - v["body_wall"] + 1e-6, "calculated")
        cc = (v["inner"] / 2 - ri) - (v["mb_w"] / 2)
        rule("C: square main-board corner inside the cavity corner radius, (inner/2 - ri) - mb_w/2 (mm)", cc,
             ">= 0", cc >= -1e-6, "calculated")
        d_ = parts["WallPlate"].Shape.distToShape(parts["Body"].Shape)[0]
        rule("C: wall plate (R1.5 corners) to body, nominal (mm)", d_, ">= 0.2", d_ >= 0.2 - 1e-6, "CAD-check")

    # Nest coverage: body footprint (square, side = face) vs Nest outlines
    nest = []
    rounds = [("Nest Learning 3rd gen assembled dia", 84.0), ("Nest Learning 3rd gen base dia (as listed: 7.6 cm)", 76.0),
              ("Nest Learning 2nd gen assembled dia", 83.0), ("Nest Learning 2nd gen base dia", 76.5),
              ("Nest Thermostat E assembled dia", 81.0), ("Nest Thermostat E base dia", 72.0),
              ("Nest Thermostat (2020) assembled dia", 84.0), ("Nest Learning 4th gen display dia", 98.0)]
    for n, d in rounds:
        m = half - d / 2
        nest.append({"item": n, "size_mm": d, "margin_mm": round(m, 2), "covered": m >= v["nest_margin"] - 1e-6})
    for n, w, h in [("Nest 3rd gen / E trim plate", 150.4, 110.4), ("Nest 2nd gen trim plate", 150.0, 112.0),
                    ("Nest Thermostat (2020) trim plate", 180.0, 112.0),
                    ("Nest Thermostat E steel plate (square, if fitted)", 100.0, 100.0)]:
        m = min(half - w / 2, half - h / 2)
        nest.append({"item": n, "size_mm": f"{w} x {h}", "margin_mm": round(m, 2),
                     "covered": m >= v["nest_margin"] - 1e-6})
    res["nest"] = nest
    return res


# ------------------------------------------------------------------ drawings

def project_edges(shape, view):
    """Return (visible, hidden) lists of 2D polylines for a view direction."""
    import TechDraw
    r = App.Rotation()
    if view == "front":
        r = App.Rotation()
    elif view == "right":
        r = App.Rotation(App.Vector(0, 1, 0), -90)
    elif view == "top":
        r = App.Rotation(App.Vector(1, 0, 0), 90)
    elif view == "iso":
        r = App.Rotation(App.Vector(1, 0, 0), 25).multiply(App.Rotation(App.Vector(0, 1, 0), -35))
    s = shape.copy()
    s.Placement = App.Placement(App.Vector(), r).multiply(s.Placement)
    out = TechDraw.projectEx(s, App.Vector(0, 0, 1))
    vis, hid = [], []
    for idx, comp in enumerate(out):
        if comp is None or comp.isNull():
            continue
        tgt = vis if idx in (0, 1, 3) else hid if idx in (5, 6, 8) else None
        if tgt is None:
            continue
        for e in comp.Edges:
            pts = e.discretize(Deflection=0.05)
            tgt.append([(p.x, p.y) for p in pts])
    return vis, hid


def section_polys(shape, axis="x", at=0.0):
    n = App.Vector(1, 0, 0) if axis == "x" else App.Vector(0, 1, 0)
    polys = []
    try:
        wires = shape.slice(n, at)
    except Exception:
        return polys
    for w in wires:
        pts = w.discretize(Deflection=0.05)
        # section on x=at: draw (z, y) with wall at left
        polys.append([(p.z, p.y) for p in pts] if axis == "x" else [(p.x, p.z) for p in pts])
    return polys


class Svg:
    def __init__(self, title, scale=4.0):
        self.s = scale
        self.items = []
        self.title = title
        self.minx = self.miny = 1e9
        self.maxx = self.maxy = -1e9

    def _pt(self, x, y):
        X, Y = x * self.s, -y * self.s
        self.minx, self.maxx = min(self.minx, X), max(self.maxx, X)
        self.miny, self.maxy = min(self.miny, Y), max(self.maxy, Y)
        return X, Y

    def poly(self, pts, cls="v", close=False):
        if len(pts) < 2:
            return
        d = " ".join(f"{x:.2f},{y:.2f}" for x, y in (self._pt(*p) for p in pts))
        tag = "polygon" if close else "polyline"
        self.items.append(f'<{tag} class="{cls}" points="{d}"/>')

    def rect(self, x0, y0, x1, y1, cls):
        self.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], cls, close=True)

    def circle(self, cx, cy, r, cls):
        X, Y = self._pt(cx, cy)
        self._pt(cx - r, cy - r); self._pt(cx + r, cy + r)
        self.items.append(f'<circle class="{cls}" cx="{X:.2f}" cy="{Y:.2f}" r="{r * self.s:.2f}"/>')

    def text(self, x, y, t, cls="t", anchor="middle"):
        X, Y = self._pt(x, y)
        tw = len(t) * 6.3  # approx DejaVu Sans 11 px advance; keeps labels inside the viewBox
        lo = {"start": 0, "middle": -tw / 2, "end": -tw}[anchor]
        self.minx, self.maxx = min(self.minx, X + lo), max(self.maxx, X + lo + tw)
        self.miny = min(self.miny, Y - 12)
        t = t.replace("&", "&amp;").replace("<", "&lt;")
        self.items.append(f'<text class="{cls}" x="{X:.2f}" y="{Y:.2f}" text-anchor="{anchor}">{t}</text>')

    def dim_h(self, x0, x1, y, label, ext_from=None):
        self.poly([(x0, y), (x1, y)], "d")
        for x in (x0, x1):
            self.poly([(x, y - 1.5), (x, y + 1.5)], "d")
            if ext_from is not None:
                self.poly([(x, ext_from), (x, y)], "e")
        self.text((x0 + x1) / 2, y + 1.2, label)

    def dim_v(self, y0, y1, x, label, ext_from=None):
        self.poly([(x, y0), (x, y1)], "d")
        for y in (y0, y1):
            self.poly([(x - 1.5, y), (x + 1.5, y)], "d")
            if ext_from is not None:
                self.poly([(ext_from, y), (x, y)], "e")
        X, Y = self._pt(x - 1.2, (y0 + y1) / 2)
        t = label.replace("&", "&amp;")
        self.items.append(f'<text class="t" x="{X:.2f}" y="{Y:.2f}" text-anchor="middle" '
                          f'transform="rotate(-90 {X:.2f} {Y:.2f})">{t}</text>')

    def write(self, path, note):
        pad = 40
        x0, y0 = self.minx - pad, self.miny - pad - 30
        w, h = self.maxx - self.minx + 2 * pad, self.maxy - self.miny + 2 * pad + 50
        w = max(w, len(self.title) * 9.5 + 20, len(note) * 5.8 + 20)
        css = ("polyline,polygon,circle{fill:none;stroke-linejoin:round}"
               ".v{stroke:#111;stroke-width:1.1}.h{stroke:#888;stroke-width:0.6;stroke-dasharray:3 2}"
               ".d{stroke:#0055aa;stroke-width:0.8}.e{stroke:#0055aa;stroke-width:0.4;stroke-dasharray:2 2}"
               ".z{stroke:#c06000;stroke-width:0.8;stroke-dasharray:4 2;fill:#c0600014}"
               ".a{stroke:#9b009b;stroke-width:0.8;stroke-dasharray:4 2;fill:#9b009b14}"
               ".n{stroke:#c00;stroke-width:0.8;stroke-dasharray:6 3}"
               ".s{stroke:#111;stroke-width:1.2;fill:#00000010}"
               "text{font-family:DejaVu Sans,Arial,sans-serif;font-size:11px;fill:#0055aa}"
               ".t{fill:#0055aa}.tt{font-size:15px;fill:#111;font-weight:bold}.tn{font-size:10px;fill:#444}")
        body = "\n".join(self.items)
        with open(path, "w") as f:
            f.write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{x0:.1f} {y0:.1f} {w:.1f} {h:.1f}" '
                    f'width="{w:.0f}" height="{h:.0f}"><style>{css}</style>'
                    f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{w:.1f}" height="{h:.1f}" fill="#fff"/>'
                    f'<text class="tt" x="{x0 + 10:.1f}" y="{y0 + 22:.1f}">{self.title}</text>'
                    f'<text class="tn" x="{x0 + 10:.1f}" y="{y0 + h - 10:.1f}">{note}</text>\n{body}</svg>\n')


def drawings(cand, parts, v, outdir, rev):
    note = (f"thermostat enclosure skeleton {cand} | units mm | source {rev} | FreeCAD 1.0.2 headless | "
            "nominal CAD only: not a tolerance analysis or measured fit")
    asm = Part.makeCompound([parts[n].Shape for n in ("WallPlate", "TerminalBoard", "Terminals",
                                                       "MainBoard", "Panel", "Body")])
    files = []
    h, d, f_ = v["face"] / 2, v["depth"], v["face"]

    # 1. front view with dimensions
    s = Svg(f"{cand}: front view (body on wall)")
    vis, hid = project_edges(parts["Body"].Shape, "front")
    for p in vis: s.poly(p, "v")
    s.dim_h(-h, h, -h - 10, f"{f_:.1f} face", ext_from=-h)
    s.dim_v(-h, h, -h - 10, f"{f_:.1f}", ext_from=-h)
    w2 = v["window"] / 2
    s.dim_h(-w2, w2, h + 8, f"window {v['window']:.1f} (active area {v['panel_aa']:.0f})", ext_from=v["panel_cy"] + w2)
    s.dim_v(-h, v["baffle_y1"], h + 10, f"chin {v['baffle_y1'] + h:.1f}", ext_from=h)
    s.text(0, -h - 4, "chin: sensor-chamber outlet slots; W1F radar window (+31, unmarked, flush) and ALS window (-31) when modelled", "tn")
    files.append(("front", s)); 

    # 2. side section A-A at x = 0
    s = Svg(f"{cand}: section A-A at x = 0 (wall at left, room at right)")
    colours = {"Body": "s", "WallPlate": "s", "MainBoard": "s", "Panel": "s", "TerminalBoard": "s",
               "Terminals": "s"}
    for n, c in colours.items():
        for p in section_polys(parts[n].Shape, "x", 0.0):
            s.poly(p, c)
    for n in ("ContactZone",):
        for p in section_polys(parts[n].Shape, "x", 0.0):
            s.poly(p, "z")
    s.poly([(0, -h - 6), (0, h + 6)], "e")
    s.text(-2, h + 8, "wall", "tn")
    s.dim_h(0, d, -h - 8, f"depth {d:.1f}", ext_from=-h)
    zs = [("plate", v["plate_t"]), ("MB back", v["z_mb0"]), ("MB front", v["z_mb1"]),
          ("panel back", v["z_pan0"]), ("glass front", v["z_pan1"])]
    for i, (n, z) in enumerate(zs):
        yy = h + 6 + 7 * (i + 1)
        s.poly([(z, h), (z, yy)], "e")
        s.text(z + 0.5, yy + 1, f"{n} z={z:.1f}", "t", anchor="start")
    s.text(v["z_mb1"] + 3, v["sht_y"], "sensor tab in chamber", "tn", anchor="start")
    s.text(v["plate_t"] + 1, v["tb_y0"] - 3, "terminal board + push-in terminals", "tn", anchor="start")
    s.text(v["z_pan0"] - 0.5, -20, "panel", "tn", anchor="end")
    s.text(v["z_mb1"] + 0.5, h - 4, "main board", "tn", anchor="start")
    files.append(("section_AA", s))

    # 2b. section B-B through the R_S / TCO1 group (x at the group centre)
    xb = v["rs_x0"] + v["rs_l"] / 2
    s = Svg(f"{cand}: section B-B at x = {xb:.1f} through R_S/TCO1" + (" and the option D can" if "RS_Can" in parts else ""))
    for n in ("Body", "WallPlate", "MainBoard", "Panel", "TerminalBoard", "ScrewHeads", "RS_Can"):
        if n in parts:
            for p in section_polys(parts[n].Shape, "x", xb):
                s.poly(p, "s")
    for p in section_polys(parts["RS_Group"].Shape, "x", xb):
        s.poly(p, "z")
    s.poly([(0, -h - 6), (0, h + 6)], "e")
    s.text(-2, h + 8, "wall", "tn")
    s.dim_h(0, d, -h - 8, f"depth {d:.1f}", ext_from=-h)
    s.text(v["z_mb0"] - 6, v["rs_y0"] - 8, "R_S + TCO1 (orange)", "tn", anchor="end")
    if "RS_Can" in parts:
        s.dim_v(v["optd_can_y1"], v["inner"] / 2, v["z_mb0"] + 4, f"{v['inner'] / 2 - v['optd_can_y1']:.1f} air")
        s.text(v["optd_can_z0"], v["optd_can_y0"] - 4, f"can {v['optd_can_t']} steel, pocket y {v['optd_pocket_y0']}..{v['optd_pocket_y1']}", "tn", anchor="start")
    files.append(("section_BB", s))

    # 2c. v2.0 section C-C through the radar axis (W1F flush window, A121, beam, ABS-P)
    if "Radar" in parts:
        xp = v["rad_x"]
        isD = v["id_variant"] >= 2.5
        col = Part.makeBox(0.2, 0.2, v["depth"] + 2, App.Vector(v["rad_x"] - 0.1, v["rad_y"] - 0.1, -1))
        cbs = parts["Body"].Shape.common(col).BoundBox
        if isD:
            s = Svg(f"{cand}: section C-C at x = {xp:.1f} through the A121 - RENDER-ONLY, NON-W1F "
                    f"({cbs.ZLength:.2f} wall, z {cbs.ZMin:.2f}..{cbs.ZMax:.2f}); no radome dims", scale=6.0)
        else:
            s = Svg(f"{cand}: section C-C at x = {xp:.1f} through the A121 radar (W1F flush window, ABS-P)", scale=6.0)
        for n in ("Body", "WallPlate", "MainBoard", "Radar"):
            for p in section_polys(parts[n].Shape, "x", xp):
                s.poly(p, "s")
        for n in ("Zone_RadarBeam", "Absorber"):
            for p in section_polys(parts[n].Shape, "x", xp):
                s.poly(p, "z")
        z0 = v["z_mb1"] + v["rad_h_typ"]
        zw = cbs.ZMin
        y0 = -h - 3
        s.poly([(d, y0 - 2), (d, v["rad_y"] + 12)], "e")
        s.text(d + 0.3, v["rad_y"] + 13, f"face z={d:.1f}", "t", anchor="start")
        if not isD:
            m_b = zw - v["z_mb1"]
            dmin = m_b - v["rad_mech_tol"] - v["rad_h_max"] - v["rad_bow"]
            dmax = m_b + v["rad_mech_tol"] - v["rad_h_min"] + v["rad_bow"]
            s.dim_h(z0, zw, y0, f"d1 {zw - z0:.3f} (A121 0.821 typ)", ext_from=v["rad_y"])
            s.dim_h(v["z_mb1"], zw, y0 - 5, f"F10 M_b {m_b:.3f} boss-tip plane to inner face", ext_from=v["rad_y"])
            s.dim_h(zw, d, y0 - 10, f"t {cbs.ZLength:.2f}", ext_from=v["rad_y"])
            s.text(v["z_mb1"], y0 - 15, f"d1 worst case {dmin:.3f} .. {dmax:.3f} (contract {v['rad_d1_lo']} .. {v['rad_d1_hi']}, strict)", "tn", anchor="start")
            s.text(d + 0.3, v["rad_y"] - 2, "W1F: flush, no paint/labels within dia 18", "tn", anchor="start")
        else:
            s.text(v["z_mb1"], y0 - 5, "variant D: render-only glass pocket; not W1F; W1F pass applies to A/B/C only", "tn", anchor="start")
        s.text(0.5, v["abs_yn"] + 2, f"ABS-P in plate pocket {v['abs_pocket_t']} +/- {v['abs_pocket_tol']}", "tn", anchor="start")
        files.append(("section_CC_RAD", s))
    # 3. wall plate front view with holes, opening, terminal board and Nest overlays
    s = Svg(f"{cand}: wall plate, terminal board and Nest coverage (front)")
    vis, hid = project_edges(parts["WallPlate"].Shape, "front")
    for p in vis: s.poly(p, "v")
    for n in ("TerminalBoard", "Terminals"):
        vis, _ = project_edges(parts[n].Shape, "front")
        for p in vis: s.poly(p, "v")
    s.rect(-h, -h, h, h, "e")
    s.text(0, h + 2, f"body footprint {f_:.0f} x {f_:.0f}", "t")
    for dmm, lab in ((84, "Nest 3rd gen / 2020: dia 84"), (98, "Nest 4th gen: dia 98")):
        s.circle(0, 0, dmm / 2, "n")
    s.text(0, -42 - 3, "red dashed: Nest dia 84 and 98 (Google spec page)", "tn")
    s.rect(-75.2, -55.2, 75.2, 55.2, "n")
    s.text(-75, 57, "Nest 3rd gen / E trim plate 150.4 x 110.4", "tn", anchor="start")
    s.dim_v(-v["box_pitch"] / 2, v["box_pitch"] / 2, 8, f"{v['box_pitch']} box")
    s.dim_h(-v["anchor_x"], v["anchor_x"], v["anchor_y"] - 7, f"anchors {2 * v['anchor_x']:.0f}")
    ps = v["plate_s"] / 2
    s.dim_h(-ps, ps, -ps - 20, f"plate {v['plate_s']:.1f}", ext_from=-ps)
    s.text(0, v["tb_y0"] + v["term_d"] / 2, "R C W1 Y1 G S1 S2", "t")
    s.text(0, v["open_y"], "wire opening", "tn")
    files.append(("wallplate_nest", s))

    # 4. board interface drawing (front view of board-side zones)
    s = Svg(f"{cand}: board-side needs (view from room; origin = plate centre)")
    vis, _ = project_edges(parts["MainBoard"].Shape, "front")
    for p in vis: s.poly(p, "v")
    for n, cls in (("Zone_BackTallR", "z"), ("Zone_BackTallL", "z"), ("Zone_Antenna", "a")):
        if n in parts:
            bb = parts[n].Shape.BoundBox
            s.rect(bb.XMin, bb.YMin, bb.XMax, bb.YMax, cls)
    bb = parts["TerminalBoard"].Shape.BoundBox
    s.rect(bb.XMin, bb.YMin, bb.XMax, bb.YMax, "e")
    bb = parts["ContactZone"].Shape.BoundBox
    s.rect(bb.XMin, bb.YMin, bb.XMax, bb.YMax, "z")
    s.text(0, bb.YMin - 4, "contact zone (to terminal board)", "tn")
    pc = v["panel_cy"]; pw = v["panel_ctp_w"] / 2; ph = v["panel_ctp_h"] / 2
    s.rect(-pw, pc - ph, pw, pc + ph, "e")
    s.text(0, pc + ph - 4, f"panel outline (front side <= {v['front_comp_h']:.1f} mm)", "tn")
    s.poly([(-v["mb_w"] / 2, v["hot_y_min"]), (v["mb_w"] / 2, v["hot_y_min"])], "n")
    s.text(v["mb_w"] / 2 + 1, v["hot_y_min"], f"no heat source below y={v['hot_y_min']:.1f}", "tn", anchor="start")
    s.circle(0, v["sht_y"], 1.2, "n")
    bb = parts["RS_Group"].Shape.BoundBox
    s.rect(bb.XMin, bb.YMin, bb.XMax, bb.YMax, "z")
    if "RS_Can" in parts:
        bb = parts["RS_Can"].Shape.BoundBox
        s.rect(bb.XMin, bb.YMin, bb.XMax, bb.YMax, "e")
        s.text((bb.XMin + bb.XMax) / 2, bb.YMin - 2, "option D can (solder ring to ground pour)", "tn")
    s.dim_h(-v["mb_w"] / 2, v["mb_w"] / 2, v["mb_y1"] + 8, f"board {v['mb_w']:.1f}", ext_from=v["mb_y1"])
    s.dim_v(v["mb_y0"], v["mb_y1"], -v["mb_w"] / 2 - 10, f"{v['mb_h']:.1f}", ext_from=-v["mb_w"] / 2)
    s.dim_h(-v["boss_x"], v["boss_x"], v["boss_yb"] - 4, f"holes {2 * v['boss_x']:.1f}")
    s.dim_v(v["boss_yb"], v["boss_yt"], v["boss_x"] + 6, f"{v['boss_yt'] - v['boss_yb']:.1f}")
    s.text(v["btn_x"], v["mb_y0"] - 3, "button", "tn")
    s.text(0, v["tab_y0"] - 3, f"sensor tab {v['tab_w']:.0f} wide", "tn")
    s.text(-v["mb_w"] / 2, v["tab_y0"] - 12, "orange: back-side tall zones (<= back_tall_h); purple: antenna keepout; red dot: sensor", "tn", anchor="start")
    files.append(("board_interface", s))

    # 5. exploded isometric
    s = Svg(f"{cand}: exploded view (wireframe hidden-line, iso)")
    offs = {"WallPlate": 0, "TerminalBoard": 12, "Terminals": 12, "Cell15F": 45, "MainBoard": 45,
            "Panel": 70, "Body": 105}
    comp = []
    for n, dz in offs.items():
        sh = parts[n].Shape.copy()
        sh.translate(App.Vector(0, 0, dz))
        comp.append(sh)
    vis, hid = project_edges(Part.makeCompound(comp), "iso")
    for p in vis: s.poly(p, "v")
    files.append(("exploded_iso", s))

    # 6. assembled iso
    s = Svg(f"{cand}: assembled (iso, hidden lines removed; body + panel)")
    vis, hid = project_edges(Part.makeCompound([parts["Body"].Shape, parts["Panel"].Shape]), "iso")
    for p in vis: s.poly(p, "v")
    files.append(("assembled_iso", s))
    if idfx.is_fx(v):
        files += idfx.fx_drawings(cand, parts, v, globals())

    out = []
    for name, svg in files:
        p = os.path.join(outdir, f"{cand}_{name}.svg")
        svg.write(p, note)
        out.append(os.path.basename(p))
    return out


# ------------------------------------------------------------------ exports

def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        h.update(f.read())
    return h.hexdigest()


def export(doc, cand, parts, outdir):
    files = {}
    asm_names = ["WallPlate", "TerminalBoard", "Terminals", "MainBoard", "Cell15F", "Panel", "Body", "RS_Group"]
    if "RS_Can" in parts:
        asm_names.append("RS_Can")
    for n in ("Radar", "Absorber", "ALSPipe", "IDGlass", "CoverSheet", "GlowGuide"):
        if n in parts:
            asm_names.append(n)
    # v1.9 render meshes (fine tessellation; consumed by renders/render.py; not committed)
    rdir = os.path.join(outdir, "render")
    os.makedirs(rdir, exist_ok=True)
    for n in ("Body", "WallPlate", "ALSPipe", "IDGlass", "CoverSheet", "GlowGuide"):
        if n in parts:
            m = MeshPart.meshFromShape(Shape=parts[n].Shape, LinearDeflection=0.01, AngularDeflection=0.05,
                                       Relative=False)
            m.write(os.path.join(rdir, f"{n}.stl"))
    step = os.path.join(outdir, f"{cand}_assembly.step")
    Import.export([parts[n] for n in asm_names], step)
    files["step_assembly"] = step
    for n in ("WallPlate", "Body"):
        p = os.path.join(outdir, f"{cand}_{n}.step")
        Import.export([parts[n]], p)
        files[f"step_{n}"] = p
        m = MeshPart.meshFromShape(Shape=parts[n].Shape, LinearDeflection=0.02, AngularDeflection=0.2,
                                   Relative=False)
        stl = os.path.join(outdir, f"{cand}_{n}.stl")
        m.write(stl)
        files[f"stl_{n}"] = stl
    # X1C-ready print meshes (v1.7): nominal size (set XY shrink in the slicer filament profile),
    # oriented for printing with z = 0 on the bed. Body face-down (bezel on the bed); wall plate
    # wall-side down (the R_S pocket opens upward, so its 2.0 mm floor needs no bridge).
    for n, label in (("Body", "face_body"), ("WallPlate", "back_plate")):
        sh = parts[n].Shape.copy()
        if n == "Body":
            sh.rotate(App.Vector(0, 0, 0), App.Vector(1, 0, 0), 180)
        sh.translate(App.Vector(0, 0, -sh.BoundBox.ZMin))
        m = MeshPart.meshFromShape(Shape=sh, LinearDeflection=0.02, AngularDeflection=0.2, Relative=False)
        mchk = files.setdefault("_mesh", {})
        mchk[label] = {"solid": bool(m.isSolid()), "non_manifolds": bool(m.hasNonManifolds()),
                       "self_intersections": bool(m.hasSelfIntersections()), "facets": m.CountFacets,
                       "bbox_xyz": [round(sh.BoundBox.XLength, 3), round(sh.BoundBox.YLength, 3),
                                    round(sh.BoundBox.ZLength, 3)],
                       "fits_x1c_256": max(sh.BoundBox.XLength, sh.BoundBox.YLength, sh.BoundBox.ZLength) <= 256}
        for ext in ("stl", "3mf"):
            p = os.path.join(outdir, f"{cand}_{label}_X1C.{ext}")
            try:
                m.write(p)
                files[f"x1c_{label}_{ext}"] = p
            except Exception as e:  # report, don't hide
                print(f"WARN {cand}: could not write {p}: {e}")
    # round trip: re-read the assembly STEP and compare solid volumes
    rt = Part.Shape()
    rt.read(step)
    ref = sum(parts[n].Shape.Volume for n in asm_names)
    files["_roundtrip"] = {"solids": len(rt.Solids), "expected_solids": len(asm_names),
                           "volume_mm3": round(rt.Volume, 1), "model_volume_mm3": round(ref, 1),
                           "rel_err": abs(rt.Volume - ref) / ref}
    return files


# --------------------------------------------------------------------- main

def run(cand, rev):
    outdir = os.path.join(OUT, cand)
    os.makedirs(outdir, exist_ok=True)
    doc = App.newDocument(f"thermostat_{cand}")
    rows = load_params(cand)
    sh = make_sheet(doc, rows)
    v = sheet_values(sh, rows)
    parts = build(doc, v)
    doc.recompute()
    bad = [o.Name for o in doc.Objects if "Invalid" in o.State or "Error" in o.State]
    for n, o in parts.items():
        if o.Shape.isNull() or not o.Shape.isValid():
            bad.append(n)
    if bad:
        raise SystemExit(f"{cand}: recompute failed: {bad}")
    extra = apply_id(doc, parts, v)
    for n in ["Body", "WallPlate"] + list(extra):
        s_ = parts[n].Shape
        if s_.isNull() or not s_.isValid() or len(s_.Solids) < 1:
            raise SystemExit(f"{cand}: ID shape {n} invalid")
    fc = os.path.join(outdir, f"thermostat_{cand}.FCStd")
    doc.saveAs(fc)

    # parametric smoke test: bump a cell, recompute, confirm the body follows, restore.
    # front_t drives depth for every candidate (face is a fixed override for P40 since v1.2).
    # ID variants (computed shapes) don't follow the sheet: the test runs on the skeleton body.
    smoke_obj = doc.getObject("Body")
    d0 = smoke_obj.Shape.BoundBox.ZLength
    r = next(i for i, x in enumerate(rows, start=2) if x["alias"] == "front_t")
    old = sh.get(f"B{r}")
    old = old.Value if hasattr(old, "Value") else old
    sh.set(f"B{r}", str(float(old) + 1.0))
    doc.recompute()
    d1 = smoke_obj.Shape.BoundBox.ZLength
    sh.set(f"B{r}", str(old))
    doc.recompute()
    d2 = smoke_obj.Shape.BoundBox.ZLength
    param_ok = abs(d1 - d0 - 1.0) < 1e-6 and abs(d2 - d0) < 1e-6

    res = checks(parts, v)
    res["parametric_smoke"] = {"depth_before": d0, "depth_with_front_t_plus_1": d1,
                               "depth_restored": d2, "pass": param_ok,
                               "object": "Body (skeleton)" + ("; ID body is a computed copy" if extra or v["id_variant"] else "")}
    files = export(doc, cand, parts, outdir)
    res["step_roundtrip"] = files.pop("_roundtrip")
    res["x1c_meshes"] = files.pop("_mesh", {})
    for k, mm in res["x1c_meshes"].items():
        mm["pass"] = mm["solid"] and not mm["non_manifolds"] and not mm["self_intersections"] and mm["fits_x1c_256"]
    res["step_roundtrip"]["pass"] = (res["step_roundtrip"]["solids"] >= res["step_roundtrip"]["expected_solids"]
                                     and res["step_roundtrip"]["rel_err"] < 1e-3)
    svgs = drawings(cand, parts, v, outdir, rev)
    bbs = {n: [round(x, 3) for x in (o.Shape.BoundBox.XMin, o.Shape.BoundBox.XMax, o.Shape.BoundBox.YMin,
                                     o.Shape.BoundBox.YMax, o.Shape.BoundBox.ZMin, o.Shape.BoundBox.ZMax)]
           for n, o in sorted(parts.items())}
    report = {
        "candidate": cand, "source_rev": rev, "freecad": ".".join(App.Version()[:3]),
        "units": "mm", "origin": "wall plane, plate centre; +x right, +y up, +z toward room",
        "params": {k: round(x, 4) for k, x in v.items()},
        "bounding_boxes_xmin_xmax_ymin_ymax_zmin_zmax": bbs,
        "checks": res,
        "files": sorted([os.path.basename(p) for p in files.values()] + svgs + [os.path.basename(fc)]),
    }
    report["pass"] = (not res["interference"] and all(x["pass"] for x in res["rules"] if x["limit"] != "<= 100")
                      and res["parametric_smoke"]["pass"] and res["step_roundtrip"]["pass"]
                      and res["detector_control"]["pass"]
                      and all(m["pass"] for m in res["x1c_meshes"].values()))
    with open(os.path.join(outdir, f"{cand}_report.json"), "w") as f:
        json.dump(report, f, indent=1, sort_keys=True)
    App.closeDocument(doc.Name)
    return report


def main():
    cands = os.environ.get("CANDIDATES", "P35,P40,P40U").split(",")
    rev = os.environ.get("SOURCE_REV", "unknown")
    summary = {}
    for c in cands:
        rep = run(c.strip(), rev)
        summary[c] = {"pass": rep["pass"], "face": rep["params"]["face"], "depth": rep["params"]["depth"],
                      "interference": rep["checks"]["interference"],
                      "failed_rules": [x for x in rep["checks"]["rules"] if not x["pass"]]}
        print(f"[{c}] face={rep['params']['face']} depth={rep['params']['depth']:.1f} pass={rep['pass']}")
        for x in rep["checks"]["interference"]:
            print(f"   INTERFERENCE {x}")
        for x in rep["checks"]["rules"]:
            print(f"   {'ok  ' if x['pass'] else 'FAIL'} {x['rule']}: {x['value']} ({x['limit']})")
        print(f"   param smoke: {rep['checks']['parametric_smoke']}")
        print(f"   STEP roundtrip: {rep['checks']['step_roundtrip']}")
    with open(os.path.join(OUT, "summary.json"), "w") as f:
        json.dump(summary, f, indent=1, sort_keys=True)
    ok = all(s["pass"] for s in summary.values())
    print("ALL PASS" if ok else "SOME CHECKS FAILED")
    return ok


ok = main()
if os.environ.get("EXIT_ON_DONE", "1") == "1":
    os._exit(0 if ok else 1)
