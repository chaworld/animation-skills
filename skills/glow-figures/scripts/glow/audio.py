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
    """every effect is synthesised; nothing is sampled or downloaded"""

    def __init__(self, seconds, seed):
        self.rng, self.buf = np.random.default_rng(seed), np.zeros((int((seconds + 4) * SR), 2))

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

    def whoosh(self, d=0.35, up=True):
        t, x, k = time(d), self.noise(d), 8
        out = np.zeros(len(x))
        for j in range(k):
            c = 400 * 2 ** (j * 0.55)
            out += self.band(x, c * 0.7, min(c * 1.5, 20000)) * np.exp(-((t / d * k - (j if up else k - 1 - j)) ** 2) / 3)
        return out / np.abs(out).max() * np.sin(np.pi * np.clip(t / d, 0, 1)) ** 0.7

    def boom(self, d=0.8):
        t = time(d)
        return np.tanh(2.2 * np.sin(2 * np.pi * (46 * t + 6.2 * (1 - np.exp(-t * 22)))) * np.exp(-t * 6)) + self.band(self.noise(d), 200, 5000) * np.exp(-t * 38) * 0.7

    def ding(self, f=1760, d=1.2):
        t = time(d)
        return sum(a * np.sin(2 * np.pi * f * m * t) * np.exp(-t * k) for m, a, k in ((1, 0.6, 3), (2.76, 0.3, 5), (5.4, 0.18, 9)))

    def sparkle(self):
        out = np.zeros(int(0.9 * SR))
        for i, m in enumerate((0, 4, 7, 12, 16, 19, 24)):
            x, s = self.ding(2093 * 2 ** (m / 12), 0.45) * 0.35, int(i * 0.035 * SR)
            out[s:s + len(x)] += x[:len(out) - s]
        return out

    def pop(self, f=520):
        t = time(0.12)
        return np.sin(2 * np.pi * (f * t + f * 3 * t * t)) * np.exp(-t * 32)

    def click(self):
        return self.band(self.noise(0.03), 1500, 7000) * np.exp(-time(0.03) * 160)

    def tick(self, f=2300):
        return (np.sin(2 * np.pi * f * time(0.05)) * 0.5 + self.band(self.noise(0.05), 2000, 9000) * 0.5) * np.exp(-time(0.05) * 120)

    def buzzer(self, d=0.4):
        t = time(d)
        return np.tanh(3 * (np.sin(2 * np.pi * 155 * t) + np.sin(2 * np.pi * 207 * t))) * np.minimum(1, (d - t) * 20) * 0.4

    def slide(self, a=1500, b=300, d=0.3):
        t = time(d)
        return np.sin(2 * np.pi * np.cumsum(a * (b / a) ** (t / d)) / SR) * np.sin(np.pi * t / d) ** 0.5 * 0.5

    def steps(self):
        t = time(0.07)
        return np.sin(2 * np.pi * (130 * t - 400 * t * t)) * np.exp(-t * 50)

    def torch(self):
        """a switch: press and release"""
        out = np.zeros(int(0.16 * SR))
        for at, g in ((0, 1.4), (0.045, 1.0)):
            x, i = self.click() * g, int(at * SR)
            out[i:i + len(x)] += x
        return out

    def paper(self, d=0.35):
        t = time(d)
        return self.band(self.noise(d), 1500, 9000) * np.abs(np.sin(2 * np.pi * 17 * t + 3 * np.sin(9 * t))) * np.sin(np.pi * t / d) * 0.6

    def creak(self, d=0.38):
        t = time(d)
        f = (260 + 90 * t / d) * (1 + 0.03 * self.rng.standard_normal(len(t)).cumsum() / 200)
        return self.band(np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)), 400, 2600) * np.sin(np.pi * t / d) * 0.25

    def alarm(self, d=0.9):
        t = time(d)
        f = 760 + 240 * np.sign(np.sin(2 * np.pi * 4.2 * t))
        return self.band(np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)), 300, 3800) * np.minimum(1, (d - t) * 8) * 0.35

    def hum(self, d=1.5):
        t = time(d)
        return (np.sin(2 * np.pi * 50 * t) * 0.6 + np.sin(2 * np.pi * 100 * t) * 0.4) * np.minimum(1, t * 3) * np.minimum(1, (d - t) * 3) * 0.12

    def rise(self):
        return self.slide(180, 760, 0.35)

    def fall(self):
        return self.slide(420, 180, 0.5)


NAMED = ("whoosh", "boom", "ding", "sparkle", "pop", "click", "tick", "buzzer", "slide", "steps", "torch", "paper", "creak", "alarm", "hum", "rise", "fall")


