"""Blender building blocks: bevelled metal type, soft vinyl-toy shapes, studio light. Everything is built from code;
nothing is downloaded. Used by props.py and by a film's own props.py."""

import math
import os
import random  # noqa: F401  (re-exported to props)

import bpy  # isort: skip  (must come first: it makes bmesh and mathutils importable)
import bmesh
import numpy as np
from mathutils import Euler, Matrix, Vector

FONTS = os.environ.get("TVSHOP_FONTS", ".")
V = Vector
R = math.radians


def reset(w, h, samples=24, transparent=True):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    r = s.render
    r.engine = "CYCLES"
    s.cycles.device = "CPU"
    s.cycles.samples = samples
    s.cycles.use_denoising = True
    try:
        s.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception as e:
        print("no oidn", e)
    s.cycles.denoising_prefilter = "FAST"
    s.cycles.denoising_quality = "FAST"
    s.cycles.max_bounces = 5
    s.cycles.diffuse_bounces = 2
    s.cycles.glossy_bounces = 3
    s.cycles.caustics_reflective = False
    s.cycles.caustics_refractive = False
    r.resolution_x = w
    r.resolution_y = h
    r.resolution_percentage = 100
    r.film_transparent = transparent
    r.image_settings.file_format = "PNG"
    r.image_settings.color_mode = "RGBA"
    r.use_persistent_data = True
    r.threads_mode = "FIXED"
    r.threads = int(os.environ.get("BT", "4"))
    s.view_settings.view_transform = "Standard"
    return s


def env(strength=1.0, kind="studio"):
    """equirect light-box environment made with numpy, so nothing is downloaded"""
    H, W = 256, 512
    y = np.linspace(-1, 1, H)[:, None]
    x = np.linspace(-math.pi, math.pi, W)[None, :]
    base = np.where(y > 0, 0.25 + 0.55 * y, 0.10 + 0.10 * (y + 1))  # y=1 is up
    img = np.repeat(base[:, :, None], 3, 2) * np.ones((1, W, 1))
    img *= np.array([1.0, 0.97, 1.02])

    def box(cx, cy, w, h, v, c=(1, 1, 1)):
        m = (
            1
            / (1 + np.exp((np.abs(((x - cx + math.pi) % (2 * math.pi)) - math.pi) - w) * 40))
            * 1
            / (1 + np.exp((np.abs(y - cy) - h) * 50))
        )
        for k in range(3):
            img[:, :, k] += m * v * c[k]

    # Blender: centre of image looks toward -Y?  boxes are spread all round so rotation just moves glints
    for a in np.linspace(-math.pi, math.pi, 7)[:-1]:
        box(a, 0.55, 0.18, 0.22, 5)
        box(a + 0.5, 0.02, 0.05, 0.35, 3)
    box(0, -0.6, 3.2, 0.08, 1.2, (1, 0.8, 0.6))
    box(0, 0.9, 3.2, 0.10, 3)
    im = bpy.data.images.new("env", W, H, float_buffer=True)
    px = np.ones((H, W, 4), np.float32)
    px[:, :, :3] = img
    im.pixels.foreach_set(px.ravel())
    im.update()
    im.pack()
    w = bpy.data.worlds.new("w")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputWorld")
    b = nt.nodes.new("ShaderNodeBackground")
    t = nt.nodes.new("ShaderNodeTexEnvironment")
    m = nt.nodes.new("ShaderNodeMapping")
    c = nt.nodes.new("ShaderNodeTexCoord")
    t.image = im
    nt.links.new(c.outputs["Generated"], m.inputs[0])
    nt.links.new(m.outputs[0], t.inputs[0])
    nt.links.new(t.outputs[0], b.inputs[0])
    nt.links.new(b.outputs[0], o.inputs[0])
    b.inputs[1].default_value = strength
    return m  # rotate m.inputs['Rotation'] to sweep the glints


