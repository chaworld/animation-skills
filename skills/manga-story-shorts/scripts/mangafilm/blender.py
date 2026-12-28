"""The hidden 3D scene: Blender as a Python package. It delivers no picture, only flat information per pixel (colour, light, distance, direction, which object);
ink.py draws the picture from that."""
import math

import bpy
import numpy as np
import addon_utils                                               # bpy brings these two, so it comes first
from mathutils import Matrix, Vector

from .shapes import V, norm
from .strokes import rgb

SUN = [np.array((0, 0, -1), np.float32)]
_materials, _next = {}, [1]
FACE, FAR, GROUND, PLAIN = 50, 60, 890, 905                      # material numbers ink.py knows: soft shadow only; never shaded; no outline against the sky; neither line nor shadow


def reset(width, height, threads=1):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    addon_utils.enable("cycles")
    s = bpy.context.scene
    r, c, v = s.render, s.cycles, bpy.context.view_layer
    r.engine, r.resolution_x, r.resolution_y = "CYCLES", width, height
    r.threads_mode, r.threads, r.use_persistent_data = "FIXED", threads, True
    c.samples, c.use_denoising, c.use_adaptive_sampling = 1, False, False
    c.max_bounces = c.diffuse_bounces = 0
    c.transparent_max_bounces, c.pixel_filter_type, c.filter_width = 2, "BOX", 0.01
    v.use_pass_combined = False
    v.use_pass_diffuse_color = v.use_pass_diffuse_direct = v.use_pass_normal = v.use_pass_z = v.use_pass_object_index = v.use_pass_material_index = True
    im = r.image_settings
    im.media_type, im.file_format, im.color_depth, im.exr_codec = "MULTI_LAYER_IMAGE", "OPEN_EXR_MULTILAYER", "32", "NONE"
    cam = bpy.data.cameras.new("cam")
    o = bpy.data.objects.new("cam", cam)
    s.collection.objects.link(o)
    s.camera = o
    cam.clip_start, cam.clip_end, cam.sensor_fit, cam.sensor_height = 0.01, 300, "VERTICAL", 24
    sun = bpy.data.lights.new("sun", "SUN")
    sun.angle, sun.energy = 0, math.pi
    s.collection.objects.link(bpy.data.objects.new("sun", sun))
    _materials.clear()
    _next[0] = 1
    return s


def aim_sun(direction):
    SUN[0] = norm(direction).astype(np.float32)
    bpy.data.objects["sun"].rotation_euler = Vector(direction).to_track_quat("-Z", "Y").to_euler()


