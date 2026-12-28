"""Sound effects are placed from what the figures and props do, then everything is mixed with the voices in front."""
import math
import os

import numpy as np
import soundfile as sf
from scipy.ndimage import maximum_filter1d
from scipy.signal import butter, fftconvolve, sosfilt, sosfiltfilt

from . import music
from .film import FPS

SR = 48000


class Sfx:
    """every effect is synthesised; nothing is sampled or downloaded. All of them are soft: this is somebody drawing at a desk"""

    def __init__(self, seconds, seed):
        self.rng, self.buf = np.random.default_rng(seed), np.zeros((int((seconds + 6) * SR), 2))

    def add(self, x, t, gain=1.0, pan=0.0):
        i = int(t * SR)
        if i < 0:
            x, i = x[-i:], 0
        x = np.asarray(x)[:len(self.buf) - i]
        self.buf[i:i + len(x)] += np.outer(x * gain, (math.sqrt(1 - pan), math.sqrt(1 + pan)))

    def noise(self, d):
        return self.rng.standard_normal(int(d * SR))

    def band(self, x, lo, hi):
        return sosfilt(butter(2, [lo, hi], "bp", fs=SR, output="sos"), x)

    def whoosh(self, d=0.5, up=True):
        t, x, k = time(d), self.noise(d), 8
        o = np.zeros(len(x))
        for j in range(k):
            c = 260 * 2 ** (j * 0.55)
            o += self.band(x, c * 0.7, min(c * 1.5, 20000)) * np.exp(-((t / d * k - (j if up else k - 1 - j)) ** 2) / 3)
        return o / np.abs(o).max() * np.sin(np.pi * np.clip(t / d, 0, 1)) ** 1.2

    def sheet(self, d=0.6):
        """a big sheet of paper is pulled up"""
        t = time(d)
        x = self.band(self.noise(d), 900, 7000) * (0.55 + 0.45 * np.abs(np.sin(2 * np.pi * 11 * t + 2 * np.sin(7 * t)))) * np.sin(np.pi * t / d) ** 1.3
        return x / np.abs(x).max()

    def rustle(self, d=0.22):
        t = time(d)
        x = self.band(self.noise(d), 1800, 9000) * np.exp(-((t - d * 0.35) / (d * 0.2)) ** 2)
        return x / np.abs(x).max()

    def thud(self, d=0.4, f=70):
        t = time(d)
        return np.sin(2 * np.pi * (f * t + 1.1 * (1 - np.exp(-t * 26)))) * np.exp(-t * 12) + self.band(self.noise(d), 200, 1800) * np.exp(-t * 70) * 0.4

    def pop(self, f=420):
        t = time(0.12)
        return np.sin(2 * np.pi * (f * t + f * 2.4 * t * t)) * np.exp(-t * 34)

    def bell(self, f=1318.5, d=1.8):
        t = time(d)
        return sum(a * np.sin(2 * np.pi * f * m * t) * np.exp(-t * k) for m, a, k in ((1, 0.55, 3.2), (2.0, 0.18, 4.6), (2.76, 0.20, 6), (5.4, 0.08, 11)))

    def tick(self, f=1500):
        t = time(0.05)
        return np.sin(2 * np.pi * f * t) * np.exp(-t * 160) + self.band(self.noise(0.05), 2000, 8000) * np.exp(-t * 240) * 0.6

    def step(self):
        t = time(0.09)
        return np.sin(2 * np.pi * (150 * t - 420 * t * t)) * np.exp(-t * 48)

    def scratch(self, d=0.8):
        """a pencil on paper"""
        t = time(d)
        x = self.band(self.noise(d), 2200, 7500) * (0.3 + 0.7 * np.clip(np.sin(2 * np.pi * 5.3 * t + 1.5 * np.sin(3.1 * t)), 0, 1)) * np.minimum(1, np.minimum(t * 20, (d - t) * 20))
        return x / np.abs(x).max() * 0.7

    def slide(self, a=260, b=620, d=0.35):
        t = time(d)
        return np.sin(2 * np.pi * np.cumsum(a * (b / a) ** (t / d)) / SR) * np.sin(np.pi * t / d) ** 0.8 * 0.5

    def fall(self):
        return self.slide(620, 240, 0.4)

    def birds(self):
        o = np.zeros(int(0.9 * SR))
        for a, f0, f1, d in ((0, 3300, 4300, 0.09), (0.13, 4200, 3500, 0.08), (0.30, 3400, 4600, 0.10), (0.46, 4400, 3700, 0.07)):
            x, i = self.slide(f0, f1, d), int(a * SR)
            o[i:i + len(x)] += x
        return o

    def crickets(self, d=4.5):
        t = time(d)
        return np.sin(2 * np.pi * 4300 * t) * np.clip(np.sin(2 * np.pi * 31 * t), 0, 1) * (np.sin(2 * np.pi * 1.25 * t) > 0.35) * np.sin(np.pi * t / d) ** 0.5 * 0.5

    def buzz(self, d=0.3):
        t = time(d)
        return np.sin(2 * np.pi * 150 * t + 1.6 * np.sin(2 * np.pi * 150 * t)) * np.minimum(1, (d - t) * 14) * np.minimum(1, t * 120) * 0.5


