"""Sounds made from noise and sine waves, laid on the exact moment of the picture; the clips' own sound only where story.json lets it in; then one mix."""
import math
import os
import subprocess

import numpy as np
import soundfile as sf

from . import music
from .story import FPS, stop

SR = 48000
rng = np.random.default_rng(1)
time = lambda d: np.arange(int(d * SR)) / SR


def band(x, lo, hi):
    f = np.fft.rfftfreq(len(x), 1 / SR)
    g = 1 / np.sqrt(1 + (f / hi) ** 6)
    if lo:
        g = g * (f / lo) ** 3 / np.sqrt(1 + (f / lo) ** 6)
    return np.fft.irfft(np.fft.rfft(x) * g, len(x))


def noise(d, lo, hi, dec=None, att=0.002):
    t = time(d)
    a = band(rng.normal(size=len(t) + SR // 10), lo, hi)[:len(t)]
    return a / (np.abs(a).max() + 1e-9) * np.minimum(t / att, 1) * (np.exp(-t / dec) if dec else 1) * np.minimum((d - t) / 0.01, 1)


def tone(d, f, dec, att=0.002):
    t = time(d)
    return np.sin(2 * np.pi * np.cumsum(np.broadcast_to(f(t) if callable(f) else f, len(t))) / SR) * np.exp(-t / dec) * np.minimum(t / att, 1)


def line_up(parts, d):
    out = np.zeros(int(d * SR))
    for at, x in parts:
        i = int(at * SR)
        x = x[:len(out) - i]
        out[i:i + len(x)] += x
    return out


def creak(d, f0, f1):
    t = time(d)
    ph = np.cumsum(f0 + (f1 - f0) * (t / d) + 14 * np.sin(t * 23)) / SR
    return band((ph % 1 < 0.12).astype(float) - 0.12, 300, 2600) * np.sin(np.pi * t / d) ** 0.6


thump = lambda f=95: tone(0.18, lambda t: f * (1 + 0.8 * np.exp(-t * 60)), 0.04) * 0.8 + noise(0.18, 80, 900, 0.02) * 0.5
wood = lambda f=240: tone(0.2, f, 0.03) * 0.7 + tone(0.2, f * 2.3, 0.018) * 0.4 + noise(0.2, 300, 3000, 0.012) * 0.5
KIT = {
    "step": (lambda: noise(0.12, 200, 1600, 0.022) * 0.8 + tone(0.12, 120, 0.03) * 0.5, 0.30), "wet_step": (lambda: noise(0.16, 500, 5200, 0.035) * 0.8 + tone(0.16, 110, 0.03) * 0.5, 0.30),
    "paw": (lambda: thump(150), 0.14), "thump": (thump, 0.42), "heavy": (lambda: thump(56), 0.60), "cloth": (lambda: noise(0.3, 500, 5000, 0.12, 0.03), 0.20),
    "knock": (lambda: line_up([(k, wood(190)) for k in (0, 0.28, 0.56)], 0.9), 0.60), "tap": (lambda: wood(900), 0.30), "click": (lambda: wood(1500), 0.22),
    "door": (lambda: line_up([(0, wood(700)), (0.08, creak(0.8, 70, 130) * 0.8)], 1.0), 0.34), "door_shut": (lambda: line_up([(0, creak(0.35, 130, 80) * 0.4), (0.33, wood(150)), (0.33, thump(80))], 0.8), 0.50),
    "creak": (lambda: creak(0.6, 60, 90), 0.14), "rattle": (lambda: line_up([(i * 0.035, tone(0.09, rng.uniform(1500, 2900), 0.012) * rng.uniform(0.3, 1)) for i in range(8)], 0.5), 0.16),
    "breath": (lambda: noise(0.9, 300, 2200, 0.4, 0.3), 0.09), "gasp": (lambda: noise(0.35, 700, 4200, 0.12, 0.14), 0.16), "whoosh": (lambda: noise(0.5, 300, 2600, 0.2, 0.18), 0.26),
    "umbrella": (lambda: line_up([(0, noise(0.22, 200, 2600, 0.08, 0.05)), (0.17, wood(260)), (0.19, noise(0.2, 400, 5000, 0.05))], 0.5), 0.45), "splash": (lambda: noise(0.35, 700, 7000, 0.09, 0.006), 0.22),
    "bell": (lambda: sum(a * tone(1.6, 1318 * m, d) for m, a, d in ((1, 0.5, 0.35), (2, 0.2, 0.22), (2.76, 0.2, 0.16))), 0.22), "chime": (lambda: line_up([(0, tone(0.9, 1318, 0.3)), (0.32, tone(1.2, 1046, 0.4))], 1.6), 0.20),
    "bird": (lambda: (lambda f: line_up([(i * 0.11, tone(0.09, lambda t, i=i: f * (1 + 0.25 * np.sin(t * 70 + i)), 0.05, 0.01)) for i in range(int(rng.integers(2, 5)))], 0.7))(rng.uniform(2600, 3800)), 0.05),
    "tick": (lambda: tone(0.05, 2600, 0.008), 0.08), "paper": (lambda: noise(0.25, 1800, 9000, 0.09, 0.05), 0.16), "drip": (lambda: tone(0.12, lambda t: 700 + 2400 * t, 0.03), 0.16),
}
BEDS = {"room": (60, 500, 0.010), "outside": (80, 900, 0.016), "corridor": (60, 600, 0.011), "wind": (120, 700, 0.026), "rain": (900, 9000, 0.022), "rain_roof": (300, 2600, 0.030), "sea": (60, 900, 0.030), "traffic": (40, 260, 0.040)}


def layer(story):
    out = np.zeros((int(story.sec * SR) + SR * 3, 2))

    def put(t, x, gain, pan=0.0):
        i = max(0, int(t * SR))
        x = x[:max(0, len(out) - i)] * gain * 1.2
        out[i:i + len(x)] += np.outer(x, (math.cos((pan + 1) * math.pi / 4), math.sin((pan + 1) * math.pi / 4)))

    for b in story.lists["ambience"]:
        if b.get("s") not in BEDS:
            stop(f"ambience {b.get('s')!r}; I know {', '.join(BEDS)}")
        lo, hi, g = BEDS[b["s"]]
        t = time(b["_z"] - b["_a"])
        for pan in (-0.7, 0.7):
            x = band(rng.normal(size=len(t)), lo, hi)
            x = x / x.std() * np.minimum(np.minimum(t, t[-1] - t) / 0.3, 1) * (1 + 0.45 * np.sin(t * 0.8 + pan) if b["s"] in ("wind", "sea") else 1)
            put(b["_a"], x, g * b.get("gain", 1), pan)
        if b["s"].startswith("rain"):                            # single drops make it rain and not hiss
            for _ in range(int((b["_z"] - b["_a"]) * 26)):
                put(rng.uniform(b["_a"], b["_z"] - 0.1), noise(0.03, 1200, 8000, 0.004), rng.uniform(0.01, 0.07) * b.get("gain", 1), rng.uniform(-1, 1))
    for e in story.lists["sfx"]:
        if e.get("s") not in KIT:
            stop(f"sfx {e.get('s')!r}; I know {', '.join(KIT)}")
        make, g = KIT[e["s"]]
        put(e["_a"], make(), g * e.get("gain", 1), e.get("pan", 0))
    return out[:int(story.sec * SR)]


def mix(story):
    global rng
    rng = np.random.default_rng(story.seed)
    n = int(story.sec * SR)
    mu, own, vo = music.play(story), np.zeros((n, 2)), np.zeros((n, 2))
    fx = layer(story)

    def pcm(path, *cut):
        raw = subprocess.run(["ffmpeg", "-loglevel", "error", *cut, "-i", path, "-vn", "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
        return np.frombuffer(raw, np.float32).reshape(-1, 2).astype(float)

    for s in story.shots:                                        # the sound a video model made: silent unless "native" gives a level in dB
        kind, path = story.source(s)
        if kind == "clip" and s.get("native") is not None:
            x = pcm(path, "-ss", str(s.get("in", 0)), "-t", str(s["n"] / FPS))
            if len(x) > SR // 10:
                x = np.stack([band(c, 60, 18000) for c in x.T], 1) * 10 ** (s["native"] / 20)
                k = int(0.05 * SR)
                x[:k] *= np.linspace(0, 1, k)[:, None]
                x[-k:] *= np.linspace(1, 0, k)[:, None]
                i = int(s["a"] / FPS * SR)
                x = x[:n - i]
                own[i:i + len(x)] += x
    for v in story.lists["voice"]:
        path = os.path.join(story.dir, v.get("file", ""))
        if not os.path.isfile(path):
            stop(f"voice file {v.get('file')!r} is not there")
        x, i = pcm(path) * v.get("gain", 1), int(v["_a"] * SR)
        x = x / (np.abs(x).max() + 1e-9) * 0.7 * v.get("gain", 1)
        x = x[:max(0, n - i)]
        vo[i:i + len(x)] += x
    talk = np.abs(vo).max(1)
    duck = np.convolve(np.convolve(talk, np.ones(4800) / 4800, "same") > 0.01, np.ones(9601) / 9601, "same")[:, None] if talk.any() else 0
    loud = mu[np.abs(mu).max(1) > 1e-3]
    mu = mu / (np.sqrt((loud ** 2).mean()) if len(loud) else 1) * 0.085
    out = mu * (1 - 0.5 * duck) + (fx + own) * (1 - 0.35 * duck) + vo
    out += np.stack([band(rng.normal(size=n), 80, 700) for _ in range(2)], 1) * 0.0012      # the air of a place, so a pause is a pause and not a dropout
    k = int(min(0.8, story.sec / 4) * SR)
    out[-k:] *= np.linspace(1, 0, k)[:, None]
    out = np.tanh(out * 1.1)
    path = os.path.join(story.build, "mix.wav")
    sf.write(path, out / max(1e-6, np.abs(out).max()) * 0.93, SR, subtype="PCM_16")
    return path
