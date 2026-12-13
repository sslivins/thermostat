# Futuristic ID directions D1-D4 (docs/ux-id-futuristic.md v1.0, issue #4) as computed bodies on the
# P40 skeleton (concept v2.0, CR-3 radar-only, variant C base). Exploration geometry only: not the
# baseline, not frozen, no contract/electronics/radar change.
#
#   id_variant 4 = D1 Monolith, 5 = D2 Float (halo is render-only), 6 = D3 Facet, 7 = D4 Band
#   round 2 (ux-id-futuristic v1.1 s8.3): 8 = R1 dead-front tile (CoverSheet part), 10 = R3 soft square
#   (R14 plan corners, R1.2 front fillet, GlowGuide part). R2 (black tile on a light body) is colour-only
#   on P40_C: no geometry here.
#
# build.py calls apply_fx() (geometry), fx_checks() (rules) and fx_drawings() (detail sections).
# Every check here is nominal CAD ([CAD-check]) or arithmetic ([calculated]); none is a measured fit.

import math

import FreeCAD as App
import Part

V = App.Vector
NAMES = {4: "D1 Monolith", 5: "D2 Float + Halo", 6: "D3 Facet", 7: "D4 Band",
         8: "R1 Dead-front tile", 10: "R3 Soft square + underglow"}


def is_fx(v):
    return v["id_variant"] >= 3.5


def kind(v):
    return int(round(v["id_variant"]))


def halfspace(n, p0, big=600.0):
    """Solid on the side of the plane through p0 that the normal n points into."""
    n = V(*n)
    n.normalize()
    b = Part.makeBox(big, big, big, V(-big / 2, -big / 2, 0))
    b.transformShape(App.Placement(V(*p0), App.Rotation(V(0, 0, 1), n)).toMatrix())
    return b


def facet_planes(v):
    """D3 outer planes as (name, outward normal, point): 30 deg top/left/right facets, the K4 bottom
    bevel (1.2 x 45) and four corner facets (leg L on the face plane, running out at depth D)."""
    h, d = v["face"] / 2, v["depth"]
    w, a = v["fx_facet_w"], math.radians(v["fx_facet_a"])
    cb = v["id_front_cb"]
    L, D = v["fx_corner_leg"], v["fx_corner_d"]
    sa, ca = math.sin(a), math.cos(a)
    s2 = math.sqrt(0.5)
    pl = [("top facet", (0, sa, ca), (0, h - w, d)),
          ("left facet", (-sa, 0, ca), (-(h - w), 0, d)),
          ("right facet", (sa, 0, ca), (h - w, 0, d)),
          ("bottom bevel", (0, -s2, s2), (0, -(h - cb), d))]
    k = L / D
    for sx, sy, nm in ((1, 1, "corner TR"), (-1, 1, "corner TL"), (1, -1, "corner BR"), (-1, -1, "corner BL")):
        pl.append((nm, (sx, sy, k), (sx * (h - L / 2), sy * (h - L / 2), d)))
    return pl