def time(d):
    return np.arange(int(d * SR)) / SR


def score_actions(film):
    """a soft sound for everything that visibly happens"""
    from .motion import Figure
    fx = Sfx(film.total / FPS, film.seed)
    for n, s in enumerate(film.scenes):
        a, z = s["_a"], s["_z"]
        side = lambda x: max(-0.7, min(0.7, x / 540))
        if n:
            how, turned = s.get("in", "auto"), bool(s.get("night")) != bool(film.scenes[n - 1].get("night"))
            if how == "tear" or how == "auto" and turned:
                fx.add(fx.sheet(), a - 0.16, 0.50)
            elif how != "cut":
                fx.add(fx.whoosh(0.5, n % 2 > 0), a - 0.14, 0.28, (-0.3, 0.3)[n % 2])
        for x in s.get("sfx", []):
            fx.add(getattr(fx, x["name"])(), x["_at"], x.get("gain", {"crickets": 0.08, "birds": 0.12}.get(x["name"], 0.4)), side(x.get("x", 0)))
        for item in s["figures"]:
            f = Figure(film, s, item)
            pan = lambda t: side(f.place(t)[0])
            arrival(fx, item, a, pan(item["_at"]))
            for t, h, d in f.hops:
                fx.add(fx.slide(260, 520, 0.2), t, 0.16, pan(t))
                fx.add(fx.thud(0.25, 95), t + d, min(0.6, 0.2 + h / 260), pan(t + d))
            for t in f.shocks:
                fx.add(fx.pop(260), t, 0.4, pan(t))
            for t, _ in f.badges[1:]:
                fx.add(fx.rustle(), t + 0.2, 0.4, pan(t))
                fx.add(fx.bell(1568), t + 0.35, 0.24, pan(t))
            for i, (t, pose, *_) in enumerate(f.poses):
                if pose == "write":
                    stop = min([f.poses[i + 1][0] if i + 1 < len(f.poses) else z, t + 2.5])
                    fx.add(fx.scratch(max(0.3, stop - t)), max(t, a + 0.1), 0.26, pan(t))
            t, walked, was = a, 0.0, None                        # footsteps every 100 units of ground
            while t < z:
                x, up = f.place(t)
                if was is not None and up < 5:
                    walked += min(abs(x - was), 20)
                    if walked > 100:
                        walked = 0.0
                        fx.add(fx.step(), t, 0.30, pan(t))
                was, t = x, t + 1 / FPS
        for p in s["props"]:
            if p.get("sound") is not False:
                arrival(fx, p, a, side(p.get("x", 0)))
                for q in (p, p.get("content") or {}):
                    for e in q.get("do", []):
                        actions(fx, q, e, side(p.get("x", 0)))
        for k, x in enumerate(s.get("labels", []) + s.get("bubbles", [])):
            if x["_at"] > a + 0.05:
                fx.add(fx.pop(380 + 40 * (k % 4)), x["_at"], 0.32, side(x.get("x", 0)))
    return fx.buf


def arrival(fx, item, a, pan):
    t, how, kind = item["_at"], item.get("enter", "cut"), item.get("t")
    late = t > a + 0.05
    if kind == "stamp":
        fx.add(fx.thud(0.3, 72), t + 0.12, 0.75, pan)
    elif kind == "burst":
        fx.add(fx.bell(1568), t, 0.22, pan)
    elif kind in ("card", "paper", "book") and (late or how != "cut"):
        fx.add(fx.rustle(), t, 0.40, pan)
    elif how == "drop":
        fx.add(fx.whoosh(0.4, False), t - 0.05, 0.22, pan)
        fx.add(fx.thud(0.35, 65), t + 0.30, 0.55, pan)
    elif how == "pop":
        fx.add(fx.pop(420), t, 0.38, pan)
    elif how in ("rise", "left", "right") and item.get("who") is None:
        fx.add(fx.rustle(0.3), t, 0.30, pan)