def render(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


class Cam:
    def __init__(self, pos, look, fov=40, roll=0):
        self.p, self.fov = V(*pos), fov
        self.f = norm(V(*look) - self.p)
        up = V(0, 0, 1) if abs(self.f[2]) < 0.999 else V(0, 1, 0)
        self.r = norm(np.cross(self.f, up))
        self.u = np.cross(self.r, self.f)
        if roll:
            q = np.radians(roll)
            self.r, self.u = self.r * np.cos(q) + self.u * np.sin(q), self.u * np.cos(q) - self.r * np.sin(q)

    def apply(self):
        o, m = bpy.data.objects["cam"], np.eye(4)
        m[:3, 0], m[:3, 1], m[:3, 2], m[:3, 3] = self.r, self.u, -self.f, self.p
        o.matrix_world = Matrix(m.tolist())
        o.data.lens = 12 / math.tan(math.radians(self.fov) / 2)

    def project(self, points, w, h):
        """3D points -> pixels, and how far away they are"""
        d = np.atleast_2d(points) - self.p
        z, k = d @ self.f, h / 2 / math.tan(math.radians(self.fov) / 2)
        far = np.maximum(z, 1e-3)
        return np.stack([w / 2 + (d @ self.r) / far * k, h / 2 - (d @ self.u) / far * k], 1), z


def mat(colour, a=None, b=None, idx=0):
    """flat colour; a and b replace it where the mesh carries the values fA, fB above zero (the patches of a cat)"""
    key = rgb(colour), a and rgb(a), b and rgb(b), idx
    if key in _materials:
        return _materials[key]
    m = bpy.data.materials.new(f"m{len(_materials)}")
    m.pass_index, nt = idx, m.node_tree
    nt.nodes.clear()
    out, d, prev = nt.nodes.new("ShaderNodeOutputMaterial"), nt.nodes.new("ShaderNodeBsdfDiffuse"), None
    nt.links.new(d.outputs[0], out.inputs[0])
    d.inputs[0].default_value = (*rgb(colour), 1)
    for name, c in (("fA", a), ("fB", b)):
        if c is None:
            continue
        at, gt, mix = nt.nodes.new("ShaderNodeAttribute"), nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMix")
        at.attribute_name, gt.operation, mix.data_type = name, "GREATER_THAN", "RGBA"
        gt.inputs[1].default_value = 0
        nt.links.new(at.outputs["Fac"], gt.inputs[0])
        nt.links.new(gt.outputs[0], mix.inputs[0])
        mix.inputs[6].default_value, mix.inputs[7].default_value = (*rgb(colour), 1), (*rgb(c), 1)
        if prev:
            nt.links.new(prev.outputs[2], mix.inputs[6])
        nt.links.new(mix.outputs[2], d.inputs[0])
        prev = mix
    _materials[key] = m
    return m


def fill(mesh, v, f, smooth, values=None):
    mesh.clear_geometry()
    v = np.asarray(v, np.float32)
    if isinstance(f, np.ndarray):
        loops, n = f.ravel().astype(np.int32), f.shape[1]
        start = np.arange(len(f), dtype=np.int32) * n
    else:
        loops = np.array([i for q in f for i in q], np.int32)
        start = np.cumsum([0] + [len(q) for q in f])[:-1].astype(np.int32)
    mesh.vertices.add(len(v))
    mesh.vertices.foreach_set("co", v.ravel())
    mesh.loops.add(len(loops))
    mesh.loops.foreach_set("vertex_index", loops)
    mesh.polygons.add(len(start))
    mesh.polygons.foreach_set("loop_start", start)
    mesh.update(calc_edges=True)
    mesh.polygons.foreach_set("use_smooth", np.full(len(start), smooth))
    for k, a in (values or {}).items():
        mesh.attributes.new(k, "FLOAT", "POINT").data.foreach_set("value", np.asarray(a, np.float32))
    mesh.update()


def obj(v, f, m, smooth=False, oid=None, name="o"):
    """a thing that never moves. Every object gets an ink line around it; give several the same oid (1-589) to draw them as one"""
    mesh = bpy.data.meshes.new(name)
    fill(mesh, v, f, smooth)
    mesh.materials.append(mat(m) if isinstance(m, (str, tuple)) else m)
    o = bpy.data.objects.new(name, mesh)
    if oid is None:
        oid = 1 + _next[0] % 589
        _next[0] += 1
    o.pass_index = oid
    bpy.context.scene.collection.objects.link(o)
    return o


class Moving:
    """meshes with names, replaced for every frame; what a frame does not mention is hidden"""

    def __init__(self):
        self.o, self.used = {}, set()

    def put(self, name, v, f, m, smooth=True, oid=None, values=None):
        m = mat(m) if isinstance(m, (str, tuple)) else m
        if name not in self.o:
            self.o[name] = obj(np.zeros((3, 3)), np.array([[0, 1, 2]]), m, smooth, oid if oid is not None else 1 + (300 + len(self.o)) % 589, name)
        o = self.o[name]
        fill(o.data, v, f, smooth, values)
        o.data.materials.clear()
        o.data.materials.append(m)
        self.used.add(name)

    def end(self):
        for k, o in self.o.items():
            o.hide_render = k not in self.used
        self.used = set()