def apply_fx(doc, parts, v, H):
    """Build the FX body (Part::Feature 'BodyID'), the R1.5 plate and the ALS pipe. Returns extra parts."""
    k = kind(v)
    rrect_prism, rrect_wire, flare = H["rrect_prism"], H["rrect_wire"], H["flare"]
    h, d, wall = v["face"] / 2, v["depth"], v["body_wall"]
    hi = v["inner"] / 2
    g = lambda n: doc.getObject(n).Shape  # noqa: E731
    adds = [g(n) for n in ("Boss0", "Boss1", "Boss2", "Boss3", "Baffle", "ChamberWallL", "ChamberWallR",
                           "ChamberRear", "FrontPadCan", "RadomePad") if doc.getObject(n)]
    tool_names = ["TabSlot"] + [f"VentIn{i}" for i in range(6)] + \
                 [f"VentSide{s}{i}" for s in "LR" for i in range(4)] + [f"VentTop{i}" for i in range(10)] + \
                 ["RecoveryPinHole"] + [f"VentChin{i}" for i in range(6)] + ["ALSWindow"]
    tools = [g(n) for n in tool_names if doc.getObject(n)]
    R = v["r3_corner_r"] if k == 10 else v["id_corner_r"]
    Ri = min(v["r3_inner_r"] if k == 10 else v["id_inner_r"], R - wall)
    cavity = rrect_prism(-hi, hi, -hi, hi, Ri, -1, v["z_pan1"])
    fills = []
    rv = v["id_reveal"]
    if k == 10:
        # R3: R14 plan corners, R1.2 fillet on every front edge (tangent on the face plane at the same 1.2
        # inset as the C chamfer, so the K4 beam line is unchanged; checked in fx_checks), C rear reveal
        base = rrect_prism(-h, h, -h, h, R, 0, d)
        fe = [e for e in base.Edges if e.BoundBox.ZMin > d - 1e-6]
        outer = base.makeFillet(v["r3_front_r"], fe)
        ring = Part.makeBox(2 * h + 10, 2 * h + 10, v["id_reveal_h"] + 1, V(-h - 5, -h - 5, -1)).cut(
            rrect_prism(-h + rv, h - rv, -h + rv, h - rv, R - rv, -2, v["id_reveal_h"] + 1))
        outer = outer.cut(ring)
        # internal skeleton features (chamber walls, baffle) stop at the rounded outline
        adds = [a.common(outer) for a in adds]
        adds = [a for a in adds if a.Volume > 1e-6]
    elif k == 6:
        # D3: sharp square silhouette cut by facet planes
        outer = Part.makeBox(2 * h, 2 * h, d, V(-h, -h, 0))
        for _, n, p0 in facet_planes(v):
            outer = outer.cut(halfspace(n, p0))
        # inside fills so every facet keeps >= fx_facet_wall of plastic normal to it (O31 2.0 near the can);
        # kept above the main-board front face + clearance, so nothing reaches the board or its parts
        t = v["fx_facet_wall"]
        zf = v["z_mb1"] + v["fx_fill_clr"]
        lim = Part.makeBox(2 * h + 2, 2 * h + 2, d, V(-h - 1, -h - 1, zf))
        for nm, n, p0 in facet_planes(v):
            if nm == "bottom bevel":
                continue  # K4 bevel as C; its wall is covered by the C rule and the ray check below
            nn = V(*n)
            nn.normalize()
            f = halfspace(n, V(*p0) - nn * t).common(cavity).common(lim)
            if f.Volume > 1e-6:
                fills.append(f)
        ring = Part.makeBox(2 * h + 10, 2 * h + 10, v["id_reveal_h"] + 1, V(-h - 5, -h - 5, -1)).cut(
            Part.makeBox(2 * (h - rv), 2 * (h - rv), v["id_reveal_h"] + 3, V(-h + rv, -h + rv, -2)))
        outer = outer.cut(ring)
    else:
        # D1/D2/D4: variant C outline (R4 corners, 1.2 x 45 front bevel all round, K4 bottom 1.2)
        c, cb = v["id_front_c"], v["id_front_cb"]
        base = rrect_prism(-h, h, -h, h, R, 0, d - c)
        top = Part.makeLoft([rrect_wire(-h, h, -h, h, R, d - c),
                             rrect_wire(-h + c, h - c, -h + cb, h - c, R - c, d)], True, True)
        outer = base.fuse(top).removeSplitter()
        if k == 5:
            # D2 rear undercut as specified: inset fx_uc_in all round over z 0 .. fx_uc_h
            ui, uh = v["fx_uc_in"], v["fx_uc_h"]
            ring = Part.makeBox(2 * h + 10, 2 * h + 10, uh + 1, V(-h - 5, -h - 5, -1)).cut(
                rrect_prism(-h + ui, h - ui, -h + ui, h - ui, max(R - ui, 0.5), -2, uh + 1))
        else:
            ring = Part.makeBox(2 * h + 10, 2 * h + 10, v["id_reveal_h"] + 1, V(-h - 5, -h - 5, -1)).cut(
                rrect_prism(-h + rv, h - rv, -h + rv, h - rv, R - rv, -2, v["id_reveal_h"] + 1))
        outer = outer.cut(ring)
    wcy = v["panel_cy"] + v["aa_dy"]
    ww, wh = v["window"] / 2, v["window_h"] / 2
    window = Part.makeBox(2 * ww, 2 * wh, v["front_t"] + 2, V(-ww, wcy - wh, v["z_pan1"] - 1))
    if k == 8:
        # R1: printed frame skin under the cover sheet, outside the panel pocket, r1_frame_t thick (O31 2.0
        # class everywhere, so the can-side front stays >= 2.0 without the sheet), above y = r1_sheet_y0
        zs = v["z_pan1"] + v["r1_oca"]
        px, py0 = v["panel_ctp_w"] / 2 + v["pocket_clr"], v["panel_cy"] - v["panel_ctp_h"] / 2 - v["pocket_clr"]
        py1 = v["panel_cy"] + v["panel_ctp_h"] / 2 + v["pocket_clr"]
        y0 = v["r1_sheet_y0"]
        fr = cavity.common(Part.makeBox(2 * hi + 2, hi + 1 - y0, v["r1_frame_t"], V(-hi - 1, y0, zs - v["r1_frame_t"])))
        fr = fr.cut(Part.makeBox(2 * px, py1 - py0, 20, V(-px, py0, zs - 10)))
        fills.append(fr)
    shell = outer.cut(cavity).cut(window)
    if v["fx_win_c"] > 0:
        shell = shell.cut(flare(window.BoundBox, v["fx_win_c"], d))
    body = shell.fuse(adds + fills).removeSplitter()
    for t_ in tools:
        body = body.cut(t_)
    sc = v["fx_slot_c"]
    ar = v["als_d"] / 2
    if sc > 0:
        for i in range(6):
            body = body.cut(flare(g(f"VentChin{i}").BoundBox, sc, d))
        body = body.cut(Part.makeCone(ar, ar + sc + 0.2, sc + 0.2, V(v["als_x"], v["als_y"], d - sc)))
    body = body.removeSplitter()
    extra = {}
    if k == 8:
        # R1: the sheet replaces the face skin above y = r1_sheet_y0 (stops above the radar keep-out circle);
        # the panel pocket opens fully (the sheet, OCA-bonded to the cover glass, now covers the glass border)
        cut = Part.makeBox(2 * h + 10, h + 5 - y0, 10, V(-h - 5, y0, zs))
        cut = cut.fuse(Part.makeBox(2 * px, py1 - max(py0, y0), 10, V(-px, max(py0, y0), v["z_pan1"])))
        body = body.cut(cut).removeSplitter()
        rs = v["r1_sheet_r"]
        sheet = rrect_prism(-h, h, y0 - 2 * R, h, R, zs, d).common(Part.makeBox(2 * h, h - y0, d, V(-h, y0, 0)))
        if rs > 0:
            sheet = sheet.makeFillet(rs, [e for e in sheet.Edges if e.BoundBox.ZMin > d - 1e-6])
        extra["CoverSheet"] = sheet
        H["ALLOWED"].add(frozenset(("Zone_Antenna", "CoverSheet")))
    if k == 10:
        # R3 underglow: light guide in a pocket on the outer bottom face at the wall edge (render part; the
        # LEDs, their board position and routing are electronics', not modelled)
        gx0, gx1, gt, gh = v["r3_glow_x0"], v["r3_glow_x1"], v["r3_glow_t"], v["r3_glow_h"]
        guide = Part.makeBox(gx1 - gx0, gt, gh, V(gx0, -h, 0))
        body = body.cut(Part.makeBox(gx1 - gx0, gt + 0.01, gh + 0.01, V(gx0, -h - 0.01, -0.01))).removeSplitter()
        extra["GlowGuide"] = guide
        rb = v["r3_board_r"]
        if rb > 0:
            # proposal only (flag for hw-electronics): main-board top corners rounded concentric with the
            # R14 corners; the contract board (P40_R3_CB) is the check-only candidate that shows the clash
            mb = parts["MainBoard"].Shape
            bb = mb.BoundBox
            cx = h - R
            for sx in (-1, 1):
                ccx = sx * cx
                tool = Part.makeBox(R + 5, R + 5, bb.ZLength + 2,
                                    V(ccx if sx > 0 else ccx - R - 5, cx, bb.ZMin - 1)).cut(
                    Part.makeCylinder(rb, bb.ZLength + 4, V(ccx, cx, bb.ZMin - 2)))
                mb = mb.cut(tool)
            fm = doc.addObject("Part::Feature", "MainBoardR3")
            fm.Shape = mb.removeSplitter()
            parts["MainBoard"] = fm
    fb = doc.addObject("Part::Feature", "BodyID")
    fb.Shape = body
    parts["Body"] = fb
    # internal air next to the outer walls, for the wall-thickness check (cavity minus solid additions)
    void = cavity
    for s_ in adds + fills:
        void = void.cut(s_)
    vo = doc.addObject("Part::Feature", "FX_Void")
    vo.Shape = void
    vo.Visibility = False
    if fills:
        fo = doc.addObject("Part::Feature", "FX_FacetFills")
        fo.Shape = Part.makeCompound(fills)
        fo.Visibility = False
    ps = v["plate_s"] / 2
    pr = (R - v["body_wall"] - v["plate_clr"]) if k == 10 else 1.5  # R3: concentric with the cavity corner
    plate = parts["WallPlate"].Shape
    if k == 10 and v.get("r3_abs_corner_r", 0) > 0 and "Absorber" in parts:
        # R3 (UX #4 F-list): round the ABS-P pocket outer-bottom corner (abs_x1, abs_y0) so the pocket stays
        # >= 1.0 from the R11.5 plate corner; the absorber die-cut follows the same radius (flag electronics)
        rc = v["r3_abs_corner_r"]
        z0 = v["plate_t"] - v["abs_pocket_t"]
        fill = Part.makeBox(rc, rc, v["abs_pocket_t"], V(v["abs_x1"] - rc, v["abs_y0"], z0)).cut(
            Part.makeCylinder(rc, v["abs_pocket_t"] + 2, V(v["abs_x1"] - rc, v["abs_y0"] + rc, z0 - 1)))
        plate = plate.fuse(fill).removeSplitter()
        ab = parts["Absorber"].Shape.cut(Part.makeBox(rc, rc, 5, V(v["abs_x1"] - rc, v["abs_y0"], z0 - 1)).cut(
            Part.makeCylinder(rc, 7, V(v["abs_x1"] - rc, v["abs_y0"] + rc, z0 - 2)))).removeSplitter()
        fa = doc.addObject("Part::Feature", "AbsorberR3")
        fa.Shape = ab
        parts["Absorber"] = fa
    plate = plate.common(rrect_prism(-ps, ps, -ps, ps, pr, -1, v["plate_t"] + 1)).removeSplitter()
    fp = doc.addObject("Part::Feature", "WallPlateID")
    fp.Shape = plate
    parts["WallPlate"] = fp
    extra["ALSPipe"] = Part.makeCylinder(ar - 0.05, 6.0, V(v["als_x"], v["als_y"], d - 6.0))
    for n, s_ in extra.items():
        o = doc.addObject("Part::Feature", n)
        o.Shape = s_
        parts[n] = o
    return extra