def mat(
    name,
    color=(0.8, 0.8, 0.8),
    metal=0.0,
    rough=0.4,
    emit=0.0,
    coat=0.0,
    ramp=None,
    axis="Z",
    spec=0.5,
    emitcol=None,
    span=1.0,
):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    p = nt.nodes.get("Principled BSDF")
    if p is None:
        nt.nodes.clear()
        p = nt.nodes.new("ShaderNodeBsdfPrincipled")
        o = nt.nodes.new("ShaderNodeOutputMaterial")
        nt.links.new(p.outputs[0], o.inputs[0])
    c = (*color, 1)
    p.inputs["Base Color"].default_value = c
    p.inputs["Metallic"].default_value = metal
    p.inputs["Roughness"].default_value = rough
    p.inputs["Coat Weight"].default_value = coat
    p.inputs["Specular IOR Level"].default_value = spec
    if emit:
        p.inputs["Emission Color"].default_value = (*(emitcol or color), 1)
        p.inputs["Emission Strength"].default_value = emit
    if ramp:
        g = nt.nodes.new("ShaderNodeTexCoord")
        s = nt.nodes.new("ShaderNodeSeparateXYZ")
        r = nt.nodes.new("ShaderNodeValToRGB")
        mr = nt.nodes.new("ShaderNodeMapRange")
        mr.inputs[1].default_value = -span / 2
        mr.inputs[2].default_value = span / 2
        nt.links.new(g.outputs["Object"], s.inputs[0])
        nt.links.new(s.outputs[axis], mr.inputs[0])
        nt.links.new(mr.outputs[0], r.inputs[0])
        nt.links.new(r.outputs[0], p.inputs["Base Color"])
        e = r.color_ramp.elements
        while len(e) > 1:
            e.remove(e[-1])
        e[0].position = ramp[0][0]
        e[0].color = (*ramp[0][1], 1)
        for pos, col in ramp[1:]:
            n = e.new(pos)
            n.color = (*col, 1)
        if emit:
            nt.links.new(r.outputs[0], p.inputs["Emission Color"])
    return m


