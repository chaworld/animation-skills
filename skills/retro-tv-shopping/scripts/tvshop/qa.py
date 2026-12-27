"""Checks a person would otherwise have to do by eye and ear."""
import os
import re
import subprocess

import numpy as np

from .film import FPS, TICKER_Y, WORDS

SAFE = (30, 130, 1050, 1580)        # phone apps cover the very top, the bottom fifth and the right edge
RIGHT_RAIL = (950, 1180, 1080, 1580)  # like / comment / share buttons


def overlap(a, b):
    w, h = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
    return max(0, w) * max(0, h)


def layout(film, every=4):
    """words cut off, covered by the ticker or by phone buttons, or on top of each other"""
    from .paint import Painter
    p, found = Painter(film, 0.05), {}
    p.boxes = []
    for s in film.shots:
        for f in range(s["_from"], s["_from"] + s["_dur"], every):
            p.frame(f)
            boxes, t = list(p.boxes), f - s["_from"]
            shown = [(y, r, k) for k, (y, r) in enumerate(boxes) if t - y["_at"] >= 9 and (y["_out"] is None or t < y["_out"])]
            words = [(y, r, k) for y, r, k in shown if y["t"] in WORDS]
            say = lambda y: f"{y['t']} {(y.get('text') or y.get('title') or y.get('name') or '')!r}"
            for i, (y, r, k) in enumerate(words):
                area = max(1, (r[2] - r[0]) * (r[3] - r[1]))
                key = (s["id"], say(y))
                if r[0] < SAFE[0] - 25 or r[2] > SAFE[2] + 25 or r[1] < SAFE[1] - 20:
                    found.setdefault((*key, "runs off the frame or under the top bar"), t)
                if p.ticker_on(s) and r[3] > TICKER_Y + 6:
                    found.setdefault((*key, "is under the ticker"), t)
                elif r[3] > SAFE[3]:
                    found.setdefault((*key, "is too low: phone apps cover it"), t)
                if overlap(r, RIGHT_RAIL) > 0.25 * area and y["t"] != "ribbon":
                    found.setdefault((*key, "sits behind the like and share buttons"), t)
                for z, q, k2 in shown:
                    if k2 > k and z is not y and not (z.get("ok") or y.get("ok")) and overlap(r, q) > (0.10 if z["t"] in WORDS else 0.30) * area:
                        found.setdefault((*key, f"is covered by {say(z)}"), t)
    for (sid, what, why), t in found.items():
        print(f"  {sid} beat {t / film.beat:.1f}: {what} {why}")
    if not found:
        print("  layout: nothing cut off or covered")
    return len(found)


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
    for s, l in film.lines():
        a = s["_from"] + l["_from"]
        k, text = score(asr, x[max(0, int((a - 3) / FPS * 16000)):int((a + l["_dur"] + 4) / FPS * 16000)], 16000, l, cc)
        if k < 0.75:
            low += 1
            print(f"  hard to hear {l['id']}: {l['say']!r} was heard as {text!r} ({k:.2f})")
    print(f"  speech: {len(film.lines()) - low} of {len(film.lines())} lines understood in the finished mix")
    return low


def film_facts(film, path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,width,height,avg_frame_rate,duration", "-of", "csv=p=0", path], capture_output=True, text=True).stdout.split()
    print("  " + "  ".join(out) + f"  {os.path.getsize(path) / 1e6:.1f} MB")


def sheets(film, path):
    """contact sheets, two pictures per second, to look through"""
    n = -(-film.total // FPS * 2 // 24)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-vf", f"fps=2,scale=216:-1,tile=8x3", "-q:v", "3", os.path.join(film.out, "sheet_%02d.jpg")], check=True)
    print(f"  look at {film.out}/sheet_*.jpg ({n} sheets)")
