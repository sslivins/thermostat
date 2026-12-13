# ID mockup renders (concept v1.9, issue #4) from the FreeCAD render meshes.
#
#   blender -b --factory-startup -P render.py -- <mech_dir> <job> [<job> ...]
#
# Inputs: <mech_dir>/out/<cand>/render/*.stl (mm, CAD frame), <mech_dir>/out/<cand>/<cand>_report.json
# (params), <mech_dir>/renders/input/*.png (UX mock art, 480 x 480). Output: <mech_dir>/renders/work/<job>.png
# (no caption; captions and the contact sheet are added by run_renders.sh).
#
# Frames: CAD x right, y up, z out of the wall (mm). Blender world: x right, z up, wall = plane y = 0,
# room toward -y. The device empty rotates CAD into world (+90 deg about x) and scales mm -> m.
# Screen brightness is set from a calibration pre-pass (brief s5): screen white = k x wall radiance.

import json
import math
import os
import sys

import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
MECH = argv[0]
JOBS = argv[1:]
WORK = os.environ.get("RENDER_WORK") or os.path.join(MECH, "renders", "work")
os.makedirs(WORK, exist_ok=True)
MM = 0.001
# studio screen art (run_renders_fx.sh uses the MI home screen per ux-id-futuristic s3)
STUDIO_SCREEN = os.environ.get("RENDER_STUDIO_SCREEN", "screen-home-sp-c.png")

VARIANT = {"A": "P40", "B": "P40_B", "C": "P40_C", "D": "P40_D",
           # ux-id-futuristic directions (exploration, mech/id-futuristic)
           "FX1": "P40_FX1", "FX2": "P40_FX2", "FX3": "P40_FX3", "FX4": "P40_FX4",
           # round 2 (ux-id-futuristic v1.1 s8.3); R2 is colour-only on C; *P = Stefan's combination
           # (D4-style non-metal band + wall light) of each round-2 direction
           "R1": "P40_R1", "R2W": "P40_C", "R2G": "P40_C", "R3": "P40_R3",
           "R1P": "P40_R1", "R2P": "P40_C", "R3P": "P40_R3"}
# body finish per variant (render material choices, not measured finishes):
#   gloss = D1 gloss face over matte sides; band = D4 pearl band on the side walls (fx_band_z0..z1);
#   ztone = (hex, sheen): object z < depth - 4 takes this colour (R2: black front 4 mm on a light body)
STYLE = {"FX1": {"gloss": True}, "FX4": {"gloss": True, "band": True},
         "R1": {"gloss": True}, "R1P": {"gloss": True, "band": True},
         "R2W": {"ztone": ("#E9E5DE", 0.0)}, "R2G": {"ztone": ("#CFCBC4", 0.0)},
         "R2P": {"ztone": ("#8A8D91", 0.4)},
         "R3": {}, "R3P": {"band": True}}
HALO = ("FX2", "R1P", "R2P")  # variants with a rear halo proxy in *_halo frames
GLOW = ("R3", "R3P")  # variants with the underglow light guide


def srgb(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x / 12.92) if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4) for x in c) + (1.0,)


def kelvin(t):
    # linear-sRGB tint for a blackbody (normalised; approximations for 2700/3000/5000 K)
    table = {2700: (1.0, 0.43, 0.13), 3000: (1.0, 0.50, 0.20), 3400: (1.0, 0.58, 0.28),
             5000: (1.0, 0.82, 0.66), 6500: (1.0, 1.0, 1.0)}
    return table[t]


# ------------------------------------------------------------------ scene

def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 160
    sc.cycles.use_denoising = True
    sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.max_bounces = 8
    sc.render.film_transparent = False
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "None"
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.unit_settings.system = "METRIC"
    w = bpy.data.worlds.new("W")
    w.use_nodes = True
    sc.world = w
    return sc


def world_colour(c, strength):
    bg = bpy.context.scene.world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = c
    bg.inputs[1].default_value = strength


def mat_principled(name, base, rough, coat=0.0, coat_rough=0.02, ior=1.5, metal=0.0, bevel=0.0,
                   bump=None):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = base
    p.inputs["Roughness"].default_value = rough
    p.inputs["Metallic"].default_value = metal
    p.inputs["IOR"].default_value = ior
    p.inputs["Coat Weight"].default_value = coat
    p.inputs["Coat Roughness"].default_value = coat_rough
    p.inputs["Coat IOR"].default_value = 1.52
    normal_src = None
    if bevel > 0:
        b = nt.nodes.new("ShaderNodeBevel")
        b.inputs["Radius"].default_value = bevel
        b.samples = 8
        normal_src = b.outputs["Normal"]
    if bump is not None:
        normal_src = bump(nt, normal_src)
    if normal_src is not None:
        nt.links.new(normal_src, p.inputs["Normal"])
    return m