# ------------------------------------------------------------------ checks

def _rule(res, name, value, limit, ok, kind_="CAD-check"):
    res["rules"].append({"rule": "FX " + name, "value": round(value, 3), "limit": limit,
                         "pass": bool(ok), "evidence": kind_})


def _outer_edge_faces(body, v, curved=False):
    """Outer faces that are neither the face plane nor a side wall: bevels, facets, corner facets
    (and, with curved=True, the R3 front fillets)."""
    hi = v["inner"] / 2
    out = []
    for f in body.Faces:
        if not curved and not isinstance(f.Surface, Part.Plane):
            continue
        c = f.CenterOfMass
        u0, u1, w0, w1 = f.ParameterRange
        n = f.normalAt((u0 + u1) / 2, (w0 + w1) / 2)
        if 0.2 < n.z < 0.98 and max(abs(c.x), abs(c.y)) > hi - 1.0 and c.z > v["depth"] - 8:
            out.append((f, n))
    return out


def print_overhangs(body, v):
    """Face-down X1C orientation (CAD +z toward the bed): classify bed-facing faces by angle from horizontal."""
    d = v["depth"]
    shallow, n45, bridges = [], 0.0, 0.0
    for f in body.Faces:
        u0, u1, w0, w1 = f.ParameterRange
        pts = [(u0 + (u1 - u0) * a, w0 + (w1 - w0) * b) for a in (0.25, 0.5, 0.75) for b in (0.25, 0.5, 0.75)]
        nz = []
        for u, w in pts:
            if f.isPartOfDomain(u, w):
                nz.append(f.normalAt(u, w).z)
        if not nz:
            nz = [f.normalAt((u0 + u1) / 2, (w0 + w1) / 2).z]
        z = max(nz)
        if z > 0.9995:
            if abs(f.CenterOfMass.z - d) > 1e-3:
                bridges += f.Area
            continue
        if z > math.sqrt(0.5) + 1e-3:
            ang = math.degrees(math.acos(min(z, 1.0)))
            bb = f.BoundBox
            shallow.append({"angle_from_horizontal_deg": round(ang, 1), "area_mm2": round(f.Area, 2),
                            "starts_on_bed": abs(bb.ZMax - d) < 1e-3, "height_mm": round(bb.ZLength, 2)})
        elif z > math.sqrt(0.5) - 1e-3:
            n45 += f.Area
    return shallow, round(n45, 1), round(bridges, 1)