def actions(fx, p, e, pan):
    """props change state: writing scratches, a tick rings, a bell is a bell"""
    t, d = e["_at"], float(e.get("for", 0.4))
    for k, v in e.items():
        up = not isinstance(v, (int, float)) or v > 0.05
        if k == "write" and up:
            fx.add(fx.scratch(max(0.3, d)), t, 0.28, pan)
        elif k == "draw" and up:
            if p["t"] == "check":
                fx.add(fx.bell(1568), t + d * 0.6, 0.24, pan)
            elif p["t"] == "cross":
                fx.add(fx.buzz(), t, 0.40, pan)
            else:
                fx.add(fx.scratch(max(0.25, min(d, 1.2))), t, 0.22, pan)
        elif k == "ring" and up:
            for i in range(3):
                fx.add(fx.bell(1318.5, 2.2), t + i * 0.24, 0.42 - 0.11 * i, pan)
        elif k == "on":
            fx.add(fx.tick(1100), t, 0.45, pan)
        elif k == "open":
            fx.add(fx.slide(180, 260, 0.4) if up else fx.thud(0.25, 85), t if up else t + d * 0.8, 0.25 if up else 0.5, pan)
        elif k in ("hour", "value", "values"):
            for i in range(min(24, int(d / 0.12) + 1)):
                fx.add(fx.tick(1250 if i % 2 else 1000), t + i * 0.12, 0.20, pan)
        elif k == "count" and up:
            fx.add(fx.rustle(), t, 0.35, pan)
            fx.add(fx.thud(0.15, 110), t + d, 0.3, pan)
        elif k in ("text", "title"):
            fx.add(fx.rustle(), t, 0.4, pan)
        elif k in ("tilt", "swing"):
            fx.add(fx.slide(240, 170, 0.5), t, 0.22, pan)
        elif k in ("grow", "flower") and up:
            fx.add(fx.slide(300, 700, 0.5), t, 0.20, pan)


def mix(film):
    n = int(film.total / FPS * SR)
    mu, fx = music.play(film, film.total / FPS), score_actions(film)[:n]
    vo = np.zeros(n + SR * 3)
    for _, l in film.lines():
        x, _ = sf.read(os.path.join(film.build, "voice", l["id"] + ".wav"))
        i = int(l["_a"] * SR)
        vo[i:i + len(x)] += x * l.get("gain", 1)
    vo = vo[:n]
    room = np.exp(-time(0.5) * 11) * np.random.default_rng(3).standard_normal(int(0.5 * SR)) * 0.008
    room[0] = 1
    vo = fftconvolve(vo, room)[:n]
    # speech first: music and effects step back under every line, most of all between 700 and 4500 Hz where words live
    sp = np.clip(np.sqrt(np.convolve(vo ** 2, np.ones(2400) / 2400, "same")) / 0.035, 0, 1)
    sp = maximum_filter1d(sp, 2 * int(0.25 * SR) + 1)
    sp = np.clip(sosfiltfilt(butter(1, 3, "lp", fs=SR, output="sos"), sp), 0, 1)[:, None]
    mu = sosfiltfilt(butter(1, 40, "hp", fs=SR, output="sos"), mu, axis=0)
    loud = mu[np.abs(mu).max(1) > 1e-3]
    mu = mu / (np.sqrt((loud ** 2).mean()) if len(loud) else 1)
    mid = sosfiltfilt(butter(2, [900, 4200], "bp", fs=SR, output="sos"), mu, axis=0)
    fx_mid = sosfiltfilt(butter(2, [700, 4500], "bp", fs=SR, output="sos"), fx, axis=0)
    out = (mu - mid * 0.45 * sp) * (1 - 0.42 * sp) * 0.075 + (fx - fx_mid * 0.45 * sp) * (1 - 0.3 * sp) * 0.40 + vo[:, None] * 1.15
    air = sosfilt(butter(2, [90, 900], "bp", fs=SR, output="sos"), np.random.default_rng(5).standard_normal((len(out), 2)), axis=0)
    out += air / np.abs(air).max() * 0.012                       # the air of a quiet room, so a pause is a pause and not a dropout
    k = int(0.5 * SR)
    out[-k:] *= np.linspace(1, 0, k)[:, None]
    out = np.tanh(out * 1.15)
    out = out / np.abs(out).max() * 0.93
    sf.write(os.path.join(film.build, "mix.wav"), out, SR, subtype="PCM_16")
    print(f"  {film.total / FPS:.1f} s mixed")