def body_bump(nt, normal_in):
    """Face: fine grain (PEI bed side). Sides: 0.2 mm layer lines along CAD z (object z)."""
    tc = nt.nodes.new("ShaderNodeTexCoord")
    wave = nt.nodes.new("ShaderNodeTexWave")
    wave.wave_type = "BANDS"
    wave.bands_direction = "Z"
    # Blender wave bands: phase = coord * scale * 20 (radians), so period = 2 pi / (20 scale): 0.2 mm
    wave.inputs["Scale"].default_value = (2 * math.pi) / (20 * 0.0002)
    wave.inputs["Distortion"].default_value = 0.0
    wave.inputs["Detail"].default_value = 0.0
    nt.links.new(tc.outputs["Object"], wave.inputs["Vector"])
    noise = nt.nodes.new("ShaderNodeTexNoise")
    noise.inputs["Scale"].default_value = 6000.0
    noise.inputs["Detail"].default_value = 2.0
    nt.links.new(tc.outputs["Object"], noise.inputs["Vector"])
    # side mask: 1 - |n . z_obj|
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    vt = nt.nodes.new("ShaderNodeVectorTransform")
    vt.vector_type = "NORMAL"
    vt.convert_from = "WORLD"
    vt.convert_to = "OBJECT"
    nt.links.new(geo.outputs["Normal"], vt.inputs["Vector"])
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(vt.outputs["Vector"], sep.inputs["Vector"])
    ab = nt.nodes.new("ShaderNodeMath")
    ab.operation = "ABSOLUTE"
    nt.links.new(sep.outputs["Z"], ab.inputs[0])
    side = nt.nodes.new("ShaderNodeMath")
    side.operation = "SUBTRACT"
    side.inputs[0].default_value = 1.0
    nt.links.new(ab.outputs[0], side.inputs[1])
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "FLOAT"
    nt.links.new(side.outputs[0], mix.inputs["Factor"])
    nt.links.new(noise.outputs["Fac"], mix.inputs["A"])
    nt.links.new(wave.outputs["Fac"], mix.inputs["B"])
    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.12
    bump.inputs["Distance"].default_value = 0.00003
    nt.links.new(mix.outputs["Result"], bump.inputs["Height"])
    if normal_in is not None:
        nt.links.new(normal_in, bump.inputs["Normal"])
    # roughness: face 0.70, sides 0.58
    p = nt.nodes["Principled BSDF"]
    rm = nt.nodes.new("ShaderNodeMapRange")
    rm.inputs["To Min"].default_value = 0.70
    rm.inputs["To Max"].default_value = 0.58
    nt.links.new(side.outputs[0], rm.inputs["Value"])
    nt.links.new(rm.outputs["Result"], p.inputs["Roughness"])
    return bump.outputs["Normal"]


def _sk(socks, name, typ):
    """Mix node sockets share names across data types; pick the one of the wanted type."""
    return [s for s in socks if s.name == name and s.type == typ][0]


def _side_step(nt, lo=0.35, hi=0.45):
    """0 on the face and its 45 deg bevel / 30 deg facets, 1 on the side walls (object-space normal)."""
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    vt = nt.nodes.new("ShaderNodeVectorTransform")
    vt.vector_type = "NORMAL"
    vt.convert_from = "WORLD"
    vt.convert_to = "OBJECT"
    nt.links.new(geo.outputs["Normal"], vt.inputs["Vector"])
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(vt.outputs["Vector"], sep.inputs["Vector"])
    ab = nt.nodes.new("ShaderNodeMath")
    ab.operation = "ABSOLUTE"
    nt.links.new(sep.outputs["Z"], ab.inputs[0])
    st = nt.nodes.new("ShaderNodeMapRange")  # side = 1 - |nz| mapped lo..hi -> 0..1 (clamped)
    st.inputs["From Min"].default_value = 1 - lo
    st.inputs["From Max"].default_value = 1 - hi
    nt.links.new(ab.outputs[0], st.inputs["Value"])
    return st.outputs["Result"]