def time(d):
    return np.arange(int(d * SR)) / SR


def score_actions(film):
    """a sound for everything that visibly happens"""
    from .motion import Figure
    fx, last = Sfx(film.total / FPS, film.seed), film.scenes[-1]
    for n, s in enumerate(film.scenes):
        a, z = s["_a"], s["_z"]
        if n and s.get("in") != "dark":
            fx.add(fx.whoosh(0.42), a - 0.24, 0.8 if s.get("in") == "whip" else 0.35)
        if s.get("out") == "iris":
            fx.add(fx.whoosh(0.45, False), z - 1.3, 0.5)
            fx.add(fx.torch(), z - 0.42, 1.1)
        elif s.get("out") == "dark" and s is last:
            fx.add(fx.torch(), z - 0.50, 1.1)
        for x in s.get("sfx", []):
            if x.get("name") not in NAMED:
                raise SystemExit(f"{s['id']}: unknown sound {x.get('name')!r}; choose from {', '.join(NAMED)}")
            fx.add(getattr(fx, x["name"])(), x["_at"], x.get("gain", 0.7), max(-0.8, min(0.8, x.get("x", 0) / 500)))
        for e in s.get("alarm", []):
            if e.get("to", 1) > 0.5:
                fx.add(fx.alarm(0.7), e["_at"], 0.45)
                fx.add(fx.boom(0.7), e["_at"], 0.8)
        for l in s["lines"]:
            if l.get("hit"):
                fx.add(fx.whoosh(0.3), l["_a"] - 0.28, 0.5)
                fx.add(fx.boom(0.9), l["_a"], 0.9)
            elif l["who"] != "narrator" and l.get("bubble", l.get("show") is None) and l.get("show") is not False:
                fx.add(fx.pop(420), l["_a"] - 0.03, 0.5)
        for item in s["figures"]:
            f = Figure(film, s, item)
            pan = lambda t: max(-0.7, min(0.7, f.place(t)[0] / 500))
            arrival(fx, item, a, pan(item["_at"]), 0.8)
            for t, h, d in f.hops:
                fx.add(fx.pop(300), t, 0.35, pan(t))
                fx.add(fx.steps(), t + d, min(1.2, 0.35 + h / 160), pan(t + d))
            for t in f.shocks:
                fx.add(fx.rise(), t, 0.4, pan(t))
            for t in f.drops[:2]:
                fx.add(fx.slide(1200, 700, 0.10), t, 0.22, pan(t))
            for t, eyes in f.eyes[1:]:
                if eyes == "x":
                    fx.add(fx.buzzer(0.25), t, 0.3, pan(t))
                elif eyes == "ok":
                    fx.add(fx.sparkle(), t, 0.3, pan(t))
            on = f.tracks["torch"]
            level = on.start
            for t, v, *_ in on.keys:
                if (v > 0.3) != (level > 0.3):
                    fx.add(fx.torch(), t, 1.5, pan(t))
                    fx.add(fx.rise() if v > level else fx.fall(), t, 0.25, pan(t))
                level = v
            t, walked, was = a, 0.0, None                        # footsteps every 95 units of ground
            while t < z:
                x, up = f.place(t)
                if was is not None and up < 5:
                    walked += min(abs(x - was), 20)
                    if walked > 95:
                        walked = 0.0
                        fx.add(fx.steps(), t, 0.45, pan(t))
                was, t = x, t + 1 / FPS
        for p in s["props"]:
            if p.get("sound") is False:
                continue
            pan = max(-0.7, min(0.7, p.get("x", 0) / 500))
            arrival(fx, p, a, pan, 1.0)
            for e in p["do"]:
                actions(fx, p, e, pan)
            for e in (p.get("content") or {}).get("do", []):
                actions(fx, p["content"], e, pan)
        for x in s.get("notes", []):
            if x.get("sound") is not False:
                fx.add(fx.pop(360), x["_at"], 0.3)
    return fx.buf


def arrival(fx, item, a, pan, gain):
    t, how, kind = item["_at"], item.get("enter", "cut"), item.get("t")
    own = {"tick": lambda: fx.ding(2093, 0.8), "wrong": fx.buzzer, "burst": fx.sparkle, "letter": fx.paper, "coin": lambda: fx.ding(2637, 0.7)}.get(kind)
    if own and (t > a + 0.05 or how != "cut"):
        fx.add(own(), t, 0.5, pan)
    if how == "drop":
        fx.add(fx.whoosh(0.4, False), t - 0.05, 0.45 * gain, pan)
        fx.add(fx.boom(0.7), t + 0.30, 0.9 * gain, pan)
        if item.get("wires"):
            fx.add(fx.creak(), t + 0.5, 0.7, pan)
    elif how == "pop" and t > a - 0.01:
        fx.add(fx.pop(480), t, 0.6 * gain, pan)
    elif how in ("rise", "left", "right") and item.get("who") is None:
        fx.add(fx.whoosh(0.35), t, 0.45 * gain, pan)


