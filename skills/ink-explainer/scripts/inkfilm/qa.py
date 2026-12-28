"""Checks a person would otherwise have to do by eye and ear."""
import math
import os
import re
import subprocess

import numpy as np

from .film import FPS

SAFE = (24, 120, 1056, 1660)        # phone apps cover the very top and the bottom of the picture
STAGE = (440, 1350)                 # objects belong between the headline and the caption


def overlap(a, b):
    w, h = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
    return max(0, w) * max(0, h)


def area(r):
    return max(1, (r[2] - r[0]) * (r[3] - r[1]))


def layout(film, step=0.2):
    """words cut off, on top of each other or over a face; objects under the headline or behind the caption"""
    import skia

    from . import pen
    from .scene import Painter
    p, found, deep = Painter(film), {}, {}
    c = skia.Surface(1080, 1920).getCanvas()
    for s in p.scenes:
        inside, outside = set(), {}
        pen.NIGHTFALL[0], t = s.night, s.a + 0.6
        while t < s.z:
            pen.NOW[0] = t
            seen = s.paint(c, t) + s.paint_words(c, t)
            say = lambda name, why: found.setdefault((s.s["id"], name, why), t - s.a)
            read = [x for x in seen if x[0] in ("words", "bubble", "title", "caption", "note")]
            for i, (kind, name, r) in enumerate(read):
                if r[0] < SAFE[0] or r[2] > SAFE[2] or r[1] < SAFE[1] or r[3] > SAFE[3]:
                    say(name, "runs off the picture")
                for other_kind, other, q in read[i + 1:]:
                    if overlap(r, q) > 0.05 * min(area(r), area(q)):
                        say(name, f"overlaps {other!r}")
                for k, who, q in seen:
                    if k == "mark" and kind in ("title", "caption") and overlap(r, q) > 0.08 * area(q):
                        say(who, f"lies over {name!r}")
                    if k == "face" and kind != "title" and overlap(r, q) > 0.12 * area(q):
                        say(name, f"covers the face of {who}")
            far = lambda name, why, by: deep.setdefault((s.s["id"], name, why), []).append((by, t - s.a))
            order = {id(x): i for i, x in enumerate(seen)}
            boards = {p.item["t"] for p in s.props if p.item.get("text") or p.item.get("title")}
            for x in seen:
                for y in seen[order[id(x)] + 1:]:                # y was painted over x
                    over = overlap(x[2], y[2]) / area(x[2])
                    if x[0] in ("prop", "front") and x[1] in boards and y[0] in ("body", "front") and over > 0.12 and not moving(s, y[1], t):
                        say(y[1], f"covers part of the words on the {x[1]}")
                    if x[0] == "face" and y[0] == "body" and x[1] != y[1] and over > 0.3 and not moving(s, y[1], t):
                        say(y[1], f"stands in front of {x[1]}'s face")
                    if x[0] == "face" and y[0] == "held" and over > 0.35:
                        say(y[1], f"hides the face of {x[1]}")
            for k, who, q in seen:
                if k in ("prop", "front", "body"):
                    inside.add(who) if overlap(q, (0, 0, 1080, 1920)) > 0 else outside.setdefault(who, t - s.a)
                if k == "face" and q[1] < STAGE[0] and not moving(s, who, t):
                    far(who, "is under the headline; make the figure smaller or lower by", STAGE[0] - q[1])
                if k in ("prop", "front") and not moving(s, who, t):
                    if q[1] < STAGE[0] - 40 and q[3] > 0:
                        far(who, "reaches into the headline by", STAGE[0] - q[1])
                    if q[3] > STAGE[1] and q[1] < 1500:
                        far(who, "reaches into the caption by", q[3] - STAGE[1])
                    if 0.1 < overlap(q, (0, 0, 1080, 1920)) / area(q) < 0.85:
                        say(who, "is cut by the edge of the picture (fine if it is meant)")
                if k == "front":
                    for kk, name, f in seen:
                        if kk == "face" and overlap(f, q) > 0.5 * area(f):
                            say(who, f"hides the face of {name}")
            t += step
        for who in outside.keys() - inside:
            found[s.s["id"], who, "is outside the picture all the time"] = outside[who]
        for q, a, z in s.captions:
            n = sum(1 if ord(ch) > 0x2e7f else 0.5 for ch in q if ch.isalnum())
            if n > 17:
                found[s.s["id"], q, "is a long caption; cut it with | in \"sub\" or say it shorter"] = a - s.a
            if z - a < 0.5 and n > 3:
                found[s.s["id"], q, "is on screen for less than half a second"] = a - s.a
    for (sid, name, why), v in deep.items():                     # one message each, with the largest distance
        by, t = max(v)
        found[sid, name, f"{why} {by:.0f}"] = t
    for (sid, what, why), t in found.items():
        print(f"  {sid} at {t:.1f} s: {what!r} {why}")
    if not found:
        print("  layout: no problem the program can see. It knows boxes, not drawings: look at the pictures yourself")
    return len(found)


def moving(s, name, t):
    """something that is on its way in or out does not count"""
    if any(f.name == name and abs(f.speed(t)) > 60 for f in s.figures):
        return True
    return any(p.item["t"] == name and math.dist(p.place(t), p.place(t + 0.1)) > 12 for p in s.props)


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