def fx_body_material(var, v):
    """Body finish from STYLE[var]: gloss-black face (smooth PEI, ux-id-futuristic D1) over matte layer-lined
    sides, the dielectric 'titanium' pearl band on the side walls (object z fx_band_z0..z1), and the R2
    two-tone (light body behind a black front 4 mm). Render material choices, not measured finishes."""
    st = STYLE.get(var, {})
    m = mat_principled("BodyFX", srgb("#1A1A1A"), 0.70, ior=1.58, bevel=0.00025, bump=body_bump)
    nt = m.node_tree
    p = nt.nodes["Principled BSDF"]
    side = _side_step(nt)
    if st.get("gloss"):
        rough = nt.nodes.new("ShaderNodeMapRange")
        rough.inputs["To Min"].default_value = 0.15
        rough.inputs["To Max"].default_value = 0.70
        nt.links.new(side, rough.inputs["Value"])
        coat = nt.nodes.new("ShaderNodeMapRange")
        coat.inputs["To Min"].default_value = 0.5
        coat.inputs["To Max"].default_value = 0.0
        nt.links.new(side, coat.inputs["Value"])
        nt.links.new(coat.outputs["Result"], p.inputs["Coat Weight"])
        col = nt.nodes.new("ShaderNodeMix")
        col.data_type = "RGBA"
        _sk(col.inputs, "A", "RGBA").default_value = srgb("#0E0E0E")
        _sk(col.inputs, "B", "RGBA").default_value = srgb("#1A1A1A")
        nt.links.new(side, col.inputs["Factor"])
        rough_out, col_out = rough.outputs["Result"], _sk(col.outputs, "Result", "RGBA")
    else:  # matte as C (body_bump already drives roughness 0.70 face / 0.58 sides)
        rough_out = p.inputs["Roughness"].links[0].from_socket
        rgb = nt.nodes.new("ShaderNodeRGB")
        rgb.outputs[0].default_value = srgb("#1A1A1A")
        col_out = rgb.outputs[0]

    def zmask(lo, hi):
        tc = nt.nodes.new("ShaderNodeTexCoord")
        sep = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
        gt = nt.nodes.new("ShaderNodeMath")
        gt.operation = "GREATER_THAN"
        gt.inputs[1].default_value = lo  # STL object coords are mm (import scale is on the object)
        nt.links.new(sep.outputs["Z"], gt.inputs[0])
        lt = nt.nodes.new("ShaderNodeMath")
        lt.operation = "LESS_THAN"
        lt.inputs[1].default_value = hi
        nt.links.new(sep.outputs["Z"], lt.inputs[0])
        b1 = nt.nodes.new("ShaderNodeMath")
        b1.operation = "MULTIPLY"
        nt.links.new(gt.outputs[0], b1.inputs[0])
        nt.links.new(lt.outputs[0], b1.inputs[1])
        return b1.outputs[0]

    def blend(fac, hexc, r, sheen):
        nonlocal col_out, rough_out
        bc = nt.nodes.new("ShaderNodeMix")
        bc.data_type = "RGBA"
        _sk(bc.inputs, "B", "RGBA").default_value = srgb(hexc)
        nt.links.new(fac, bc.inputs["Factor"])
        nt.links.new(col_out, _sk(bc.inputs, "A", "RGBA"))
        br = nt.nodes.new("ShaderNodeMix")
        br.data_type = "FLOAT"
        _sk(br.inputs, "B", "VALUE").default_value = r
        nt.links.new(fac, br.inputs["Factor"])
        nt.links.new(rough_out, _sk(br.inputs, "A", "VALUE"))
        if sheen:
            sh = nt.nodes.new("ShaderNodeMath")
            sh.operation = "MULTIPLY"
            sh.inputs[1].default_value = sheen
            nt.links.new(fac, sh.inputs[0])
            nt.links.new(sh.outputs[0], p.inputs["Sheen Weight"])
            p.inputs["Sheen Roughness"].default_value = 0.4
        col_out, rough_out = _sk(bc.outputs, "Result", "RGBA"), _sk(br.outputs, "Result", "VALUE")

    if st.get("band"):
        band = nt.nodes.new("ShaderNodeMath")
        band.operation = "MULTIPLY"
        nt.links.new(zmask(v["fx_band_z0"], v["fx_band_z1"]), band.inputs[0])
        nt.links.new(side, band.inputs[1])
        blend(band.outputs[0], "#8A8D91", 0.35, 0.4)
    if st.get("ztone"):
        hexc, sheen = st["ztone"]
        blend(zmask(-1.0, v["depth"] - 4.0), hexc, 0.35 if sheen else 0.62, sheen)
    nt.links.new(col_out, p.inputs["Base Color"])
    nt.links.new(rough_out, p.inputs["Roughness"])
    return m


def sheet_material(v):
    """R1 cover sheet: clear PC over the active area, black gloss (rear mask ink under clear PC) elsewhere.
    Object coords are CAD mm. No AR film modelled (UX flag: AR needed for the 2 % reflectance target)."""
    m = bpy.data.materials.new("Sheet")
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes["Principled BSDF"]
    p.inputs["Roughness"].default_value = 0.03
    p.inputs["IOR"].default_value = 1.585
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Object"], sep.inputs["Vector"])
    wcy = v["panel_cy"] + v["aa_dy"]

    def inside(sock, c, half):
        d = nt.nodes.new("ShaderNodeMath")
        d.operation = "SUBTRACT"
        d.inputs[1].default_value = c
        nt.links.new(sock, d.inputs[0])
        a = nt.nodes.new("ShaderNodeMath")
        a.operation = "ABSOLUTE"
        nt.links.new(d.outputs[0], a.inputs[0])
        lt = nt.nodes.new("ShaderNodeMath")
        lt.operation = "LESS_THAN"
        lt.inputs[1].default_value = half
        nt.links.new(a.outputs[0], lt.inputs[0])
        return lt.outputs[0]
    win = nt.nodes.new("ShaderNodeMath")
    win.operation = "MULTIPLY"
    nt.links.new(inside(sep.outputs["X"], 0.0, v["panel_aa"] / 2), win.inputs[0])
    nt.links.new(inside(sep.outputs["Y"], wcy, v["panel_aa_h"] / 2), win.inputs[1])
    col = nt.nodes.new("ShaderNodeMix")
    col.data_type = "RGBA"
    _sk(col.inputs, "A", "RGBA").default_value = srgb("#060606")
    _sk(col.inputs, "B", "RGBA").default_value = (1, 1, 1, 1)
    nt.links.new(win.outputs[0], col.inputs["Factor"])
    nt.links.new(_sk(col.outputs, "Result", "RGBA"), p.inputs["Base Color"])
    nt.links.new(win.outputs[0], p.inputs["Transmission Weight"])
    return m