def actions(fx, p, e, pan):
    """props change state: a tick rings, a cross buzzes, a switch clicks, a lid creaks"""
    t = e["_at"]
    for k, v in e.items():
        if isinstance(v, (int, float)) and v < 0.05 and k in ("check", "cross", "draw", "broken", "buzz", "on", "swing"):
            continue                                             # switched off again: nothing to hear
        if k in ("check", "done", "draw") and p["t"] != "wrong":
            fx.add(fx.ding(1760 * 2 ** (2 * (int(v) % 5 if isinstance(v, (int, float)) else 0) / 12)), t, 0.5, pan)
        elif k in ("cross", "draw", "broken"):
            fx.add(fx.buzzer(), t, 0.6, pan)
        elif k == "on":
            fx.add(fx.torch(), t, 1.2, pan)
        elif k == "open":
            fx.add(fx.creak() if v > 0.3 else fx.boom(0.4), t if v > 0.3 else t + e.get("for", 0.4) * 0.8, 0.8 if v > 0.3 else 0.5, pan)
        elif k in ("value", "values", "hour"):
            for i in range(int(e.get("for", 0.4) / 0.08)):
                fx.add(fx.tick(2300 if i % 2 else 2700), t + i * 0.08, 0.22, pan)
        elif k in ("text", "rows", "pages", "flip"):
            fx.add(fx.paper(0.25), t, 0.5, pan)
        elif k == "buzz":
            fx.add(fx.buzzer(0.35), t, 0.3, pan)
        elif k == "swing":
            fx.add(fx.creak(), t, 0.6, pan)


def mix(film):
    n = int(film.total / FPS * SR)
    mu, fx = music.play(film, film.total / FPS), score_actions(film)[:n]
    vo = np.zeros(n + SR * 3)
    for _, l in film.lines():
        x, _ = sf.read(os.path.join(film.build, "voice", l["id"] + ".wav"))
        i = int(l["_a"] * SR)
        vo[i:i + len(x)] += x * l.get("gain", 1)
    vo = vo[:n]
    room = np.exp(-time(0.25) * 22) * np.random.default_rng(3).standard_normal(int(0.25 * SR)) * 0.02
    room[0] = 1
    vo = fftconvolve(vo, room)[:n]
    # speech first: music and effects step back under every line, most of all between 700 and 4500 Hz where words live
    sp = np.clip(np.sqrt(np.convolve(vo ** 2, np.ones(2400) / 2400, "same")) / 0.035, 0, 1)
    sp = maximum_filter1d(sp, 2 * int(0.16 * SR) + 1)
    sp = np.clip(sosfiltfilt(butter(1, 7, "lp", fs=SR, output="sos"), sp), 0, 1)[:, None]
    mu = sosfiltfilt(butter(1, 40, "hp", fs=SR, output="sos"), mu, axis=0)
    loud = mu[np.abs(mu).max(1) > 1e-3]
    mu = mu / (np.sqrt((loud ** 2).mean()) if len(loud) else 1)
    mid = sosfiltfilt(butter(2, [900, 4200], "bp", fs=SR, output="sos"), mu, axis=0)
    fx_mid = sosfiltfilt(butter(2, [700, 4500], "bp", fs=SR, output="sos"), fx, axis=0)
    out = (mu - mid * 0.6 * sp) * (1 - 0.55 * sp) * 0.115 + (fx - fx_mid * 0.7 * sp) * (1 - 0.35 * sp) * 0.24 + vo[:, None] * 1.2
    air = sosfilt(butter(2, [90, 900], "bp", fs=SR, output="sos"), np.random.default_rng(5).standard_normal((len(out), 2)), axis=0)
    out += air / np.abs(air).max() * 0.012                       # the air of a quiet room, so a pause is a pause and not a dropout
    k = int(0.25 * SR)
    out[-k:] *= np.linspace(1, 0, k)[:, None]
    out = np.tanh(out * 1.15)
    out = out / np.abs(out).max() * 0.93
    sf.write(os.path.join(film.build, "mix.wav"), out, SR, subtype="PCM_16")
    print(f"  {film.total / FPS:.1f} s mixed")
