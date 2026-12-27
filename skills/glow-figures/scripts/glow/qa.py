"""Checks a person would otherwise have to do by eye and ear."""
import math
import os
import re
import subprocess

import numpy as np

from .film import FPS

SAFE = (30, 150, 1050, 1580)        # phone apps cover the very top and the bottom fifth


def overlap(a, b):
    w, h = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
    return max(0, w) * max(0, h)


def layout(film, step=0.2):
    """words cut off, under phone buttons, on top of each other or over a face"""
    from .scene import Painter
    p, found, need = Painter(film), {}, {}
    p.stage.begin = quick(p.stage)
    for s in p.scenes:
        t = s.a + 0.1
        while t < s.z:
            seen = s.paint(p.stage, t)
            words = [x for x in seen if x[0] in ("words", "bubble")]
            for i, (kind, name, r) in enumerate(words):
                say = lambda why: found.setdefault((s.s["id"], name, why), t - s.a)
                if r[0] < SAFE[0] - 12 or r[2] > SAFE[2] + 12 or r[1] < SAFE[1]:
                    say("runs off the picture or under the top bar")
                if r[3] > SAFE[3]:
                    say("is too low: phone apps cover it")
                area = max(1, (r[2] - r[0]) * (r[3] - r[1]))
                for _, other, q in words[i + 1:]:
                    if overlap(r, q) > 0.06 * min(area, max(1, (q[2] - q[0]) * (q[3] - q[1]))):
                        say(f"overlaps {other!r}")
                for k, who, q in seen:
                    if k == "face" and overlap(r, q) > 0.12 * (q[2] - q[0]) * (q[3] - q[1]):
                        say(f"covers the face of {who}")
                    if k in ("prop", "front") and kind == "words" and overlap(r, q) > 0.03 * area and not slides(s, who, t):
                        drop = (r[3] + 12 - q[1]) / s.camera(t).zoom
                        need.setdefault((s.s["id"], name, who), []).append((t - s.a, drop))
            still = math.dist(s.camera(t).screen(0, 0), s.camera(t + 0.1).screen(0, 0)) < 14 and abs(s.camera(t).zoom - s.camera(t + 0.1).zoom) < 0.02
            faces = [x for x in seen if x[0] == "face"]
            for k, who, q in seen if still else ():              # cut while the camera is on its way is fine
                if k == "front":
                    for _, name, f in faces:
                        if overlap(f, q) > 0.6 * (f[2] - f[0]) * (f[3] - f[1]):
                            found.setdefault((s.s["id"], who, f"hides the face of {name} (fine if that is the joke)"), t - s.a)
                if k in ("prop", "front") and 0.1 < visible(q) < 0.8 and not slides(s, who, t):
                    found.setdefault((s.s["id"], who, "is cut by the edge of the picture (fine if it is meant)"), t - s.a)
                if k == "face" and 0.1 < visible(q) < 0.75 and not any(w == who and "x" in e for e in moving(s, t) for w in [e["_who"]]):
                    found.setdefault((s.s["id"], who, "has its face cut by the edge of the picture"), t - s.a)
            t += step
    for (sid, name, who), v in need.items():                     # one message per pair, with the largest distance needed
        drop = max(d for _, d in v)
        found[sid, name, f"lies over the {who}; " + (f"lower its \"up\" by {drop:.0f}, make it smaller, or move one of them" if drop < 300 else "move one of them")] = v[0][0]
    for (sid, what, why), t in found.items():
        print(f"  {sid} at {t:.1f} s: {what!r} {why}")
    if not found:
        print("  layout: nothing cut off or covered")
    return len(found)


def slides(s, kind, t):
    """a prop that is falling in or swinging out right now does not count"""
    return any(p.item["t"] == kind and math.dist(p.place(t), p.place(t + 0.1)) > 25 for p in s.props)


def visible(q):
    return overlap(q, (0, 0, 1080, 1920)) / max(1, (q[2] - q[0]) * (q[3] - q[1]))


def moving(s, t):
    """figures that are walking in or out just now may be cut by the edge"""
    out = []
    for f in s.figures:
        if abs(f.speed(t)) > 60 or s.a + 0.4 > t:
            out.append({"x": 1, "_who": f.name})
    return out