def screen_material(name, img_path, strength, base_hex="#141619"):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = srgb(base_hex)
    p.inputs["Roughness"].default_value = 1.0
    p.inputs["Coat Weight"].default_value = 1.0
    p.inputs["Coat Roughness"].default_value = 0.02
    p.inputs["Coat IOR"].default_value = 1.52
    if img_path:  # strength is set after calibration by set_screen()
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(img_path)
        tex.extension = "CLIP"
        tex.interpolation = "Cubic"
        nt.links.new(tex.outputs["Color"], p.inputs["Emission Color"])
        p.inputs["Emission Strength"].default_value = strength
    return m


def plane(name, w, h, cx, cy, z, mat, parent):
    """Rectangle in the CAD frame (mm) at height z facing +z, UV 0..1 over the rectangle."""
    me = bpy.data.meshes.new(name)
    x0, x1, y0, y1 = (cx - w / 2) * MM, (cx + w / 2) * MM, (cy - h / 2) * MM, (cy + h / 2) * MM
    me.from_pydata([(x0, y0, z * MM), (x1, y0, z * MM), (x1, y1, z * MM), (x0, y1, z * MM)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for i, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv.data[i].uv = c
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    ob.parent = parent
    ob.data.materials.append(mat)
    return ob


def import_stl(path, name, mat, parent):
    bpy.ops.wm.stl_import(filepath=path, global_scale=MM, forward_axis="Y", up_axis="Z")
    ob = bpy.context.selected_objects[0]
    ob.name = name
    bpy.context.view_layer.objects.active = ob
    bpy.ops.object.shade_smooth_by_angle(angle=math.radians(25))
    ob.parent = parent
    ob.data.materials.clear()
    ob.data.materials.append(mat)
    return ob


def box_obj(name, size, loc, mat, bevel=0.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    ob = bpy.context.active_object
    ob.name = name
    ob.scale = size
    bpy.ops.object.transform_apply(scale=True)
    if bevel:
        md = ob.modifiers.new("bev", "BEVEL")
        md.width = bevel
        md.segments = 4
    ob.data.materials.append(mat)
    return ob


def look_at(ob, target):
    d = Vector(target) - ob.location
    ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()


def camera(loc, target, lens=50.0, ortho=None):
    cd = bpy.data.cameras.new("Cam")
    cd.sensor_width = 36.0
    cd.clip_start = 0.005
    if ortho:
        cd.type = "ORTHO"
        cd.ortho_scale = ortho
    else:
        cd.lens = lens
    ob = bpy.data.objects.new("Cam", cd)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    look_at(ob, target)
    bpy.context.scene.camera = ob
    return ob


def area_light(name, loc, target, size, power, colour=(1, 1, 1)):
    ld = bpy.data.lights.new(name, "AREA")
    ld.size = size
    ld.energy = power
    ld.color = colour
    ob = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    look_at(ob, target)
    return ob


def point_light(name, loc, power, radius, colour):
    ld = bpy.data.lights.new(name, "POINT")
    ld.energy = power
    ld.shadow_soft_size = radius
    ld.color = colour
    ob = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    return ob


def text(body, loc, size, mat, rot=(math.pi / 2, 0, 0), align="CENTER"):
    cu = bpy.data.curves.new("T", "FONT")
    cu.body = body
    cu.size = size
    cu.align_x = align
    ob = bpy.data.objects.new("T", cu)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = rot
    ob.data.materials.append(mat)
    return ob


def emissive(hexc, s=1.0):
    m = bpy.data.materials.new("E" + hexc)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.remove(nt.nodes["Principled BSDF"])
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs[0].default_value = srgb(hexc)
    e.inputs[1].default_value = s
    nt.links.new(e.outputs[0], nt.nodes["Material Output"].inputs[0])
    return m


# --------------------------------------------------------------- device

def device(var, zc, screen_img, screen_on):
    cand = VARIANT[var]
    rdir = os.path.join(MECH, "out", cand, "render")
    with open(os.path.join(MECH, "out", cand, f"{cand}_report.json")) as f:
        rep = json.load(f)
    v = rep["params"]
    emp = bpy.data.objects.new("Device", None)
    bpy.context.scene.collection.objects.link(emp)
    emp.location = (0, 0, zc)
    emp.rotation_euler = (math.pi / 2, 0, 0)
    body_m = (fx_body_material(var, v) if var in STYLE else
              mat_principled("Body", srgb("#1A1A1A"), 0.70, ior=1.58, bevel=0.00025, bump=body_bump))
    import_stl(os.path.join(rdir, "Body.stl"), "Body", body_m, emp)
    if var == "FX2" and os.path.exists(os.path.join(rdir, "WallPlate.stl")):
        # D2: the plate edge is the visible rear step in the 3 mm gap (matte black, as printed)
        pm = mat_principled("Plate", srgb("#161616"), 0.75, ior=1.58)
        import_stl(os.path.join(rdir, "WallPlate.stl"), "WallPlate", pm, emp)
    if os.path.exists(os.path.join(rdir, "CoverSheet.stl")):
        # R1: 1.1 PC sheet, rear-printed black mask with a clear active-area window (render material)
        import_stl(os.path.join(rdir, "CoverSheet.stl"), "CoverSheet", sheet_material(v), emp)
    if os.path.exists(os.path.join(rdir, "GlowGuide.stl")):
        # R3: frosted light guide in the bottom rear edge; emission set by the glow frames only
        gm = mat_principled("Glow", srgb("#BEBAB2"), 0.5, ior=1.49)
        gm.node_tree.nodes["Principled BSDF"].inputs["Emission Color"].default_value = kelvin(2700) + (1.0,)
        gm.node_tree.nodes["Principled BSDF"].inputs["Emission Strength"].default_value = 0.0
        import_stl(os.path.join(rdir, "GlowGuide.stl"), "GlowGuide", gm, emp)
    # v2.0: the W1F radar window is part of Body.stl (flush, same material, unmarked): nothing to add
    if os.path.exists(os.path.join(rdir, "ALSPipe.stl")):
        am = (mat_principled("ALS", srgb("#08080A"), 0.12, coat=1.0) if STYLE.get(var, {}).get("gloss") else
              mat_principled("ALS", srgb("#08080A"), 0.65))
        import_stl(os.path.join(rdir, "ALSPipe.stl"), "ALSPipe", am, emp)
    # window interior: panel off area (window size) + active area screen, under the cover glass front
    wcy = v["panel_cy"] + v["aa_dy"]
    aa_w, aa_h = v["panel_aa"], v["panel_aa_h"]
    s_img = os.path.join(MECH, "renders", "input", screen_img) if screen_img else None
    if os.path.exists(os.path.join(rdir, "IDGlass.stl")):
        gm = mat_principled("Ink", srgb("#0B0B0C"), 0.9, coat=1.0, coat_rough=0.02)
        import_stl(os.path.join(rdir, "IDGlass.stl"), "Glass", gm, emp)
        plane("Screen", aa_w, aa_h, 0, wcy, v["depth"] + 0.004,
              screen_material("Scr", s_img, screen_on, base_hex="#0B0B0C"), emp)
    else:
        z = v["z_pan1"]
        off_hex = "#0B0B0C" if var in ("R1", "R1P") else "#141619"  # R1: black-matrix panel behind the mask
        plane("PanelOff", v["panel_ctp_w"], v["panel_ctp_h"], 0, v["panel_cy"], z - 0.01,
              screen_material("Off", None, 0, base_hex=off_hex), emp)
        plane("Screen", aa_w, aa_h, 0, wcy, z - 0.005, screen_material("Scr", s_img, screen_on, base_hex=off_hex), emp)
    return emp, v, rep


# ------------------------------------------------------------ calibration

def calibrate(sample_world, cam_back=0.3, ortho=0.02):
    """Render a tiny head-on view of a diffuse wall point with the screen off; return mean linear luminance."""
    sc = bpy.context.scene
    keep = (sc.camera, sc.render.resolution_x, sc.render.resolution_y, sc.cycles.samples,
            sc.view_settings.view_transform, sc.view_settings.exposure, sc.render.image_settings.file_format)
    cam = camera((sample_world[0], -cam_back, sample_world[2]), sample_world, ortho=ortho)
    sc.render.resolution_x = sc.render.resolution_y = 32
    sc.cycles.samples = 64
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.exposure = 0.0
    sc.render.image_settings.file_format = "OPEN_EXR"
    p = os.path.join(WORK, "_cal.exr")
    sc.render.filepath = p
    bpy.ops.render.render(write_still=True)
    img = bpy.data.images.load(p)
    px = list(img.pixels)
    n = len(px) // 4
    lum = sum(0.2126 * px[4 * i] + 0.7152 * px[4 * i + 1] + 0.0722 * px[4 * i + 2] for i in range(n)) / n
    bpy.data.images.remove(img)
    os.remove(p)
    (sc.camera, sc.render.resolution_x, sc.render.resolution_y, sc.cycles.samples,
     sc.view_settings.view_transform, sc.view_settings.exposure, sc.render.image_settings.file_format) = keep
    bpy.data.objects.remove(cam)
    return lum


def set_screen(strength):
    for m in bpy.data.materials:
        if m.name.startswith("Scr") and m.node_tree.nodes.get("Principled BSDF"):
            p = m.node_tree.nodes["Principled BSDF"]
            if p.inputs["Emission Color"].is_linked:
                p.inputs["Emission Strength"].default_value = strength


# ------------------------------------------------------------------ scenes

def studio(var, screen_img, on):
    sc = reset()
    world_colour(srgb("#D8D8D8"), 0.25)
    grey = mat_principled("Backdrop", srgb("#D8D8D8"), 0.9)
    box_obj("Backdrop", (2.0, 0.01, 1.6), (0, 0.005, 0.0), grey)
    area_light("Key", (-0.45, -0.55, 0.45), (0, 0, 0), 0.6, 60.0)
    area_light("Rim", (0.45, -0.12, 0.08), (0, -0.015, 0), 0.25, 12.0)
    area_light("Fill", (0.2, -0.8, -0.1), (0, 0, 0), 1.0, 10.0)
    emp, v, rep = device(var, 0.0, screen_img, 0.0)
    return sc, v, rep


def wall_scene(var, site, evening=False):
    sc = reset()
    zc = 1.45
    wall_hex = "#ECE9E2" if site == "MI" else "#F2F0EB"
    wm = mat_principled("Wall", srgb(wall_hex), 0.9)
    box_obj("Wall", (4.0, 0.02, 2.8), (0, 0.01, 1.4), wm)
    floor_m = mat_principled("Floor", srgb("#8A7560"), 0.5)
    box_obj("Floor", (4.0, 3.0, 0.02), (0, -1.5, -0.01), floor_m)
    trim = mat_principled("Trim", srgb("#F4F3EF"), 0.35)
    # door casing (70 x 15 mm) and the dark opening left of it
    box_obj("Casing", (0.07, 0.015, 2.1), (-0.465, -0.0075, 1.05), trim, bevel=0.002)
    dark = mat_principled("Opening", srgb("#3A3632"), 0.9)
    box_obj("Opening", (0.8, 0.001, 2.03), (-0.9, -0.0006, 1.015), dark)
    # single-gang plate 69.9 x 114.3, centre 1.20 m, 150 mm edge gap to the left of the thermostat
    sx = -(109.0 / 2 + 150.0 + 69.9 / 2) * MM
    plate_m = mat_principled("Switch", srgb("#F7F7F4"), 0.25, ior=1.5)
    box_obj("SwitchPlate", (0.0699, 0.006, 0.1143), (sx, -0.003, 1.20), plate_m, bevel=0.002)
    box_obj("Rocker", (0.033, 0.006, 0.067), (sx, -0.007, 1.20), plate_m, bevel=0.0015)
    img = "screen-home-mi-f.png" if site == "MI" else "screen-home-sp-c.png"
    if not evening:
        world_colour(srgb("#C8CDD4"), 0.35)
        area_light("Window", (-1.6, -1.2, 1.7), (0, 0, 1.45), 1.4, 900.0, kelvin(5000))
        area_light("Downlight", (0.4, -0.9, 2.7), (0.2, 0, 1.3), 0.3, 40.0, kelvin(3000))
    else:
        world_colour(srgb("#202024"), 0.02)
        # 2700 K lamp, white-balanced part way (as a phone camera would): 3400 K render colour
        point_light("Lamp", (-1.0, -1.1, 1.0), 60.0, 0.12, kelvin(3400))
    emp, v, rep = device(var, zc, img, 0.0)
    return sc, v, rep, zc


def add_halo(v, zc, power, var="FX2"):
    """Rear halo render proxy (no such part exists: needs an LED ring + light guide, ux-id-futuristic s4.2).
    Four strip area lights aimed outward and back at the wall at 45 deg, 2700 K. FX2: in the rear gap just
    outside the plate edge (CAD z 1.5). R1P/R2P: just outside the rear reveal (z 0.75) - a <= 1.0 inset rear
    guide would be needed (s8.2 ruling 3). Returns the light objects."""
    if var == "FX2":
        h_out, zg, L = v["plate_s"] / 2 + 0.8, v["fx_uc_h"] / 2, v["plate_s"] - 4
    else:
        h_out, zg, L = v["face"] / 2 + 0.3, v["id_reveal_h"] / 2, v["face"] - 2 * v["id_corner_r"]
    obs = []
    for nm, (x, y), (dx, dy) in (("HaloT", (0, h_out), (0, 1)), ("HaloB", (0, -h_out), (0, -1)),
                                 ("HaloL", (-h_out, 0), (-1, 0)), ("HaloR", (h_out, 0), (1, 0))):
        p = dev_point(v, x, y, zg, zc)
        d = Vector((dx, 1.0, dy)).normalized()  # outward in the wall plane + toward the wall (+y world)
        ld = bpy.data.lights.new(nm, "AREA")
        ld.shape = "RECTANGLE"
        if dy:
            ld.size, ld.size_y = L * MM, 0.8 * MM
        else:
            ld.size, ld.size_y = 0.8 * MM, L * MM
        ld.energy = power
        ld.color = kelvin(2700)
        ob = bpy.data.objects.new(nm, ld)
        bpy.context.scene.collection.objects.link(ob)
        ob.location = p
        look_at(ob, p + d)
        obs.append(ob)
    return obs


def add_glow(v, zc, power):
    """R3 underglow: one strip area light at the light-guide bottom face (CAD x r3_glow_x0..x1, y -face/2,
    z 0..r3_glow_h), aimed down and back at the wall at 45 deg, 2700 K. The guide exists in CAD; its LEDs
    do not (ux-id-futuristic s8.3 flag). Returns the light objects."""
    x0, x1 = v["r3_glow_x0"], v["r3_glow_x1"]
    p = dev_point(v, (x0 + x1) / 2, -v["face"] / 2 - 0.3, v["r3_glow_h"] / 2, zc)
    ld = bpy.data.lights.new("Glow", "AREA")
    ld.shape = "RECTANGLE"
    ld.size, ld.size_y = (x1 - x0) * MM, v["r3_glow_t"] * MM
    ld.energy = power
    ld.color = kelvin(2700)
    ob = bpy.data.objects.new("Glow", ld)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = p
    look_at(ob, p + Vector((0.0, 1.0, -1.0)).normalized())
    return [ob]


def finish(sc, name, wall_lin, target, ratio, res):
    """Exposure so the wall/backdrop sits at `target` linear; screen white = ratio x wall radiance."""
    sc.view_settings.exposure = math.log2(target / max(wall_lin, 1e-6))
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.filepath = os.path.join(WORK, name + ".png")
    bpy.ops.render.render(write_still=True)
    meta = {"job": name, "wall_linear": wall_lin, "exposure_ev": sc.view_settings.exposure,
            "screen_ratio": ratio, "screen_strength": ratio * wall_lin if ratio else 0}
    with open(os.path.join(WORK, name + ".json"), "w") as f:
        json.dump(meta, f, indent=1)
    print("RENDERED", meta)


def dev_point(v, x, y, z, zc=0.0):
    """CAD mm -> world m for the device empty at height zc."""
    return Vector((x * MM, -z * MM, zc + y * MM))


def job(name):
    var, kind = name.split("_", 1)
    if kind in ("front34_lit", "front34_dark"):
        on = kind.endswith("lit")
        sc, v, rep = studio(var, STUDIO_SCREEN, on)
        lum = calibrate((0.09, 0, 0.09))
        set_screen(4.0 * lum if on else 0.0)
        tgt = dev_point(v, 0, 0, v["depth"] * 0.6)
        yaw, el, dist = math.radians(30), math.radians(10), 0.52
        camera(tgt + Vector((dist * math.sin(yaw) * math.cos(el), -dist * math.cos(yaw) * math.cos(el),
                             dist * math.sin(el))), tgt, lens=85)
        finish(sc, name, lum, 0.55, 4.0 if on else 0, (1600, 1200))
    elif kind == "chin":
        sc, v, rep = studio(var, STUDIO_SCREEN, True)
        lum = calibrate((0.09, 0, 0.09))
        set_screen(4.0 * lum)
        tgt = dev_point(v, 0, -v["face"] / 2 + 13, v["depth"] * 0.75)
        yaw, el, dist = math.radians(20), math.radians(-30), 0.26
        camera(tgt + Vector((dist * math.sin(yaw) * math.cos(el), -dist * math.cos(yaw) * math.cos(el),
                             dist * math.sin(el))), tgt, lens=85)
        finish(sc, name, lum, 0.55, 4.0, (1600, 1200))
    elif kind == "side":
        sc, v, rep = studio(var, STUDIO_SCREEN, True)
        # wall plane edge shown as a slab; dimensions as emissive geometry + text
        lum = calibrate((0.09, 0, 0.09))
        set_screen(4.0 * lum)
        bd = bpy.data.objects["Backdrop"]
        bd.scale = (0.01 / 2.0, 1, 1)  # thin: becomes a wall stub seen edge-on
        bd.location = (0.0, 0.005, 0.0)
        bpy.data.objects["Backdrop"].hide_render = True
        wall_m = mat_principled("WallSec", srgb("#BDB8AE"), 0.9)
        box_obj("WallStub", (0.06, 0.012, 0.20), (-0.02, 0.006, 0.0), wall_m)
        bg = mat_principled("BG", srgb("#E6E6E6"), 0.9)
        box_obj("BG", (0.01, 2.0, 1.2), (-0.25, -0.2, 0.0), bg)
        blue = emissive("#0055AA", 3.0)
        h = v["face"] / 2
        d = v["depth"]
        yd = -h - 9
        xs = h + 2  # draw on the camera side of the device

        def seg(p0, p1, r=0.00018):
            p0, p1 = Vector(p0), Vector(p1)
            mid, L = (p0 + p1) / 2, (p1 - p0).length
            bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=L, location=mid)
            ob = bpy.context.active_object
            ob.rotation_euler = (p1 - p0).to_track_quat("Z", "Y").to_euler()
            ob.data.materials.append(blue)
            return ob
        P = lambda y, z: dev_point(v, xs, y, z)  # noqa: E731
        seg(P(yd, 0), P(yd, d))
        seg(P(yd - 2, 0), P(-h - 1, 0)); seg(P(yd - 2, d), P(-h - 1, d))
        rot = (math.pi / 2, 0, math.pi / 2)
        text(f"{d:.1f} mm deep (face)", P(yd - 6.5, d / 2), 0.0042, blue, rot=rot)
        if v.get("rad_enable", 0) >= 0.5 and var != "D":
            # v2.0: nothing proud of the face; mark the flush W1F radar window on the chin
            text("flush W1F radar window (chin, x +31)", P(-h - 25, d / 2), 0.0036, blue, rot=rot)
        # face height: vertical dimension line in front of the face
        fxlab = {"FX2": f"rear undercut {v.get('fx_uc_in', 0):.1f} in x {v.get('fx_uc_h', 0):.1f} deep "
                        f"(plate edge shows {(v['face'] - v['plate_s']) / 2:.1f} in)",
                 "FX3": f"top/side facets {v.get('fx_facet_w', 0):.1f} x {v.get('fx_facet_a', 0):.0f} deg; "
                        f"bottom 1.2 x 45",
                 "FX4": f"pearl band z {v.get('fx_band_z0', 0):.0f}-{v.get('fx_band_z1', 0):.0f} "
                        f"({v.get('fx_band_z1', 0) - v.get('fx_band_z0', 0):.0f} mm, non-metal)",
                 "FX1": "gloss face, matte sides",
                 "R1": f"1.1 PC cover sheet on 0.1 OCA above y {v.get('r1_sheet_y0', 0):.1f}; chin printed",
                 "R2W": f"light body z 0-{v['depth'] - 4:.1f}, black front 4.0 (2-colour print)",
                 "R3": f"R{v.get('r3_corner_r', 0):.0f} corners, R{v.get('r3_front_r', 0):.1f} front fillet; "
                       f"light guide z 0-{v.get('r3_glow_h', 0):.0f} at the bottom"}.get(var)
        if fxlab:
            text(fxlab, P(-h - 31, d / 2), 0.0036, blue, rot=rot)
        if var == "FX4":  # band edges on the side wall
            for zb in (v["fx_band_z0"], v["fx_band_z1"]):
                seg(P(-h - 3, zb), P(-h - 0.5, zb))
        zf = d + 8
        seg(P(-h, zf), P(h, zf))
        seg(P(h, d + 1), P(h, zf + 2)); seg(P(-h, d + 1), P(-h, zf + 2))
        text(f"{v['face']:.0f} mm face", P(h + 6, zf), 0.0042, blue, rot=rot)
        tgt = dev_point(v, 0, -14, d / 2 + 4)
        camera(tgt + Vector((0.6, 0, 0)), tgt, ortho=0.185)
        finish(sc, name, lum, 0.55, 4.0, (1000, 1400))
    elif kind.startswith("wall"):
        _, site, *rest = kind.split("_")
        evening = "evening" in rest or (bool(rest) and rest[0] not in ("dark", "side45"))
        dark = "dark" in rest  # screen asleep (backlight off; screen-dark.png is an unlit panel)
        halo = "halo" in rest
        glow = "glow" in rest
        sc, v, rep, zc = wall_scene(var, site, evening)
        lum = calibrate((0.16, 0, 1.45))
        ratio = 0 if dark else (1.2 if evening else 4.0)
        set_screen(ratio * lum)
        expo_lum, extra = lum, {}
        if halo or glow:
            # darker hallway (lamp at 1/4, e.g. in the next room); the screen keeps its night level, the
            # camera re-exposes for the wall. The light accent on the wall (3-5 mm outside the edge, total) is
            # set to 0.25 x screen white: soft, never brighter than the screen (ux-id-futuristic s5.4).
            bpy.data.objects["Lamp"].data.energy *= 0.25
            expo_lum = calibrate((0.16, 0, 1.45))
            if halo:
                pt = (0.0, 0, zc + (v["face"] / 2 + 4) * MM)
            else:
                pt = (((v["r3_glow_x0"] + v["r3_glow_x1"]) / 2) * MM, 0, zc - (v["face"] / 2 + 4) * MM)
            l0 = calibrate(pt, ortho=0.002)
            p0 = 0.05
            lights = add_halo(v, zc, p0, var) if halo else add_glow(v, zc, p0)
            l1 = calibrate(pt, ortho=0.002)
            # total 0.25 x screen white; where the dimmed lamp already lights the wall above that (below the
            # device, R3), the accent adds 0.25 x (underglow) / 0.15 x (halo) screen white over the lamp level,
            # still about half the screen white or less
            tgt = max(0.25 * ratio * lum, l0 + (0.25 if glow else 0.15) * ratio * lum)
            pw = p0 * max(tgt - l0, 0.0) / max(l1 - l0, 1e-9)
            for ob in lights:
                ob.data.energy = pw
            if glow and "GlowGuide" in bpy.data.objects:  # the guide face itself reads as lit
                gp = bpy.data.objects["GlowGuide"].active_material.node_tree.nodes["Principled BSDF"]
                gp.inputs["Emission Strength"].default_value = 0.5 * ratio * lum
            extra = {("halo" if halo else "glow") + "_w_per_strip": pw, "peak_target_linear": tgt,
                     "wall_at_peak_off": l0, "screen_strength": ratio * lum,
                     "exposure_wall_linear_dimmed": expo_lum, "wall_at_peak_p0": l1,
                     "screen_white_linear": ratio * lum, "lamp_scale": 0.25, "peak_point_world": list(pt)}
        cam_loc, lens, tgt_c = Vector((0.30, -1.5, 1.6)), 50, (0.0, 0.0, 1.45)
        if "close" in rest:  # light-accent detail: 0.6 m from the wall, slightly above (same scene and exposure)
            cam_loc, lens = Vector((0.16, -0.6, 1.56)), 50
            if glow:  # below-edge accent: camera level with the device, framed a little lower
                cam_loc, tgt_c = Vector((0.16, -0.6, 1.47)), (0.0, 0.0, 1.42)
        if "side45" in rest:  # R2 extra frame: 45 deg to the wall normal, 1.5 m from the device, eye height
            cam_loc, lens = Vector((1.5 * math.sin(math.radians(45)), -1.5 * math.cos(math.radians(45)), 1.55)), 85
        camera(cam_loc, tgt_c, lens=lens)
        finish(sc, name, expo_lum, 0.22 if evening else 1.0, ratio, (1920, 1280))
        if extra:
            with open(os.path.join(WORK, name + ".json")) as f:
                meta = json.load(f)
            meta.update(extra)
            with open(os.path.join(WORK, name + ".json"), "w") as f:
                json.dump(meta, f, indent=1)
            print("HALO", extra)
    else:
        raise SystemExit("unknown job " + name)


for j in JOBS:
    job(j)