def fx_checks(parts, v, res):
    k = kind(v)
    body = parts["Body"].Shape
    doc = parts["Body"].Document
    h, d, wall = v["face"] / 2, v["depth"], v["body_wall"]
    hi = v["inner"] / 2
    info = {"direction": NAMES[k], "id_variant": k}

    # shared variant-C rules that still apply
    ri = min(v["id_inner_r"], v["id_corner_r"] - wall)
    cc = (hi - ri) - v["mb_w"] / 2
    if k != 10:
        _rule(res, "square main-board corner inside the cavity corner, (inner/2 - ri) - mb_w/2 (mm)", cc, ">= 0",
              cc >= -1e-6, "calculated")
    dpl = parts["WallPlate"].Shape.distToShape(body)[0]
    _rule(res, "wall plate (R1.5) to body, nominal (mm)", dpl, ">= 0.2", dpl >= 0.2 - 1e-6)
    zmax = body.optimalBoundingBox().ZMax  # tight box; BoundBox is padded on the lofted/conical faces
    _rule(res, "overall depth, body z max (mm)", zmax, f"= {d}", abs(zmax - d) < 1e-2)
    if k != 5:
        _rule(res, "wall at the rear reveal (mm)", wall - v["id_reveal"], ">= 2.0 (O31)",
              wall - v["id_reveal"] >= 2.0 - 1e-6, "calculated")

    # K8: the left wall over the 2.4 GHz antenna flex span is intact and does not move inward
    slab = Part.makeBox(h - hi, v["antf_y1"] - v["antf_y0"], v["antf_z1"] - v["antf_z0"],
                        V(-h, v["antf_y0"], v["antf_z0"]))
    miss = slab.cut(body).Volume
    _rule(res, "K8 left wall over the antenna flex (x -54.5..-52.3, y 11..40, z 3.2..11.5): missing plastic (mm3)",
          miss, "= 0", miss < 1e-3)
    lw = body.common(Part.makeBox(h - hi + 0.5, v["antf_y1"] - v["antf_y0"], v["antf_z1"] + 1,
                                  V(-h - 0.5, v["antf_y0"], -1))).BoundBox
    _rule(res, "K8 lowest left-wall plastic in the antenna span vs the flex bottom z 3.2: margin (mm)",
          v["antf_z0"] - lw.ZMin, ">= 0", v["antf_z0"] - lw.ZMin >= -1e-6)

    # wall thickness between every outer bevel/facet face and the internal air (O31: 2.0 within 15 mm
    # of the option D can, approximated by the can box + 15 mm; elsewhere the FDM minimum)
    void = doc.getObject("FX_Void").Shape
    can = parts["RS_Can"].Shape.BoundBox if "RS_Can" in parts else None
    near = v["optd_near_mm"]
    worst = {}
    if can is not None:
        nb = Part.makeBox(can.XLength + 2 * near, can.YLength + 2 * near, can.ZLength + 2 * near,
                          V(can.XMin - near, can.YMin - near, can.ZMin - near))
        void_near = void.common(nb)
    for f, n in _outer_edge_faces(body, v, curved=(k == 10)):
        zones = []
        if can is not None:
            fn = f.common(nb)
            ff = f.cut(nb)
            # near-can faces are measured to the air inside the same 15 mm zone: the O31 pad ends exactly
            # at the zone boundary, so air just outside it belongs to the 'elsewhere' (1.2) class
            if fn.Area > 1e-3:
                zones.append(("near can", fn, 2.0, void_near))
            if ff.Area > 1e-3:
                zones.append(("elsewhere", ff, v["fdm_min_wall"], void))
        else:
            zones.append(("all", f, v["fdm_min_wall"], void))
        c = f.CenterOfMass
        tag = ("top" if c.y > hi - 1 and abs(c.x) < hi - 4 else "bottom" if c.y < -(hi - 1) and abs(c.x) < hi - 4
               else "left" if c.x < -(hi - 1) and abs(c.y) < hi - 4 else "right" if c.x > hi - 1 and abs(c.y) < hi - 4
               else "corner")
        for zn, sub, lim, air in zones:
            if air.Volume < 1e-6:
                continue
            t_ = sub.distToShape(air)[0]
            key = (tag, zn, lim)
            if key not in worst or t_ < worst[key]:
                worst[key] = t_
    for (tag, zn, lim), t_ in sorted(worst.items()):
        _rule(res, f"outer {tag} bevel/facet to internal air, {zn} (mm)", t_, f">= {lim}", t_ >= lim - 1e-3)
    # information: top exhaust slot ends to the outer edge treatment (same class exists on C: 1.98)
    vt = [doc.getObject(f"VentTop{i}").Shape for i in range(10)]
    edge_faces = [f for f, n in _outer_edge_faces(body, v) if f.CenterOfMass.y > hi - 1]
    if edge_faces:
        dv = min(f.distToShape(s_)[0] for f in edge_faces for s_ in vt)
        _rule(res, "top exhaust slot end to the top bevel/facet (mm, info; C is 1.98)", dv, "info", True)

    # K10 / Q-FX4: printability face-down on the X1C (bed-facing faces)
    shallow, a45, br = print_overhangs(body, v)
    info["print_shallow_overhangs"] = shallow
    info["print_45deg_area_mm2"] = a45
    info["print_bridge_area_mm2"] = br
    amin = min([s["angle_from_horizontal_deg"] for s in shallow], default=90.0)
    _rule(res, "face-down print: shallowest bed-facing face, angle from horizontal (deg; < 45 needs support "
               "or degrades)", amin, "info (>= 45 self-supporting)", True)
    lw_ = 0.42
    lh = 0.20
    if shallow:
        step = lh / math.tan(math.radians(amin))
        _rule(res, f"per-layer outward step at {amin:.0f} deg, 0.20 layer (mm; 0.42 line, ~0.5 line = 0.21 ok)",
              step, "info", True, "calculated")

    if k in (4, 7):
        st = d - v["z_pan1"]
        _rule(res, "D1/D4 glass-to-face step with the contract stack (mm; UX target 0.0 +/- 0.1)", st,
              "info (flag: flush needs the panel 1.2 forward or a cover lens)", True)
    if k == 7:
        m = v["fx_band_z0"] - v["antf_z1"]
        _rule(res, "D4 band bottom above the antenna flex top z 11.5 (mm)", m, ">= 0", m >= 0, "calculated")
        info["band_z"] = [v["fx_band_z0"], v["fx_band_z1"]]
    if k == 5:
        ui, uh = v["fx_uc_in"], v["fx_uc_h"]
        skirt = body.common(Part.makeBox(2 * h + 2, 2 * h + 2, uh, V(-h - 1, -h - 1, 0))).Volume
        _rule(res, f"D2 body plastic left below z {uh} (the skirt round the plate) (mm3)", skirt,
              "info (0 = skirt fully consumed)", True)
        _rule(res, "D2 skirt wall left by a 3.0 inset: body_wall - inset (mm)", wall - ui,
              f">= {v['fdm_min_wall']} to keep a skirt", True, "calculated")
        _rule(res, "D2 largest inset that keeps a printable skirt: body_wall - fdm_min_wall (mm)",
              wall - v["fdm_min_wall"], "info", True, "calculated")
        _rule(res, "D2 largest inset that keeps O31 2.0 near the can: body_wall - 2.0 (mm)", wall - 2.0, "info",
              True, "calculated")
        pex = h - v["plate_s"] / 2
        _rule(res, "D2 visible rear step = face/2 - plate/2 (plate edge exposed) (mm)", pex, "info (UX 3.0)", True,
              "calculated")
        zov = max(0.0, v["plate_t"] - body.BoundBox.ZMin)
        _rule(res, "D2 body-to-plate lateral engagement height (skirt over the plate edge) (mm)", zov,
              "info (0 = location must move to internal features, Gate 2b)", True)
        _rule(res, "D2 rear footprint (plate) >= box-mount minimum 97.3 (mm)", v["plate_s"], ">= 97.3",
              v["plate_s"] >= 97.3 - 1e-6, "calculated")
        info.update({"undercut_in": ui, "undercut_h": uh, "plate_exposed_inset": pex, "body_zmin": body.BoundBox.ZMin})
        # wall anchors (screw head keep-out dia screw_head_d) vs the undercut outline and the exposed plate edge;
        # also evaluated at the mech/cr3-radar v2.1 position anchor_x 41.5 (lead ruling Q-R15) without rebasing
        hr = v["screw_head_d"] / 2
        for ax, tag in ((v["anchor_x"], "this base"), (41.5, "v2.1 @ 804ad94")):
            mx = (h - ui) - (ax + hr)
            my = (h - ui) - (abs(v["anchor_y"]) + hr)
            _rule(res, f"D2 anchor head (+/-{ax}, {v['anchor_y']}) dia {v['screw_head_d']} edge to the undercut "
                       f"outline +/-{h - ui} [{tag}], min of x/y (mm)", min(mx, my), "> 0", min(mx, my) > 0,
                  "calculated")
            pe = v["plate_s"] / 2 - (ax + hr)
            _rule(res, f"D2 anchor head edge to the exposed plate edge [{tag}] (mm)", pe, ">= 1.2", pe >= 1.2,
                  "calculated")
        pw = v["abs_y0"] + v["plate_s"] / 2
        _rule(res, "D2 ABS-P pocket wall at the plate bottom edge, now visible in the gap (mm; x abs_x0..abs_x1)",
              pw, "info (fdm_min_wall {}: {})".format(v["fdm_min_wall"], "met" if pw >= v["fdm_min_wall"] - 1e-6
                                                       else "not met, cosmetic/print flag"), True, "calculated")
    if k == 6:
        wcy = v["panel_cy"] + v["aa_dy"]
        inner_edge = h - v["fx_facet_w"]
        ms = inner_edge - (v["window"] / 2 + v["fx_win_c"])
        mt = inner_edge - (wcy + v["window_h"] / 2 + v["fx_win_c"])
        _rule(res, "D3 facet inner edge to the window chamfer edge, sides (mm)", ms, ">= 1.2", ms >= 1.2, "calculated")
        _rule(res, "D3 facet inner edge to the window chamfer edge, top (mm)", mt, ">= 1.2", mt >= 1.2, "calculated")
        pk = inner_edge - (v["panel_ctp_w"] / 2 + v["pocket_clr"])
        _rule(res, "D3 facet inner edge outside the panel pocket, sides (mm)", pk, ">= 0", pk >= 0, "calculated")
        xbr = h - v["fx_corner_leg"] + v["id_front_cb"]
        _rule(res, "D3 bottom-right corner facet inner x at the face vs the radar keep-out x 40 (mm)", xbr - 40.0,
              ">= 0", xbr >= 40.0, "calculated")
        bot = [f for f, n in _outer_edge_faces(body, v) if abs(n.x) < 1e-6 and n.y < -0.5]
        bmin = min((f.BoundBox.XMin for f in bot), default=0.0)
        bmax = max((f.BoundBox.XMax for f in bot), default=0.0)
        _rule(res, "D3 bottom bevel stays 1.2 x 45 over the radar keep-out x 22..40: bevel face x span covers it "
                   f"({bmin:.1f}..{bmax:.1f})", bmax - bmin, "covers 22..40", bmin <= 22 and bmax >= 40)
        fl = doc.getObject("FX_FacetFills")
        if fl is not None:
            info["facet_fill_volume_mm3"] = round(fl.Shape.Volume, 1)
            info["facet_fill_zmin"] = round(fl.Shape.BoundBox.ZMin, 2)
            _rule(res, "D3 inner facet fills above the main-board front face (fill zmin - z_mb1) (mm)",
                  fl.Shape.BoundBox.ZMin - v["z_mb1"], f">= {v['fx_fill_clr']}",
                  fl.Shape.BoundBox.ZMin - v["z_mb1"] >= v["fx_fill_clr"] - 1e-6)
        a = math.radians(v["fx_facet_a"])
        info.update({"facet_w": v["fx_facet_w"], "facet_angle_deg": v["fx_facet_a"],
                     "facet_drop_z": round(v["fx_facet_w"] * math.tan(a), 3),
                     "corner_leg": v["fx_corner_leg"], "corner_depth": v["fx_corner_d"]})
    if k in (8, 10):
        _round2_checks(parts, v, res, info, k)
    res["fx"] = info


