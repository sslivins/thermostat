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
WORK = os.path.join(MECH, "renders", "work")
os.makedirs(WORK, exist_ok=True)
MM = 0.001

VARIANT = {"A": "P40", "B": "P40_B", "C": "P40_C", "D": "P40_D"}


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


def pir_bump(cx, cy):
    def f(nt, normal_in):
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        mp.inputs["Location"].default_value = (-cx * MM, -cy * MM, 0)
        nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
        wave = nt.nodes.new("ShaderNodeTexWave")
        wave.wave_type = "RINGS"
        wave.rings_direction = "Z"
        wave.wave_profile = "SIN"
        wave.inputs["Scale"].default_value = (2 * math.pi) / (20 * 0.0009)
        wave.inputs["Distortion"].default_value = 0.0
        nt.links.new(mp.outputs["Vector"], wave.inputs["Vector"])
        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.10
        bump.inputs["Distance"].default_value = 0.0001
        nt.links.new(wave.outputs["Fac"], bump.inputs["Height"])
        if normal_in is not None:
            nt.links.new(normal_in, bump.inputs["Normal"])
        return bump.outputs["Normal"]
    return f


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
    body_m = mat_principled("Body", srgb("#1A1A1A"), 0.70, ior=1.58, bevel=0.00025, bump=body_bump)
    import_stl(os.path.join(rdir, "Body.stl"), "Body", body_m, emp)
    if os.path.exists(os.path.join(rdir, "PIR.stl")):
        pm = mat_principled("PIR", srgb("#141414"), 0.30, bevel=0.0001, bump=pir_bump(v["pir_x"], v["pir_y"]))
        import_stl(os.path.join(rdir, "PIR.stl"), "PIR", pm, emp)
    if os.path.exists(os.path.join(rdir, "PIR_D.stl")):
        pm = mat_principled("PIRD", srgb("#202020"), 0.40, bevel=0.0001)
        import_stl(os.path.join(rdir, "PIR_D.stl"), "PIR_D", pm, emp)
    if os.path.exists(os.path.join(rdir, "ALSPipe.stl")):
        am = mat_principled("ALS", srgb("#08080A"), 0.65)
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
        plane("PanelOff", v["panel_ctp_w"], v["panel_ctp_h"], 0, v["panel_cy"], z - 0.01,
              screen_material("Off", None, 0), emp)
        plane("Screen", aa_w, aa_h, 0, wcy, z - 0.005, screen_material("Scr", s_img, screen_on), emp)
    return emp, v, rep


# ------------------------------------------------------------ calibration

def calibrate(sample_world, cam_back=0.3):
    """Render a tiny head-on view of a diffuse wall point with the screen off; return mean linear luminance."""
    sc = bpy.context.scene
    keep = (sc.camera, sc.render.resolution_x, sc.render.resolution_y, sc.cycles.samples,
            sc.view_settings.view_transform, sc.view_settings.exposure, sc.render.image_settings.file_format)
    cam = camera((sample_world[0], -cam_back, sample_world[2]), sample_world, ortho=0.02)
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
        sc, v, rep = studio(var, "screen-home-sp-c.png", on)
        lum = calibrate((0.09, 0, 0.09))
        set_screen(4.0 * lum if on else 0.0)
        tgt = dev_point(v, 0, 0, v["depth"] * 0.6)
        yaw, el, dist = math.radians(30), math.radians(10), 0.52
        camera(tgt + Vector((dist * math.sin(yaw) * math.cos(el), -dist * math.cos(yaw) * math.cos(el),
                             dist * math.sin(el))), tgt, lens=85)
        finish(sc, name, lum, 0.55, 4.0 if on else 0, (1600, 1200))
    elif kind == "chin":
        sc, v, rep = studio(var, "screen-home-sp-c.png", True)
        lum = calibrate((0.09, 0, 0.09))
        set_screen(4.0 * lum)
        tgt = dev_point(v, 0, -v["face"] / 2 + 13, v["depth"] * 0.75)
        yaw, el, dist = math.radians(20), math.radians(-30), 0.26
        camera(tgt + Vector((dist * math.sin(yaw) * math.cos(el), -dist * math.cos(yaw) * math.cos(el),
                             dist * math.sin(el))), tgt, lens=85)
        finish(sc, name, lum, 0.55, 4.0, (1600, 1200))
    elif kind == "side":
        sc, v, rep = studio(var, "screen-home-sp-c.png", True)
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
        if "pir_x" in v and v.get("pir_enable", 0) >= 0.5 and var != "D":
            apex = v["z_mb1"] + v["pir_spacer"] + v["pir_apex_h"]
            yp = v["pir_y"]
            yd2 = -h - 22
            seg(P(yd2, 0), P(yd2, apex))
            seg(P(yd2 - 2, apex), P(yp - 6, apex))
            seg(P(yd2 - 2, 0), P(yd - 2, 0))
            text(f"{apex:.2f} at the PIR lens tip ({apex - d:.2f} proud)", P(yd2 - 6.5, apex / 2), 0.0042, blue, rot=rot)
        # face height: vertical dimension line in front of the face
        zf = d + 8
        seg(P(-h, zf), P(h, zf))
        seg(P(h, d + 1), P(h, zf + 2)); seg(P(-h, d + 1), P(-h, zf + 2))
        text(f"{v['face']:.0f} mm face", P(h + 6, zf), 0.0042, blue, rot=rot)
        tgt = dev_point(v, 0, -14, d / 2 + 4)
        camera(tgt + Vector((0.6, 0, 0)), tgt, ortho=0.185)
        finish(sc, name, lum, 0.55, 4.0, (1000, 1400))
    elif kind.startswith("wall"):
        _, site, *rest = kind.split("_")
        evening = bool(rest)
        sc, v, rep, zc = wall_scene(var, site, evening)
        lum = calibrate((0.16, 0, 1.45))
        ratio = 1.2 if evening else 4.0
        set_screen(ratio * lum)
        cam_loc = Vector((0.30, -1.5, 1.6))
        camera(cam_loc, (0.0, 0.0, 1.45), lens=50)
        finish(sc, name, lum, 0.22 if evening else 1.0, ratio, (1920, 1280))
    else:
        raise SystemExit("unknown job " + name)


for j in JOBS:
    job(j)
