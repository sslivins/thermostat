# Futuristic ID directions D1-D4 (docs/ux-id-futuristic.md v1.0, issue #4) as computed bodies on the
# P40 skeleton (concept v2.0, CR-3 radar-only, variant C base). Exploration geometry only: not the
# baseline, not frozen, no contract/electronics/radar change.
#
#   id_variant 4 = D1 Monolith, 5 = D2 Float (halo is render-only), 6 = D3 Facet, 7 = D4 Band
#
# build.py calls apply_fx() (geometry), fx_checks() (rules) and fx_drawings() (detail sections).
# Every check here is nominal CAD ([CAD-check]) or arithmetic ([calculated]); none is a measured fit.

import math

import FreeCAD as App
import Part

V = App.Vector
NAMES = {4: "D1 Monolith", 5: "D2 Float + Halo", 6: "D3 Facet", 7: "D4 Band"}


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
    R = v["id_corner_r"]
    Ri = min(v["id_inner_r"], R - wall)
    cavity = rrect_prism(-hi, hi, -hi, hi, Ri, -1, v["z_pan1"])
    fills = []
    rv = v["id_reveal"]
    if k == 6:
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
    plate = parts["WallPlate"].Shape.common(rrect_prism(-ps, ps, -ps, ps, 1.5, -1, v["plate_t"] + 1)).removeSplitter()
    fp = doc.addObject("Part::Feature", "WallPlateID")
    fp.Shape = plate
    parts["WallPlate"] = fp
    extra = {"ALSPipe": Part.makeCylinder(ar - 0.05, 6.0, V(v["als_x"], v["als_y"], d - 6.0))}
    for n, s_ in extra.items():
        o = doc.addObject("Part::Feature", n)
        o.Shape = s_
        parts[n] = o
    return extra


# ------------------------------------------------------------------ checks

def _rule(res, name, value, limit, ok, kind_="CAD-check"):
    res["rules"].append({"rule": "FX " + name, "value": round(value, 3), "limit": limit,
                         "pass": bool(ok), "evidence": kind_})


def _outer_edge_faces(body, v):
    """Planar outer faces that are neither the face plane nor a side wall: bevels, facets, corner facets."""
    hi = v["inner"] / 2
    out = []
    for f in body.Faces:
        if not isinstance(f.Surface, Part.Plane):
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
    for f, n in _outer_edge_faces(body, v):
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
    res["fx"] = info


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
    else:
        c = v["id_front_c"]
        s.dim_v(h - c, h, d + 3, f"{c:.1f} x 45", ext_from=d)
        if k == 7:
            s.dim_h(v["fx_band_z0"] + off, v["fx_band_z1"] + off, h + 3,
                    f"band z {v['fx_band_z0']:.0f}..{v['fx_band_z1']:.0f} (colour change only)", ext_from=h)
        s.text(1, h - 25, f"glass {d - v['z_pan1']:.1f} below the face (contract stack); flush needs a stack "
                          "change or a cover lens", "tn", anchor="start")
    return [("fx_detail", s)]