def hexc(h):
    h = h.lstrip("#")
    v = [int(h[i : i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((c + 0.055) / 1.055) ** 2.4 if c > 0.04045 else c / 12.92 for c in v)


ERODE = 0.002
_fc = {}  # opened fonts

RAMPS = {
    "chrome": [
        (0, "#5a6a9c"),
        (0.30, "#cfdcff"),
        (0.47, "#ffffff"),
        (0.50, "#39406b"),
        (0.56, "#8fa2d8"),
        (0.80, "#eef4ff"),
        (1, "#ffffff"),
    ],
    "gold": [
        (0, "#b85a00"),
        (0.28, "#ffb400"),
        (0.47, "#fff3a0"),
        (0.50, "#a34a00"),
        (0.58, "#ff9d00"),
        (0.82, "#ffe24a"),
        (1, "#fffbd0"),
    ],
    "red": [
        (0, "#7a0010"),
        (0.35, "#d80a22"),
        (0.48, "#ff3a34"),
        (0.51, "#8a000c"),
        (0.62, "#d80a22"),
        (0.86, "#f7281f"),
        (1, "#ff7a5a"),
    ],
    "blue": [
        (0, "#04206e"),
        (0.35, "#1466ff"),
        (0.48, "#7cc4ff"),
        (0.51, "#06247c"),
        (0.62, "#1463ee"),
        (0.86, "#59b4ff"),
        (1, "#d8f2ff"),
    ],
    "green": [
        (0, "#00451c"),
        (0.35, "#0fae48"),
        (0.48, "#8dffa0"),
        (0.51, "#00521f"),
        (0.62, "#12b34b"),
        (0.86, "#5cf07c"),
        (1, "#e0ffe0"),
    ],
    "pink": [
        (0, "#a3005c"),
        (0.35, "#f0208a"),
        (0.48, "#ff7cc0"),
        (0.51, "#a80058"),
        (0.62, "#f0208a"),
        (0.86, "#ff5cb0"),
        (1, "#ffb0dc"),
    ],
    "mint": [
        (0, "#04543a"),
        (0.32, "#12b878"),
        (0.47, "#c4ffe2"),
        (0.50, "#077a50"),
        (0.60, "#18c684"),
        (0.84, "#7df5bf"),
        (1, "#effff7"),
    ],
    "orange": [
        (0, "#a83a00"),
        (0.30, "#ff7a00"),
        (0.47, "#ffe0a0"),
        (0.50, "#b84600"),
        (0.60, "#ff8a10"),
        (0.84, "#ffb84a"),
        (1, "#fff0cc"),
    ],
    "cream": [
        (0, "#cfc6a6"),
        (0.40, "#fffdf2"),
        (0.49, "#ffffff"),
        (0.51, "#d8cfae"),
        (0.62, "#fffbea"),
        (1, "#ffffff"),
    ],
}

# style: (inner plate, outer rim) behind the metal face
EDGE = {
    "gold": ("#4a0d04", "#c8200e"),
    "red": ("#fff4e0", "#3a0508"),
    "chrome": ("#0c1730", "#3f6bff"),
    "blue": ("#fff6da", "#0a1650"),
    "green": ("#fffbe0", "#06351a"),
    "pink": ("#fff6ff", "#5a0038"),
    "mint": ("#07261c", "#ffffff"),
    "orange": ("#2a0d00", "#ffffff"),
    "cream": ("#3a0d06", "#e8302a"),
}


def _font(font):
    from fontTools.ttLib import TTFont

    if font not in _fc:
        t = TTFont(os.path.join(FONTS, font + ".ttf"))
        _fc[font] = (t, t.getGlyphSet(), t.getBestCmap(), t["head"].unitsPerEm, t["hmtx"])
    return _fc[font]


def polys(s, font="ChironHeiHK", fallback="ChironHeiHK", ysc=1.18, spacing=0.03, size=1.0):
    """glyph outlines -> clean unioned integer polygons (units: 1/10000), centred"""
    from fontTools.pens.recordingPen import DecomposingRecordingPen
    import pyclipper

    K = 10000
    out = []
    x = 0
    for ch in s:
        fn = font if ord(ch) in _font(font)[2] else fallback
        t, gs, cm, em, hm = _font(fn)
        g = cm.get(ord(ch))
        if g is None:
            raise SystemExit("no glyph for " + ch + " (3D type can only use characters found in the fonts)")
        pen = DecomposingRecordingPen(gs)
        gs[g].draw(pen)
        con = []
        cur = []
        for op, a in pen.value:
            if op == "moveTo":
                cur = [a[0]]
            elif op == "lineTo":
                cur.append(a[0])
            elif op == "qCurveTo":
                pts = list(a)
                p0 = cur[-1]
                for i in range(len(pts) - 1):
                    c = pts[i]
                    e = (
                        pts[i + 1]
                        if i == len(pts) - 2
                        else ((pts[i][0] + pts[i + 1][0]) / 2, (pts[i][1] + pts[i + 1][1]) / 2)
                    )
                    for k in range(1, 7):
                        u = k / 6
                        cur.append(
                            (
                                (1 - u) ** 2 * p0[0] + 2 * u * (1 - u) * c[0] + u * u * e[0],
                                (1 - u) ** 2 * p0[1] + 2 * u * (1 - u) * c[1] + u * u * e[1],
                            )
                        )
                    p0 = e
            elif op == "curveTo":
                p0 = cur[-1]
                c1, c2, e = a
                for k in range(1, 9):
                    u = k / 8
                    cur.append(
                        tuple(
                            (1 - u) ** 3 * p0[j]
                            + 3 * u * (1 - u) ** 2 * c1[j]
                            + 3 * u * u * (1 - u) * c2[j]
                            + u**3 * e[j]
                            for j in (0, 1)
                        )
                    )
            elif op in ("closePath", "endPath"):
                if len(cur) > 2:
                    con.append(cur)
        adv = hm[g][0] / em
        if ch == "！":
            x -= 0.27
            adv = 0.70
        for c in con:
            out.append([(int((x + px / em) * K * size), int(py / em * ysc * K * size)) for px, py in c])
        x += adv + spacing
    pc = pyclipper.Pyclipper()
    pc.AddPaths(out, pyclipper.PT_SUBJECT, True)
    out = pc.Execute(pyclipper.CT_UNION, pyclipper.PFT_NONZERO, pyclipper.PFT_NONZERO)
    xs = [p[0] for c in out for p in c]
    ys = [p[1] for c in out for p in c]
    cx = (min(xs) + max(xs)) // 2
    cy = (min(ys) + max(ys)) // 2
    return [[(p[0] - cx, p[1] - cy) for p in c] for c in out], (max(xs) - min(xs)) / K, (max(ys) - min(ys)) / K


def offset(ps, d, fillholes=0):
    import pyclipper

    o = pyclipper.PyclipperOffset(arc_tolerance=30)
    o.AddPaths(ps, pyclipper.JT_ROUND, pyclipper.ET_CLOSEDPOLYGON)
    r = o.Execute(d * 10000)
    r = pyclipper.CleanPolygons(r, 8)
    r = [c for c in r if len(c) > 2]
    if fillholes:
        r = [c for c in r if pyclipper.Orientation(c) or abs(pyclipper.Area(c)) > fillholes * 1e8]
    return r


def solid(ps, depth, bevel, m, name="s", res=3):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "2D"
    cu.fill_mode = "BOTH"
    cu.extrude = depth
    cu.bevel_depth = bevel
    cu.bevel_resolution = res
    for c in ps:
        sp = cu.splines.new("POLY")
        sp.points.add(len(c) - 1)
        sp.use_cyclic_u = True
        sp.points.foreach_set("co", [v for p in c for v in (p[0] / 10000, p[1] / 10000, 0, 1)])
    cu.materials.append(m)
    ob = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(ob)
    ob.rotation_euler = (math.pi / 2, 0, 0)
    return ob


def text(
    s,
    style="gold",
    width=4.0,
    font="ChironHeiHK",
    depth=0.10,
    bevel=0.022,
    ysc=1.2,
    o1=0.05,
    o2=0.055,
    spacing=0.05,
    maxh=None,
):
    """three nested solids: gradient-metal face, dark plate, coloured rim plate. Scaled to `width` Blender units."""
    par = bpy.data.objects.new("T_" + s, None)
    bpy.context.scene.collection.objects.link(par)
    ps, w, h = polys(s, font, ysc=ysc, spacing=spacing)
    c1, c2 = EDGE[style]
    face = mat(
        "face",
        ramp=[(p, hexc(c)) for p, c in RAMPS[style]],
        axis="Y",
        metal=0.6 if style in ("gold", "chrome") else 0.25,
        rough=0.16,
        emit=0.30,
        coat=0.5,
        span=h,
    )
    layers = [(offset(ps, -(bevel + ERODE)), depth * 0.5, bevel, -depth, face)]
    if o1:
        layers.append(
            (
                offset(ps, o1, 0.004),
                depth * 0.6,
                0.012,
                depth * 0.1,
                mat("o1", hexc(c1), rough=0.5, coat=0.15, spec=0.3),
            )
        )
    if o2:
        layers.append(
            (
                offset(ps, o1 + o2, 0.02),
                depth * 1.0,
                0.016,
                depth * 1.4,
                mat("o2", hexc(c2), metal=0.3, rough=0.28, coat=0.6),
            )
        )
    for p, d, b, y, m in layers:
        ob = solid(p, d, b, m)
        ob.parent = par
        ob.location = (0, y, 0)
    k = width / (w + 2 * (o1 + o2))
    H = (h + 2 * (o1 + o2)) * k
    if maxh and H > maxh:
        k *= maxh / H
        H = maxh
    par.scale = (k, k, k)
    par["w"] = (w + 2 * (o1 + o2)) * k
    par["h"] = H
    return par


def camera(dist=8, z=0, lens=50, target=(0, 0, 0), x=0):
    c = bpy.data.cameras.new("c")
    c.lens = lens
    o = bpy.data.objects.new("c", c)
    bpy.context.scene.collection.objects.link(o)
    o.location = (x, -dist, z)
    d = Vector(target) - o.location
    o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.camera = o
    return o


def light(loc, energy, size=2, color=(1, 1, 1), target=(0, 0, 0)):
    l = bpy.data.lights.new("l", "AREA")
    l.energy = energy
    l.size = size
    l.color = color
    o = bpy.data.objects.new("l", l)
    o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(o)
    return o


def render(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def link(o, par=None):
    bpy.context.scene.collection.objects.link(o)
    if par:
        o.parent = par
    return o


def empty(name="e", par=None, loc=(0, 0, 0)):
    o = link(bpy.data.objects.new(name, None), par)
    o.location = loc
    return o


def mesh(name, fn, m, par, smooth=True):
    me = bpy.data.meshes.new(name)
    b = bmesh.new()
    fn(b)
    b.to_mesh(me)
    b.free()
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    if m:
        me.materials.append(m)
    return link(bpy.data.objects.new(name, me), par)


def rbox(size, r, m, par=None, loc=(0, 0, 0), rot=(0, 0, 0), seg=5):
    o = mesh(
        "box", lambda b: (bmesh.ops.create_cube(b, size=1), bmesh.ops.scale(b, vec=V(size), verts=b.verts)), m, par
    )
    o.location = loc
    o.rotation_euler = rot
    if r:
        k = o.modifiers.new("b", "BEVEL")
        k.width = min(r, min(size) * 0.499)
        k.segments = seg
        k.limit_method = "NONE"
        w = o.modifiers.new("w", "WEIGHTED_NORMAL")
        w.keep_sharp = False
    return o


def ball(r, m, par=None, loc=(0, 0, 0), scale=(1, 1, 1), rot=(0, 0, 0), seg=40):
    o = mesh("ball", lambda b: bmesh.ops.create_uvsphere(b, u_segments=seg, v_segments=seg // 2, radius=r), m, par)
    o.location = loc
    o.scale = scale
    o.rotation_euler = rot
    return o


def cyl(r, h, m, par=None, loc=(0, 0, 0), rot=(0, 0, 0), r2=None, bev=0.02, seg=48):
    o = mesh(
        "cyl",
        lambda b: bmesh.ops.create_cone(
            b, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=h
        ),
        m,
        par,
        smooth=False,
    )
    o.location = loc
    o.rotation_euler = rot
    if bev:
        k = o.modifiers.new("b", "BEVEL")
        k.width = bev
        k.segments = 3
        k.limit_method = "ANGLE"
    o.data.polygons.foreach_set("use_smooth", [True] * len(o.data.polygons))
    o.modifiers.new("w", "WEIGHTED_NORMAL")
    return o


def tube(pts, r, m, par=None, radii=None, res=12):
    cu = bpy.data.curves.new("tube", "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = r
    cu.bevel_resolution = 6
    cu.resolution_u = res
    cu.use_fill_caps = True
    s = cu.splines.new("NURBS")
    s.points.add(len(pts) - 1)
    s.use_endpoint_u = True
    s.order_u = min(4, len(pts))
    for i, p in enumerate(pts):
        s.points[i].co = (*p, 1)
        s.points[i].radius = radii[i] if radii else 1
    cu.materials.append(m)
    return link(bpy.data.objects.new("tube", cu), par)


def rrect(w, h, r, n=8, cx=0, cz=0, cw=True):
    pts = []
    for sx, sy, a0 in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270)):
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            pts.append(
                (
                    int((cx + sx * (w / 2 - r) + r * math.cos(a)) * 10000),
                    int((cz + sy * (h / 2 - r) + r * math.sin(a)) * 10000),
                )
            )
    return pts if cw else pts[::-1]


def blob(parts, m, par=None, voxel=0.035, smooth=8):
    """union of ellipsoids/capsules merged by voxel remesh -> soft vinyl-toy shape. parts: (loc,scale,rot) unit spheres"""

    def f(b):
        for p in parts:
            loc, sc = p[0], p[1]
            rot = p[2] if len(p) > 2 else (0, 0, 0)

            M = Matrix.Translation(V(loc)) @ Euler(rot).to_matrix().to_4x4() @ Matrix.Diagonal((*sc, 1))
            bmesh.ops.create_uvsphere(b, u_segments=24, v_segments=14, radius=1, matrix=M)

    o = mesh("blob", f, m, par)
    r = o.modifiers.new("r", "REMESH")
    r.mode = "VOXEL"
    r.voxel_size = voxel
    r.use_smooth_shade = True
    s = o.modifiers.new("s", "SMOOTH")
    s.factor = 0.5
    s.iterations = smooth
    return o


def caps(a, b, r, n=6):
    a, b = V(a), V(b)
    return [((a + (b - a) * k / (n - 1)), (r, r, r)) for k in range(n)]


def glove(par, m, kind, mirror=1, s=1.0):
    """white cartoon glove, wrist at origin, hand pointing +Z, palm facing -Y"""
    P = [((0, 0, 0.20), (0.17, 0.11, 0.17))]
    if kind == "open":
        for i, a in enumerate((-32, -10, 12, 34)):
            t = math.radians(a)
            P += caps((0.12 * math.sin(t) * 1.0, 0, 0.30), (0.42 * math.sin(t), 0, 0.22 + 0.40 * math.cos(t)), 0.062)
        P += caps((-0.10 * mirror, -0.03, 0.14), (-0.33 * mirror, -0.06, 0.27), 0.062)
    elif kind == "point":
        P += (
            [((0, -0.05, 0.24), (0.18, 0.15, 0.16))]
            + caps((-0.05 * mirror, 0, 0.3), (-0.05 * mirror, 0, 0.68), 0.066)
            + caps((-0.14 * mirror, -0.1, 0.16), (0.04 * mirror, -0.18, 0.24), 0.06)
        )
    elif kind == "thumb":  # fist seen side-on, thumb straight up after the -90 deg roll
        P += (
            [((0, -0.05, 0.22), (0.19, 0.17, 0.20))]
            + [((0.12 - 0.09 * i, -0.17, 0.30), (0.055, 0.07, 0.12)) for i in range(4)]
            + caps((0.08, -0.03, 0.14), (0.40, -0.03, 0.16), 0.105)
        )
    else:  # fist with thumb up along +X*mirror
        P += [((0, -0.05, 0.22), (0.18, 0.16, 0.18))] + caps(
            (-0.12 * mirror, -0.02, 0.24), (-0.42 * mirror, -0.02, 0.30), 0.075
        )
    g = empty("glove", par)
    blob(P, m, g, voxel=0.022, smooth=5)
    cyl(0.115, 0.09, m, g, loc=(0, 0, 0.02), bev=0.035)
    g.scale = (s, s, s)
    return g


def arm(par, side, elbow, hand, rot, kind, mt, mg, shoulder=None):
    sh = V(shoulder or (1.12 * side, 0, -0.15))
    tube([sh, sh + V((0.18 * side, 0, -0.03)), V(elbow), V(elbow) * 0.35 + V(hand) * 0.65, hand], 0.075, mt, par)
    g = glove(par, mg, kind, mirror=side, s=1.15)
    g.location = hand
    g.rotation_euler = rot
    return g


def circle(r, cx=0, cy=0, n=64, a0=0, a1=360, centre=False):
    pts = [
        (
            int((cx + r * math.cos(math.radians(a0 + (a1 - a0) * k / n))) * 10000),
            int((cy + r * math.sin(math.radians(a0 + (a1 - a0) * k / n))) * 10000),
        )
        for k in range(n + (1 if centre else 0))
    ]
    return pts + ([(int(cx * 10000), int(cy * 10000))] if centre else [])


def star(r1, r2, n=5):
    return [
        (
            int((r1 if i % 2 == 0 else r2) * math.cos(math.pi / 2 + i * math.pi / n) * 10000),
            int((r1 if i % 2 == 0 else r2) * math.sin(math.pi / 2 + i * math.pi / n) * 10000),
        )
        for i in range(2 * n)
    ]


def label(s, par, m, w, loc, rot=(R(90), 0, 0), font="ChironHeiHK", d=0.006, ysc=1.0):
    ps, pw, ph = polys(s, font, ysc=ysc)
    o = solid(ps, d, 0, m, res=0)
    k = w / pw
    o.scale = (k, k, 1)
    o.parent = par
    o.location = loc
    o.rotation_euler = rot
    return o