def quick(stage):
    """a stage without background work: the layout check only needs positions"""
    whole = stage.begin
    return lambda t, cam, *a, **k: whole(t, cam, 540, 0, 0, 540, 0)


def flashes(path):
    """general-flash rule behind WCAG 2.3.1: at most three light/dark swings over a quarter of the picture in one second"""
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", path, "-vf", "scale=27:48,format=rgb24", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    v = np.frombuffer(raw, np.uint8).reshape(-1, 48, 27, 3) / 255
    lum = (np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4) * [0.2126, 0.7152, 0.0722]).sum(-1)
    lo, hi, way, up, down = lum[0].copy(), lum[0].copy(), np.zeros(lum.shape[1:]), [], []
    for x in lum[1:]:
        rise, fall = (x - lo >= 0.1) & (lo < 0.8) & (way != 1), (hi - x >= 0.1) & (x < 0.8) & (way != -1)
        way[rise], way[fall] = 1, -1
        hi = np.where(rise | (way == 1) & (x > hi), x, hi)
        lo = np.where(fall | (way == -1) & (x < lo), x, lo)
        lo, hi = np.where(way == 1, np.where(x < hi, lo, x), lo), np.where(way == -1, np.where(x > lo, hi, x), hi)
        up.append(rise.mean() > 0.25)
        down.append(fall.mean() > 0.25)
    up, down = np.array(up), np.array(down)
    worst = max(((min(up[i:i + FPS].sum(), down[i:i + FPS].sum()), i / FPS) for i in range(max(1, len(up) - FPS + 1))), default=(0, 0))
    print(f"  flashes: at most {worst[0]} in one second (at {worst[1]:.1f} s)" + ("" if worst[0] <= 3 else "  <- too many: spread out the hits"))
    return worst[0] > 3


def silence(path):
    """gaps in which a viewer thinks the sound is broken"""
    log = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", "silencedetect=noise=-44dB:d=0.6", "-f", "null", "-"], capture_output=True, text=True, errors="replace").stderr
    gaps = re.findall(r"silence_end: ([\d.]+) \| silence_duration: ([\d.]+)", log)
    for z, d in gaps:
        print(f"  almost silent for {float(d):.1f} s from {float(z) - float(d):.1f} s: meant? otherwise give the scene music or a sound")
    return len(gaps)


def loudness(path):
    log = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True, errors="replace").stderr
    i = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", log)[-1])
    peak = float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", log)[-1])
    print(f"  loudness {i:.1f} LUFS, peak {peak:.1f} dB" + ("" if -16.5 <= i <= -12.5 else "  <- phones expect about -14"))
    return not -16.5 <= i <= -12.5


def understood(film, path):
    """does a speech recogniser still understand every line with music and effects on top?"""
    from .voice import ASR, recogniser, score
    if not os.path.exists(ASR):
        print("  speech check skipped: no recogniser model")
        return 0
    import opencc
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", path, "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], capture_output=True, check=True).stdout
    x, cc, asr, low = np.frombuffer(raw, np.float32), opencc.OpenCC("tw2s"), recogniser(), 0
    for _, l in film.lines():
        k, text = score(asr, x[max(0, int((l["_a"] - 0.08) * 16000)):int((l["_z"] + 0.12) * 16000)], 16000, l, cc)
        if k < 0.75:
            low += 1
            print(f"  hard to hear {l['id']}: {l['say']!r} was heard as {text!r} ({k:.2f})")
    print(f"  speech: {len(film.lines()) - low} of {len(film.lines())} lines understood in the finished mix")
    return low


def film_facts(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,width,height,avg_frame_rate,duration", "-of", "csv=p=0", path], capture_output=True, text=True).stdout.split()
    print("  " + "  ".join(out) + f"  {os.path.getsize(path) / 1e6:.1f} MB")


def sheets(film, path):
    """contact sheets, two pictures per second, to look through"""
    n = math.ceil(film.total / FPS * 2 / 24)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-vf", "fps=2,scale=216:-1,tile=8x3", "-q:v", "3", os.path.join(film.out, "sheet_%02d.jpg")], check=True)
    print(f"  look at {film.out}/sheet_*.jpg ({n} sheets)")
