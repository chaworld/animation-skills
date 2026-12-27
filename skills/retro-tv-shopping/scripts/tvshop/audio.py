"""Sound effects are placed from the layers themselves, then everything is mixed with the narration in front."""
import json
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

    def add(self, x, frame, gain=1.0, pan=0.0):
        i = int(frame / FPS * SR)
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

    def static(self, d=0.42):
        return self.band(self.noise(d), 300, 9000) * (0.65 + 0.35 * np.sign(np.sin(2 * np.pi * 59 * time(d)))) * 0.5

    def buzzer(self, d=0.4):
        t = time(d)
        return np.tanh(3 * (np.sin(2 * np.pi * 155 * t) + np.sin(2 * np.pi * 207 * t))) * np.minimum(1, (d - t) * 20) * 0.4

    def crowd(self, d=2.0):
        """hundreds of random hand claps and a wash of voices"""
        out = np.zeros(int(d * SR))
        claps = [self.band(self.noise(0.03), 900 + 300 * i, 2600 + 500 * i) * np.exp(-time(0.03) * 130) for i in range(6)]
        for s in self.rng.uniform(0, d - 0.05, int(520 * d)):
            x, i = claps[self.rng.integers(6)] * self.rng.uniform(0.2, 1), int(s * SR)
            out[i:i + len(x)] += x
        t = time(d)
        e = np.minimum(1, t * 9) * np.minimum(1, (d - t) * 2.2)
        out *= e * 0.5
        for _ in range(26):
            f = self.rng.uniform(180, 420) * (1 + 0.1 * np.sin(np.pi * np.clip(t / d * 1.4, 0, 1)) + 0.01 * np.sin(2 * np.pi * self.rng.uniform(4, 7) * t))
            s = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.5
            out += (self.band(s, 500, 1100) + 0.6 * self.band(s, 1100, 2800)) * e * 0.035
        return out

    def cash(self):
        out = np.zeros(int(1.1 * SR))
        for s, x in ((0, self.click() * 1.5), (0.05, self.click() * 1.2), (0.12, self.ding(2637, 0.9)), (0.16, self.ding(3136, 0.9) * 0.8)):
            i = int(s * SR)
            out[i:i + len(x)] += x[:len(out) - i]
        return out

    def slide(self, a=1500, b=300, d=0.3):
        t = time(d)
        return np.sin(2 * np.pi * np.cumsum(a * (b / a) ** (t / d)) / SR) * np.sin(np.pi * t / d) ** 0.5 * 0.5

    def steps(self):
        t = time(0.07)
        return np.sin(2 * np.pi * (130 * t - 400 * t * t)) * np.exp(-t * 50)

    def clunk(self):
        x = np.sin(2 * np.pi * 190 * time(0.18)) * np.exp(-time(0.18) * 30)
        c = self.click() * 1.4
        x[:len(c)] += c
        return x

    def printer(self, d=0.3):
        return self.band(self.noise(d), 1800, 6500) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 27 * time(d)))) * 0.5

    def hum(self, d=2.0):
        t = time(d)
        return (np.sin(2 * np.pi * 60 * t) * 0.05 + np.sin(2 * np.pi * 120 * t) * 0.03) * np.minimum(1, (d - t) * 8)


NAMED = ("whoosh", "boom", "ding", "sparkle", "pop", "click", "tick", "static", "buzzer", "crowd", "cash", "slide", "steps", "clunk", "printer")


def time(d):
    return np.arange(int(d * SR)) / SR


