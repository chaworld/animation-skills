"""Draws the 3D shots: shots.py says who does what, Blender measures, ink.py draws. Several processes side by side; finished frames are kept, and a shot is
drawn again only when its own function or something it uses has changed."""
import ast
import glob
import hashlib
import importlib.util
import os
import shutil
import subprocess
import sys
import tempfile
import time
import traceback

from .story import FPS, H, W, stop, tell

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def module(folder):
    path = os.path.join(folder, "shots.py")
    if not os.path.exists(path):
        stop("some shots are drawn (\"draw\"), but there is no shots.py beside story.json")
    spec = importlib.util.spec_from_file_location("shots", path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    for n in ("CAST", "PLACES"):
        if not hasattr(m, n):
            raise SystemExit(f"shots.py needs {n}")
    return m


def stamp(story, s):
    """changes when the shot has to be drawn again"""
    with open(os.path.join(story.dir, "shots.py"), encoding="utf8") as f:
        src = f.read()
    others = {x["draw"] for x in story.shots if x.get("draw")} - {s["draw"]}
    keep = [ast.get_source_segment(src, n) or "" for n in ast.parse(src).body if not (isinstance(n, ast.FunctionDef) and n.name in others)]
    return hashlib.sha1("\n".join([*keep, s.get("place", ""), str(s["n"])]).encode()).hexdigest()[:12]


class Studio:
    """one process with one Blender scene"""

    def __init__(self, folder, threads=1):
        self.m, self.threads, self.place = module(folder), threads, None

    def set_up(self, place, size):
        from . import blender
        from .props import MARKS
        from .stage import Stage
        if self.place == (place, size):
            return
        if place not in self.m.PLACES:
            raise SystemExit(f"place {place!r} is not in PLACES of shots.py ({', '.join(self.m.PLACES)})")
        self.info = self.m.PLACES[place]
        blender.reset(*size, self.threads)
        MARKS.clear()
        self.info["build"]()
        blender.aim_sun(self.info.get("sun", (0.45, 0.7, -0.8)))
        self.fixed, self.stage, self.place = list(MARKS), Stage(self.m.CAST), (place, size)

    def frame(self, s, i, scale=1.0, out=None):
        from . import blender, ink
        self.set_up(s.get("place", "empty"), (round(W * scale), round(H * scale)))
        g = self.stage
        g.begin(i / FPS, s["n"] / FPS, i, s["id"])
        g.shade = self.info.get("shade", g.shade)
        fn = getattr(self.m, s["draw"], None)
        if fn is None:
            raise SystemExit(f"shots.py has no function {s['draw']}")
        fn(g)
        if g.cam is None:
            raise SystemExit(f"{s['draw']}: no camera; end the shot with s.camera(pos, look)")
        g.dyn.end()
        g.cam.apply()
        with tempfile.TemporaryDirectory(dir="/dev/shm" if os.path.isdir("/dev/shm") else None) as d:
            blender.render(os.path.join(d, "f.exr"))
            p = ink.read(os.path.join(d, "f.exr"))
            return ink.ink(p, i, g.cam, blender.SUN[0], out or (W, H), g.focus, g.line, self.info.get("paper", (0.955, 0.915, 0.815)), g.shade, self.fixed + g.marks)


def quiet():
    """Blender reports every saved file on the real standard output"""
    keep = os.dup(1)
    null = os.open(os.devnull, os.O_WRONLY)
    os.dup2(null, 1)
    return keep


def worker(folder, jobs):
    """jobs: shot:from:to;shot:from:to;... Frames that exist already are left alone"""
    import cv2
    import numba

    from .ink import save
    from .story import Story
    cv2.setNumThreads(1)
    numba.set_num_threads(1)
    out = os.fdopen(quiet(), "w")
    st, studio = Story(folder), Studio(folder)
    try:
        for job in jobs.split(";"):
            sid, a, b = job.split(":")
            s = next(s for s in st.shots if s["id"] == sid)
            for i in range(int(a), int(b)):
                path = os.path.join(st.build, "frames", sid, f"{i:05d}.png")
                if not os.path.exists(path):
                    save(path + ".tmp.png", studio.frame(s, i))
                    os.replace(path + ".tmp.png", path)
                print(sid, i, file=out, flush=True)
    except BaseException as e:
        print(f"shot {sid}, frame {i}: {e}" if isinstance(e, SystemExit) else traceback.format_exc(), file=sys.stderr, flush=True)
        os._exit(1)
    out.flush()
    os._exit(0)                                                  # Blender sometimes crashes while Python closes it; everything is on disk already


def smoother(folder, jobs):
    from .calm import calm
    from .story import Story
    st = Story(folder)
    for job in jobs.split(";"):
        sid, a, b = job.split(":")
        calm(sorted(glob.glob(os.path.join(glob.escape(os.path.join(st.build, "frames", sid)), "*.png"))), int(a), int(b), os.path.join(st.build, "calm", sid))
        print(sid, a, flush=True)


def crew(story, what, jobs, size):
    """runs `what` in several processes, each with its share of the jobs"""
    n = max(1, min(int(os.environ.get("MANGA_JOBS", os.cpu_count() or 2)), len(jobs)))
    share, total, began, done, shown = [[] for _ in range(n)], sum(b - a for _, a, b in jobs), time.time(), 0, 0
    for k, j in enumerate(jobs):                                 # neighbours stay together, so a process rarely has to change the place
        share[k * n // len(jobs)].append(j)
    procs = []
    for part in share:
        code = f"from mangafilm.draw import {what}; {what}({story.dir!r}, {';'.join(f'{s}:{a}:{b}' for s, a, b in part)!r})"
        procs.append(subprocess.Popen([sys.executable, "-c", code], env={**os.environ, "PYTHONPATH": HERE}, stdout=subprocess.PIPE, text=True))
    import threading
    count = [0]

    def listen(p):
        for _ in p.stdout:
            count[0] += size

    threads = [threading.Thread(target=listen, args=(p,), daemon=True) for p in procs]
    for t in threads:
        t.start()
    while any(p.poll() is None for p in procs):
        time.sleep(0.5)
        if any(p.poll() not in (None, 0) for p in procs):
            for p in procs:
                if p.poll() is None:
                    p.kill()
            raise SystemExit("a drawing process stopped; the reason is above")
        done = min(total, count[0])
        if done > total * 0.05 and time.time() - shown > 20:
            shown = time.time()
            tell(f"   {done}/{total} frames, about {(shown - began) / done * (total - done) / 60:.0f} min left")
    if any(p.returncode for p in procs):
        raise SystemExit("a drawing process stopped; the reason is above")


def movie(story, s):
    return os.path.join(story.build, "drawn", s["id"] + ".mp4")


def make(story, only=()):
    """draws what is missing or changed; returns the ids it drew"""
    todo = []
    for s in story.shots:
        if story.source(s, True)[0] != "draw" or (only and s["id"] not in only):
            continue
        mark, note, d = stamp(story, s), os.path.join(story.build, "drawn", s["id"] + ".stamp"), os.path.join(story.build, "frames", s["id"])
        if os.path.exists(note) and open(note).read() == mark and os.path.exists(movie(story, s)):
            continue
        begun = os.path.join(d, "stamp")
        if not (os.path.exists(begun) and open(begun).read() == mark):
            shutil.rmtree(d, ignore_errors=True)
            os.makedirs(d)
            with open(begun, "w") as f:
                f.write(mark)
        todo.append((s, mark))
    if not todo:
        return []
    os.makedirs(os.path.join(story.build, "drawn"), exist_ok=True)
    tell(f"  drawing {', '.join(s['id'] for s, _ in todo)}: {sum(s['n'] for s, _ in todo)} frames")
    crew(story, "worker", [(s["id"], a, min(a + 12, s["n"])) for s, _ in todo for a in range(0, s["n"], 12)], 1)
    tell("  calming the lines")
    for s, _ in todo:
        os.makedirs(os.path.join(story.build, "calm", s["id"]), exist_ok=True)
    crew(story, "smoother", [(s["id"], a, min(a + 24, s["n"])) for s, _ in todo for a in range(0, s["n"], 24)], 24)
    for s, mark in todo:
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(story.build, "calm", s["id"], "%05d.png"), "-vf",
                        "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "medium", "-crf", "12", movie(story, s)], check=True)
        with open(os.path.join(story.build, "drawn", s["id"] + ".stamp"), "w") as f:
            f.write(mark)
        shutil.rmtree(os.path.join(story.build, "calm", s["id"]))
        shutil.rmtree(os.path.join(story.build, "frames", s["id"]))
    return [s["id"] for s, _ in todo]


def looks(folder, items, scale):
    """worker for quick looks: items shot:frame, written as small pictures"""
    from .ink import save
    from .story import Story
    out = os.fdopen(quiet(), "w")
    st, studio = Story(folder), Studio(folder)
    try:
        for j in items.split(";"):
            sid, i = j.split(":")
            s = next(s for s in st.shots if s["id"] == sid)
            w, h = round(W * scale), round(H * scale)
            fine = 1 if scale == 1 else 2 if scale >= 0.3 else 1.5        # lines are at least a pixel wide: draw larger and shrink, or faces look harsh
            save(os.path.join(st.build, "look", f"{sid}_{int(i):05d}.png"), studio.frame(s, int(i), min(1, scale * fine), (w, h)))
            print(sid, file=out, flush=True)
    except BaseException as e:
        print(f"shot {sid}, frame {i}: {e}" if isinstance(e, SystemExit) else traceback.format_exc(), file=sys.stderr, flush=True)
        os._exit(1)
    os._exit(0)


def look(story, frames, scale, name, cols, keep=False):
    """frames: [(shot, frame)] -> one sheet of small pictures; keep: single pictures in full size, as first images for a video model"""
    from PIL import Image, ImageDraw
    d = os.path.join(story.build, "look")
    shutil.rmtree(d, ignore_errors=True)
    os.makedirs(d)
    n = max(1, min(len(frames), int(os.environ.get("MANGA_JOBS", os.cpu_count() or 2))))
    procs = []
    for k in range(n):
        part = ";".join(f"{s['id']}:{i}" for s, i in frames[len(frames) * k // n:len(frames) * (k + 1) // n])
        procs.append(subprocess.Popen([sys.executable, "-c", f"from mangafilm.draw import looks; looks({story.dir!r}, {part!r}, {scale})"], env={**os.environ, "PYTHONPATH": HERE}, stdout=subprocess.DEVNULL))
    if any([p.wait() for p in procs]):
        raise SystemExit("could not draw; the reason is above")
    if keep:
        os.makedirs(os.path.join(story.dir, "stills"), exist_ok=True)
        for s, i in frames:
            dest = os.path.join(story.dir, "stills", f"{s['id']}_{i:03d}.png")
            os.replace(os.path.join(d, f"{s['id']}_{i:05d}.png"), dest)
            tell(f"  {dest}")
        return
    w, h = round(W * scale), round(H * scale)
    cols = min(cols, len(frames))
    sheet = Image.new("RGB", (cols * (w + 6), -(-len(frames) // cols) * (h + 6)), "#444")
    for k, (s, i) in enumerate(frames):
        im = Image.open(os.path.join(d, f"{s['id']}_{i:05d}.png"))
        label, p = f"{s['id']}+{i / FPS:.2f}", ImageDraw.Draw(im)
        p.rectangle([0, 0, 10 + 7 * len(label), 16], fill="black")
        p.text((4, 2), label, fill="white")
        sheet.paste(im, (k % cols * (w + 6) + 3, k // cols * (h + 6) + 3))
    dest = os.path.join(story.out, name)
    sheet.save(dest, quality=88)
    tell(f"  {dest}")