def _beam_tangent(body, v):
    """[CAD-check] y where the outer face plane (z = depth) ends at the bottom edge on the radar axis x, and the
    margin from the beam's lower E-plane edge at the face to it (same formula as the C rule in build.py)."""
    d = v["depth"]
    ws = body.slice(V(1, 0, 0), v["rad_x"])
    ys = [p.y for w in ws for p in w.discretize(Deflection=0.005) if p.z > d - 2e-3]
    yt = min(ys)
    z0 = v["z_mb1"] + v["rad_h_typ"]
    hy_o = v["rad_ap_half"] + (d - z0) * math.tan(math.radians(v["rad_hpbw_y"] / 2))
    return yt, (v["rad_y"] - hy_o) - yt


def _round2_checks(parts, v, res, info, k):
    body = parts["Body"].Shape
    doc = parts["Body"].Document
    h, d, wall = v["face"] / 2, v["depth"], v["body_wall"]
    hi = v["inner"] / 2
    kr = v["rad_keep_d"] / 2
    yt, mb = _beam_tangent(body, v)
    _rule(res, f"K4 beam: face plane ends at y {yt:.3f} on the radar axis x {v['rad_x']:.0f} (C chamfer: "
               f"{-h + v['id_front_cb']:.3f}); beam lower edge at the face to it (mm)", mb, ">= 0.5", mb >= 0.5 - 1e-3)
    info["face_plane_end_y_at_radar_x"] = round(yt, 4)
    if k == 8:
        sh = parts["CoverSheet"].Shape
        y0, zs = v["r1_sheet_y0"], v["z_pan1"] + v["r1_oca"]
        m = y0 - (v["rad_y"] + kr)
        _rule(res, "R1 cover sheet bottom edge above the radar keep-out circle top (mm)", m, ">= 0.3", m >= 0.3 - 1e-6,
              "calculated")
        _rule(res, "R1 cover sheet bottom edge y (CAD) (mm)", sh.BoundBox.YMin, f"= {y0}",
              abs(sh.BoundBox.YMin - y0) < 1e-3)
        g = sh.distToShape(parts["Panel"].Shape)[0]
        _rule(res, "R1 sheet to panel cover glass (OCA layer) (mm)", g, f"= {v['r1_oca']} (OCA, no air gap)",
              abs(g - v["r1_oca"]) < 1e-3)
        zt = sh.optimalBoundingBox().ZMax
        _rule(res, "R1 sheet outer face z = depth (no added depth) (mm)", zt, f"= {d}", abs(zt - d) < 1e-2)
        _rule(res, "R1 sheet thickness (mm)", d - zs, "1.0 .. 1.1 (UX)", 1.0 - 1e-6 <= d - zs <= 1.1 + 1e-6, "calculated")
        sb = sh.distToShape(body)[0]
        _rule(res, "R1 sheet to body, nominal (bond line on the frame; 0 = touching, no overlap) (mm)", sb, ">= 0",
              sb >= 0)
        for nm, (x, y) in (("left frame", (-46.0, 20.0)), ("top band over the can", (18.5, 48.0)),
                           ("right frame", (46.0, 0.0))):
            col = body.common(Part.makeBox(0.2, 0.2, 6.0, V(x - 0.1, y - 0.1, zs - 6.0)))
            t = col.BoundBox.ZLength if col.Volume > 1e-9 else 0.0
            _rule(res, f"R1 printed frame under the sheet at ({x:.0f}, {y:.0f}) {nm}, CAD (mm)", t,
                  ">= 2.0 (O31 class)", t >= 2.0 - 1e-3)
        wcy = v["panel_cy"] + v["aa_dy"]
        _rule(res, "R1 mask band between the active-area bottom and the sheet edge (mm)",
              (wcy - v["panel_aa_h"] / 2) - y0, "info", True, "calculated")
        lip = y0 - (v["panel_cy"] - v["panel_ctp_h"] / 2)
        _rule(res, "R1 printed chin lip over the cover-glass bottom border (panel retention elsewhere is the "
                   "bond to the sheet) (mm)", lip, "info (flag: retention = OCA bond)", True, "calculated")
        _rule(res, "R1 face-down print: frame bonding face above the bed (chin is the only bed contact) (mm)",
              d - zs, "info (flag: support under the hidden bond face, or print rear-down with support)", True,
              "calculated")
        info.update({"sheet": [round(x, 3) for x in (sh.BoundBox.XMin, sh.BoundBox.XMax, sh.BoundBox.YMin,
                                                     sh.BoundBox.YMax, zs, d)]})
    if k == 10:
        R, Ri = v["r3_corner_r"], min(v["r3_inner_r"], v["r3_corner_r"] - wall)
        c = h - R
        info.update({"corner_r": R, "inner_r": Ri, "arc_centre": c, "front_fillet_r": v["r3_front_r"]})
        _rule(res, "R3 corner wall = outer R - inner R (concentric) (mm)", R - Ri, f">= {wall}", R - Ri >= wall - 1e-6,
              "calculated")
        mbs = parts["MainBoard"].Shape
        wring = H_rrect(-h, h, -h, h, R, 10, 25).cut(H_rrect(-hi, hi, -hi, hi, Ri, 9, 26))
        dmb = mbs.distToShape(wring)[0]
        iv = mbs.common(body).Volume
        tag = "proposal board (top corners R{:.1f})".format(v["r3_board_r"]) if v["r3_board_r"] > 0 else \
            "contract board (square corners)"
        _rule(res, f"R3 main board to body, {tag}: overlap volume (mm3)", iv, "= 0", iv < 1e-3)
        _rule(res, f"R3 main board to the outer wall (inner R{Ri:.1f} cavity), {tag}: nominal clearance (mm)", dmb,
              f">= {v['mb_edge_clr']}", dmb >= v["mb_edge_clr"] - 1e-3)
        cb = math.sqrt(2) * (v["mb_w"] / 2 - c) - Ri
        _rule(res, "R3 contract board top corner (+/-mb_w/2, mb_y1) beyond the inner R arc, radial (mm; > 0 = clash)",
              cb, "info", True, "calculated")
        rb_need = Ri - v["mb_edge_clr"]
        _rule(res, "R3 board corner radius needed (concentric, edge clearance kept) (mm)", rb_need, "info", True,
              "calculated")
        _rule(res, "R3 board area removed per top corner at that radius, (1 - pi/4) r^2 (mm2)",
              (1 - math.pi / 4) * rb_need ** 2, "info (flag: hw-electronics; top-left is the module/antenna corner)",
              True, "calculated")
        hb = v["mb_w"] / 2
        for t, lab in ((v["fdm_min_wall"], "FDM 1.2"), (2.0, "O31 2.0")):
            rmax = (math.sqrt(2) * (h - hb) - t - v["mb_edge_clr"]) / (math.sqrt(2) - 1)
            _rule(res, f"R3 largest plan corner R with the square contract board ({lab} wall + board clearance) (mm)",
                  rmax, "info", True, "calculated")
        lowv = sum(mbs.common(Part.makeBox(R + 6, R + 6, 60, V(c if sx > 0 else -c - R - 6, -c - R - 6, -10))).Volume
                   for sx in (-1, 1))
        _rule(res, "R3 main board (incl. tabs) inside the lower corner zones |x| > c, y < -c (mm3)", lowv,
              "info (0 = bottom corners need no board change)", True)
        # bosses: UX keep-out dia 8 round each boss centre vs the inner wall (slice at z 10)
        ring = Part.makeBox(2 * h + 2, 2 * h + 2, 2, V(-h - 1, -h - 1, 9)).cut(
            H_rrect(-hi, hi, -hi, hi, Ri, 8, 12))
        bm = 1e9
        for i in range(4):
            o = doc.getObject(f"Boss{i}")
            if o is None:
                continue
            bb = o.Shape.BoundBox
            cyl = Part.makeCylinder(4.0, 2, V(bb.Center.x, bb.Center.y, 9))
            bm = min(bm, cyl.distToShape(ring)[0])
        _rule(res, "R3 boss keep-out dia 8 (UX) to the inner wall, min of 4 (mm)", bm, ">= 0", bm >= 0)
        _rule(res, "R3 corner arc start x vs the radar keep-out x 40 (bottom-right) (mm)", c - 40.0, ">= 0",
              c >= 40.0, "calculated")
        _rule(res, "R3 corner arc start y vs the antenna flex top antf_y1 (mm)", c - v["antf_y1"], ">= 0",
              c >= v["antf_y1"], "calculated")
        # wall plate corner (concentric R) vs anchor heads and the ABS-P pocket
        ps = v["plate_s"] / 2
        pr = R - wall - v["plate_clr"]
        outside = Part.makeBox(2 * h + 10, 2 * h + 10, 20, V(-h - 5, -h - 5, -5)).cut(
            H_rrect(-ps, ps, -ps, ps, pr, -6, 16))
        dh = parts["ScrewHeads"].Shape.distToShape(outside)[0]
        _rule(res, f"R3 screw heads (anchors +/-{v['anchor_x']}, box screws) inside the R{pr:.1f} plate: head "
                   "keep-out edge to the plate outline (mm)", dh, "> 0", dh > 1e-3)
        rc = v.get("r3_abs_corner_r", 0)
        pc = math.hypot(v["abs_x1"] - c, v["abs_y0"] + c) if (v["abs_x1"] > c and v["abs_y0"] < -c) else None
        pw0 = (pr - pc) if pc is not None else (v["abs_y0"] + ps)
        _rule(res, f"R3 ABS-P square pocket corner ({v['abs_x1']}, {v['abs_y0']}) to the R{pr:.1f} plate corner "
                   "(round-2 value; info)", pw0, "info", True, "calculated")
        # pocket outline as modelled (rounded corner rc) vs the plate outline, CAD
        z0 = v["plate_t"] - v["abs_pocket_t"]
        pk = H_rrect(v["abs_x0"], v["abs_x1"], v["abs_y0"], v["abs_yn"], max(rc, 1e-3), z0, v["plate_t"]) \
            if rc > 0 else Part.makeBox(v["abs_x1"] - v["abs_x0"], v["abs_yn"] - v["abs_y0"], v["abs_pocket_t"],
                                        V(v["abs_x0"], v["abs_y0"], z0))
        pw = pk.distToShape(outside)[0]
        _rule(res, f"R3 ABS-P pocket (corner R{rc:g}) to the R{pr:.1f} plate outline, CAD (mm)", pw,
              ">= 1.0 (as the C pocket-to-edge rule)", pw >= 1.0 - 1e-6)
        da = parts["Absorber"].Shape.distToShape(outside)[0]
        _rule(res, "R3 absorber (modelled) to the plate outline, CAD (mm)", da, "info", True)
        # underglow guide
        gd = parts["GlowGuide"].Shape
        vi = sum(gd.common(doc.getObject(f"VentIn{i}").Shape).Volume for i in range(6) if doc.getObject(f"VentIn{i}"))
        _rule(res, "R3 light guide overlap with the underside intake slots (mm3)", vi, "= 0", vi < 1e-3)
        _rule(res, "R3 light guide x1 to the radar chin region x 13 (K9) (mm)", 13.0 - v["r3_glow_x1"], ">= 0",
              v["r3_glow_x1"] <= 13.0, "calculated")
        _rule(res, "R3 bottom wall left behind the guide = body_wall - guide depth (mm)", wall - v["r3_glow_t"],
              f">= {v['fdm_min_wall']} (FDM; outside 15 mm of the can)", wall - v["r3_glow_t"] >= v["fdm_min_wall"] - 1e-6,
              "calculated")
        can = parts["RS_Can"].Shape if "RS_Can" in parts else None
        if can is not None:
            dc = gd.distToShape(can)[0]
            _rule(res, "R3 light guide to the R_S can (O31 2.0 zone is 15 mm) (mm)", dc, "> 15", dc > v["optd_near_mm"])
        for b in ("Absorber", "ScrewHeads", "WallPlate"):
            if b in parts:
                _rule(res, f"R3 light guide to {b}, nominal (mm)", gd.distToShape(parts[b].Shape)[0], "info", True)
        _rule(res, "R3 guide width vs UX 1.5: UX width would leave a wall of (mm)", wall - 1.5, "info", True,
              "calculated")