def score_layers(film):
    fx = Sfx(film.total / FPS, film.seed)
    for s in film.shots:
        o = s["_from"]
        if s["look"] == "mono":
            fx.add(fx.hum(s["_dur"] / FPS), o)
        elif s.get("cut") != "none":
            fx.add(fx.whoosh(0.3), o - 5, 0.4)
        if s.get("cut_out") == "static":
            fx.add(fx.static(), o + s["_dur"] - 12, 0.7)
        if "_off" in s:
            fx.add(fx.clunk(), o + s["_off"] - 1, 1.6)
            fx.add(fx.slide(2600, 50, 0.35), o + s["_off"] + 1, 0.6)
        for x in s.get("sfx", []):
            if x["name"] not in NAMED:
                raise SystemExit(f"{s['id']}: unknown sound {x['name']!r}; choose from {', '.join(NAMED)}")
            fx.add(getattr(fx, x["name"])(), o + x["_at"], x.get("gain", 0.7))
        for n, y in enumerate(s["layers"]):
            if y.get("sound") is False:
                continue
            f, t = o + y["_at"], y["t"]
            pan = max(-0.8, min(0.8, (y.get("x", 540) - 540) / 600))
            if t == "headline":
                fx.add(fx.whoosh(0.22), f - 6, 0.5, pan)
                fx.add(fx.boom(1), f, 1.0, pan * 0.5)
                fx.add(fx.ding(1175 * 2 ** ((n % 5) * 2 / 12), 0.7), f, 0.25)
            elif t == "ribbon":
                fx.add(fx.whoosh(0.3), f, 0.6, -0.4)
            elif t in ("bubble", "strip", "text") and s["look"] != "mono":
                fx.add(fx.pop({"bubble": 520, "strip": 420, "text": 360}[t]), f, 0.6, pan)
            elif t == "seal":
                fx.add(fx.boom(0.5), f + 5, 0.7, pan)
                fx.add(fx.cash(), f + 5, 0.6, pan)
            elif t == "card":
                step = y.get("step", 0.5) * film.beat
                for i in range(len(y["rows"])):
                    k = f + 5 + i * step
                    fx.add(fx.printer() if y.get("kind") == "receipt" else fx.pop(440 + 60 * i), k, 0.5, pan)
            elif t == "confetti":
                fx.add(fx.crowd(2), f, 0.75)
                fx.add(fx.sparkle(), f, 0.5)
            elif t == "cross":
                fx.add(fx.buzzer(), f, 0.6)
            elif t == "streaks":
                fx.add(fx.whoosh(0.6, False), f, 0.4)
            elif t == "prop":
                e = y.get("enter", "cut")
                if e == "drop":
                    fx.add(fx.slide(), f - 8, 0.35, pan)
                    fx.add(fx.boom(0.6), f, 0.9, pan)
                elif e in ("left", "right", "up"):
                    fx.add(fx.whoosh(0.35), f, 0.6, pan)
                elif e == "pop":
                    fx.add(fx.pop(400), f, 0.8, pan)
                if y.get("move", "").startswith("walk"):
                    end = o + (y["_out"] if y["_out"] is not None else s["_dur"])
                    for k in range(f + 2, end, 6):
                        fx.add(fx.steps(), k, 0.4, pan)
                if y["name"] == "button" and y.get("play"):
                    fx.add(fx.clunk(), f + (y.get("wait", 0) + y["play"] * 0.6) * film.beat, 1.6)
            if "_strike" in y:
                fx.add(fx.whoosh(0.2), o + y["_strike"], 0.8)
            count = y.get("count") or (y.get("screen") or {}).get("count") if not isinstance(y.get("screen"), str) else y.get("count")
            if count:
                for k in range(0, int((*count, 4)[2] * film.beat), 4):
                    fx.add(fx.tick(2300 if k % 8 else 2700), f + k, 0.35, pan)
    return fx.buf


def mix(film):
    n = int(film.total / FPS * SR)
    mu, fx = music.play(film, film.total / FPS), score_layers(film)[:n]
    vo = np.zeros(n + SR * 3)
    for s, l in film.lines():
        x, _ = sf.read(os.path.join(film.build, "voice", l["id"] + ".wav"))
        i = int((s["_from"] + l["_from"]) / FPS * SR)
        vo[i:i + len(x)] += x * l.get("gain", 1)
    vo = vo[:n]
    room = np.exp(-time(0.25) * 22) * np.random.default_rng(3).standard_normal(int(0.25 * SR)) * 0.02
    room[0] = 1
    vo = fftconvolve(vo, room)[:n]
    # speech first: music and effects step back under every line, most of all between 700 and 4500 Hz where words live
    sp = np.clip(np.sqrt(np.convolve(vo ** 2, np.ones(2400) / 2400, "same")) / 0.035, 0, 1)
    sp = maximum_filter1d(sp, 2 * int(0.16 * SR) + 1)
    sp = np.clip(sosfiltfilt(butter(1, 7, "lp", fs=SR, output="sos"), sp), 0, 1)[:, None]
    mu = sosfiltfilt(butter(1, 60, "hp", fs=SR, output="sos"), mu, axis=0)
    loud = mu[np.abs(mu).max(1) > 1e-3]
    mu = mu / (np.sqrt((loud ** 2).mean()) if len(loud) else 1)
    mid = sosfiltfilt(butter(2, [900, 4200], "bp", fs=SR, output="sos"), mu, axis=0)
    fx_mid = sosfiltfilt(butter(2, [700, 4500], "bp", fs=SR, output="sos"), fx, axis=0)
    out = (mu - mid * 0.75 * sp) * (1 - 0.68 * sp) * 0.16 + (fx - fx_mid * 0.7 * sp) * (1 - 0.45 * sp) * 0.22 + vo[:, None] * 1.2
    last = film.shots[-1]
    if "_off" in last:
        out[int((last["_from"] + last["_off"] + 16) / FPS * SR):] = 0
    k = int(0.05 * SR)
    out[-k:] *= np.linspace(1, 0, k)[:, None]
    out = np.tanh(out * 1.15)
    out = out / np.abs(out).max() * 0.93
    sf.write(os.path.join(film.build, "mix.wav"), out, SR, subtype="PCM_16")
    json.dump({"seconds": n / SR}, open(os.path.join(film.build, "mix.json"), "w"))
    print(f"  {film.total / FPS:.1f} s mixed")
