"""Render sprites:  python -m tvshop.blender.jobs <film folder> <list.json>
Writes <film>/build/sprites/<id>/NN.webp and meta.json. An id is a hash of what is drawn, so finished ones are kept."""

import importlib.util
import json
import math
import os
import sys
import tempfile
import time
import traceback

from PIL import Image

from . import kit, props
from .kit import R, bpy, camera, env, light, render, reset, text

SAMPLES = int(os.environ.get("TVSHOP_SAMPLES", "5"))
SCALE = float(os.environ.get("TVSHOP_SCALE", "0.88"))


def studio(s):
    m = env(0.55)
    light((-4, -6, 5), 650, 3, (1, 0.95, 0.88))
    light((5, -3, 2), 260, 3, (0.75, 0.85, 1))
    light((3, 5, 4), 700, 2.5, (1, 0.75, 0.55))
    light((-4, 4, 3), 450, 2.5, (0.6, 0.7, 1))
    return m


class Writer:
    def __init__(self, folder, sid):
        self.dir, self.meta = os.path.join(folder, sid), []
        self.tmp = os.path.join(tempfile.gettempdir(), f"tvshop_{os.getpid()}.png")
        os.makedirs(self.dir, exist_ok=True)

    def shot(self, corners=None, front=True):
        render(self.tmp)
        im = Image.open(self.tmp)
        im.save(os.path.join(self.dir, f"{len(self.meta):02d}.webp"), quality=90, method=4)
        self.meta.append({"size": im.size, "bbox": im.getbbox(), "corners": corners, "front": front})

    def done(self):
        json.dump(self.meta, open(os.path.join(self.dir, "meta.json"), "w"))
        if os.path.exists(self.tmp):
            os.unlink(self.tmp)


def overshoot(t, s=1.4):
    t -= 1
    return t * t * ((s + 1) * t + s) + 1


def headline(out, job):
    """metal type swings in for the first frames, then keeps turning a little while light runs across it"""
    word, style = job["text"], job["style"]
    font = {"han": "ChironHeiHK", "round": "Baloo2"}[job.get("font", "han")]
    if job.get("spin"):
        n, k = 22, 10
        reset(int(560 * SCALE), int(640 * SCALE), SAMPLES)
        m = env(0.8)
        p = text(word, style, width=3.1, font=font, depth=0.17, ysc=1.32, o1=0.055, o2=0.055)
        camera(11, -0.7, 78)
    else:
        n, k, w = 16, 8, int(980 * SCALE)
        s = reset(w, 100, SAMPLES)
        m = env(0.8)
        p = text(word, style, width=4.0, ysc=1.22 if len(word) <= 3 else 1.36 if len(word) == 4 else 1.5, font=font)
        h = s.render.resolution_y = int(w * (p["h"] + 0.75) / 4.75)
        camera(12, -0.8, lens=36 * 12 / 4.75 if w >= h else 90)
    light((-3, -5, 4), 260)
    light((4, -3, -2), 80, color=(1, 0.6, 0.4))
    for i in range(n):
        if i < k:
            u = i / (k - 1)
            yaw, pitch = (1 - overshoot(u)) * (-200 if job.get("spin") else 62), (1 - overshoot(u)) * -18
        else:
            yaw, pitch = 11 * math.sin((i - k + 1) / (n - k) * math.pi / 2), 0
        p.rotation_euler = (R(pitch), 0, R(yaw))
        m.inputs["Rotation"].default_value = (0, 0, R(-50 + 150 * i / (n - 1)))
        out.shot()


def on_screen(points):
    from bpy_extras.object_utils import world_to_camera_view

    s = bpy.context.scene
    q = [world_to_camera_view(s, s.camera, p) for p in points]
    return [[round(a.x * s.render.resolution_x, 2), round((1 - a.y) * s.render.resolution_y, 2)] for a in q]


def facing(points):
    n = (points[3] - points[0]).cross(points[1] - points[0])
    return n.dot(bpy.context.scene.camera.location - points[0]) > 0


def filmed(out, job):
    if job["name"] not in props.PROPS:
        raise SystemExit(f"unknown prop {job['name']!r}; available: {', '.join(sorted(props.PROPS))}")
    p, args = props.PROPS[job["name"]], job.get("args", {})
    n = p["frames"]

    def scene(u=None):
        reset(int(p["size"][0] * SCALE), int(p["size"][1] * SCALE), SAMPLES)
        studio(None)
        camera(p["dist"], p["z"], p["lens"], target=(0, 0, p["ty"]))
        return p["fn"](**args) if u is None else p["fn"](u=u, **args)

    root = None if p["mode"] == "play" else scene()
    for i in range(n):
        if p["mode"] == "play":
            root = scene(i / max(1, n - 1))
        elif p["mode"] == "sway":
            c = -math.cos(math.pi * i / max(1, n - 1))
            root.rotation_euler = (0, R(p["tilt"] * c), R(p["base"] + p["amp"] * c))
        w = p["window"](root) if p["window"] else None
        out.shot(on_screen(w) if w else None, facing(w) if w else True)


def load_film_props(folder):
    path = os.path.join(folder, "props.py")
    if os.path.exists(path):
        spec = importlib.util.spec_from_file_location("film_props", path)
        spec.loader.exec_module(importlib.util.module_from_spec(spec))


def main():
    folder, jobs = sys.argv[1], json.load(open(sys.argv[2], encoding="utf8"))
    kit.FONTS = os.path.join(folder, "build", "fonts")
    load_film_props(folder)
    failed = []
    for sid, job in jobs.items():
        t = time.time()
        out = Writer(os.path.join(folder, "build", "sprites"), sid)
        try:
            headline(out, job) if "text" in job else filmed(out, job)
        except Exception:                                       # say which one, and finish the others
            failed.append(job.get("text") or job["name"])
            traceback.print_exc()
            continue
        out.done()
        print(f"SPRITE {job.get('text') or job['name']} {time.time() - t:.0f}s", flush=True)
    if failed:
        raise SystemExit("could not render: " + ", ".join(failed))


if __name__ == "__main__":
    main()