def H_rrect(x0, x1, y0, y1, r, z0, z1):
    """Local rounded-rectangle prism (same construction as build.rrect_prism, kept here for the checks)."""
    e = []
    for (cx, cy), a0 in [((x1 - r, y0 + r), -90), ((x1 - r, y1 - r), 0), ((x0 + r, y1 - r), 90),
                         ((x0 + r, y0 + r), 180)]:
        a = math.radians(a0)
        p1 = V(cx + r * math.cos(a), cy + r * math.sin(a), z0)
        pm = V(cx + r * math.cos(a + math.pi / 4), cy + r * math.sin(a + math.pi / 4), z0)
        p2 = V(cx + r * math.cos(a + math.pi / 2), cy + r * math.sin(a + math.pi / 2), z0)
        if e:
            e.append(Part.LineSegment(e[-1].Vertexes[-1].Point, p1).toShape())
        e.append(Part.Arc(p1, pm, p2).toShape())
    e.append(Part.LineSegment(e[-1].Vertexes[-1].Point, e[0].Vertexes[0].Point).toShape())
    return Part.Face(Part.Wire(Part.__sortEdges__(e))).extrude(V(0, 0, z1 - z0))


# ---------------------------------------------------------------- drawings

def fx_drawings(cand, parts, v, H):
    """Detail sections for the FX directions (dimensions in mm). Returns [(name, Svg)].
    Left: section x = 0 at the top edge, drawn (z, y). Right: section y = +25 through the antenna span at
    the left edge, drawn (z + off, -x) so the outer left face sits at the same height as the top face."""
    Svg = H["Svg"]
    k = kind(v)
    h, d = v["face"] / 2, v["depth"]
    hi = v["inner"] / 2
    body, plate = parts["Body"].Shape, parts["WallPlate"].Shape
    s = Svg(f"{cand} ({NAMES[k]}): detail sections: top edge at x = 0 (left), left edge at y = +25 (right)",
            scale=8.0)

    def sec(shape, clip, n, at, f):
        try:
            ws = shape.common(clip).slice(n, at)
        except Exception:
            return []
        return [[f(p) for p in w.discretize(Deflection=0.02)] for w in ws]
    clip_a = Part.makeBox(4, 22, d + 4, V(-2, h - 18, -2))
    for shp, cls in ((body, "s"), (plate, "s"), (parts["Panel"].Shape, "z")):
        for p in sec(shp, clip_a, V(1, 0, 0), 0.0, lambda q: (q.z, q.y)):
            s.poly(p, cls)
    off = d + 14
    clip_b = Part.makeBox(20, 4, d + 4, V(-h - 1, 23, -2))
    for shp, cls in ((body, "s"), (plate, "s")):
        for p in sec(shp, clip_b, V(0, 1, 0), 25.0, lambda q: (q.z + off, -q.x)):
            s.poly(p, cls)
    for x0 in (0, off):
        s.poly([(x0, h - 19), (x0, h + 4)], "e")
        s.text(x0 - 0.5, h + 5, "wall", "tn", anchor="end")
    s.text(d / 2, h - 21, "A: x = 0, top edge", "tn")
    s.text(off + d / 2, h - 21, "B: y = +25, left edge (antenna span)", "tn")
    # K8 antenna flex band on the inner left wall face
    s.rect(v["antf_z0"] + off, hi - 0.3, v["antf_z1"] + off, hi, "a")
    s.text(v["antf_z1"] + off + 1, hi - 2.5, "2.4 GHz flex z 3.2..11.5 (K8)", "tn", anchor="start")
    s.dim_h(0, d, h + 8, f"depth {d:.1f}", ext_from=h)
    if k == 5:
        ui, uh = v["fx_uc_in"], v["fx_uc_h"]
        ps = v["plate_s"] / 2
        s.dim_h(0, uh, h - 15, f"{uh:.1f} gap", ext_from=h)
        s.dim_v(ps, h, -3, f"{h - ps:.1f}", ext_from=0)
        s.text(-6, (ps + h) / 2, "plate edge exposed", "tn", anchor="end")
        s.text(1, h - 25, f"UX spec {ui:.1f} x {uh:.1f}: the 2.2 skirt is fully consumed; the R1.5 plate is the rear step",
               "tn", anchor="start")
        s.dim_h(off + uh, off + v["antf_z0"], h + 3, f"{v['antf_z0'] - uh:.1f} wall end to flex")
    elif k == 6:
        w, a = v["fx_facet_w"], math.radians(v["fx_facet_a"])
        s.dim_v(h - w, h, d + 3, f"facet {w:.1f}", ext_from=d)
        s.dim_h(d - w * math.tan(a), d, h + 3, f"{w * math.tan(a):.2f} ({v['fx_facet_a']:.0f} deg)", ext_from=h)
        s.dim_v(h - w, h, off + d + 3, f"facet {w:.1f}", ext_from=off + d)
        s.text(1, h - 25, f"inner fills keep >= {v['fx_facet_wall']:.1f} plastic normal to each facet "
                          f"(fills at z >= {v['z_mb1'] + v['fx_fill_clr']:.1f})", "tn", anchor="start")
    elif k == 8:
        sh = parts["CoverSheet"].Shape
        for p in sec(sh, clip_a, V(1, 0, 0), 0.0, lambda q: (q.z, q.y)):
            s.poly(p, "a")
        zs = v["z_pan1"] + v["r1_oca"]
        s.dim_h(zs, d, h + 3, f"sheet {d - zs:.1f}", ext_from=h)
        s.dim_h(zs - v["r1_frame_t"], zs, h - 15, f"frame {v['r1_frame_t']:.1f}", ext_from=h)
        s.text(1, h - 25, f"R1: {d - zs:.1f} PC sheet (purple) on {v['r1_oca']:.1f} OCA over the cover glass; printed "
                          f"frame {v['r1_frame_t']:.1f} under the sheet outside the panel pocket", "tn", anchor="start")
    elif k == 10:
        s.text(1, h - 25, f"R3: R{v['r3_front_r']:.1f} front fillet (tangent at the 1.2 inset as C); plan corners "
                          f"R{v['r3_corner_r']:.0f} outside / R{min(v['r3_inner_r'], v['r3_corner_r'] - v['body_wall']):.1f}"
                          " inside", "tn", anchor="start")
    else:
        c = v["id_front_c"]
        s.dim_v(h - c, h, d + 3, f"{c:.1f} x 45", ext_from=d)
        if k == 7:
            s.dim_h(v["fx_band_z0"] + off, v["fx_band_z1"] + off, h + 3,
                    f"band z {v['fx_band_z0']:.0f}..{v['fx_band_z1']:.0f} (colour change only)", ext_from=h)
        s.text(1, h - 25, f"glass {d - v['z_pan1']:.1f} below the face (contract stack); flush needs a stack "
                          "change or a cover lens", "tn", anchor="start")
    out = [("fx_detail", s)]
    if k == 10:
        # Q-FX8 plan corner detail: section at the main-board mid-plane (body, board) and the plate at z 1.5
        R = v["r3_corner_r"]
        c = h - R
        t = Svg(f"{cand} (R3): Q-FX8 plan corners, top-right and bottom-right quadrants (section z = board mid; plate "
                "at z 1.5)", scale=6.0)
        zb = (v["z_mb0"] + v["z_mb1"]) / 2
        for y_lo, y_hi in ((25.0, h + 2), (-h - 2, -25.0)):
            clip = Part.makeBox(h + 2 - 25.0, y_hi - y_lo, 40, V(25.0, y_lo, -5))
            for shp, cls, z in ((body, "s", zb), (parts["MainBoard"].Shape, "z", zb), (plate, "v", 1.5),
                                (parts["ScrewHeads"].Shape, "n", v["plate_t"] + 0.5),
                                (parts["Absorber"].Shape, "a", parts["Absorber"].Shape.BoundBox.Center.z)):
                try:
                    ws = shp.common(clip).slice(V(0, 0, 1), z)
                except Exception:
                    ws = []
                for w in ws:
                    t.poly([(p.x, p.y) for p in w.discretize(Deflection=0.02)], cls)
        # contract (square) board outline for reference
        hb = v["mb_w"] / 2
        t.poly([(25.0, v["mb_y1"]), (hb, v["mb_y1"]), (hb, 25.0)], "h")
        for sy in (1, -1):
            t.circle(c, sy * c, 0.6, "d")
            t.poly([(c, sy * c), (c + R * math.sqrt(0.5), sy * (c + R * math.sqrt(0.5)))], "d")
            t.text(c + 1, sy * (c - 3), f"R{R:.0f} / R{min(v['r3_inner_r'], R - v['body_wall']):.1f} centre "
                                       f"({c:.1f}, {sy * c:.1f})", "tn", anchor="start")
        for i in range(4):
            o = parts["Body"].Document.getObject(f"Boss{i}")
            if o is not None and o.Shape.BoundBox.Center.x > 0:
                t.circle(o.Shape.BoundBox.Center.x, o.Shape.BoundBox.Center.y, 4.0, "n")
        t.text(26, 0, "black: body; orange: main board; grey dashed: contract board corner; red: screw heads, "
                      "boss dia 8 keep-out; purple: ABS-P", "tn", anchor="start")
        out.append(("r3_corners", t))
    return out
