"""A quiet original score for every film: broken piano chords, a double bass, a tune that comes back on other instruments. Chords and tune come from the
film's seed; every scene's "music" word picks the arrangement, and the bars run on through the cuts. FluidSynth plays it with a General MIDI sound font;
without FluidSynth a small built-in synthesiser does."""
import os
import random
import shutil
import subprocess

import numpy as np

SR = 48000
PIANO, KEYS, BASS, PLUCK, PAD, BELLS, STRINGS, REED, HARP, SHAKER = range(10)
# channel: (General MIDI program, volume, pan)
BAND = {PIANO: (0, 100, 58), KEYS: (4, 78, 74), BASS: (32, 92, 64), PLUCK: (45, 84, 84), PAD: (89, 78, 64), BELLS: (8, 86, 88), STRINGS: (48, 70, 52),
        REED: (71, 70, 44), HARP: (46, 80, 40), SHAKER: (0, 70, 70)}
CHORD = {"C": (36, (55, 60, 64, 67, 74)), "Am": (33, (57, 60, 64, 67, 72)), "F": (29, (57, 60, 64, 65, 72)), "G": (31, (55, 59, 62, 67, 74)),
         "Em": (28, (55, 59, 64, 67, 71)), "Dm": (38, (57, 60, 62, 65, 69)), "E7": (28, (56, 59, 62, 64, 71))}
LIGHT = ("C Am F G C Em F G", "C Em F G Am F Dm G", "F G Em Am F G C C", "C G Am Em F C Dm G")
DARK = ("Am F C G Am F Dm G", "Am Em F C Dm Am F G", "F C G Am F C Dm E7")
WORRY = ("Am Dm F E7", "Am F Dm E7", "Dm Am E7 Am")
RHYTHM = (((0, .9), (1, .9), (2, 1.8)), ((0, 1.4), (1.5, .4), (2, 1.8)), ((.5, .4), (1, .9), (2, 1.8)), ((0, 1.9), (2, .9), (3, .9)))
SCALE = (0, 2, 4, 7, 9)                                          # five notes that never clash with the chords


class Score:
    def __init__(self, film, seconds):
        self.film, r = film, random.Random(film.seed)
        self.bars = max(4, round((seconds - 1.2) * (72 + film.seed % 13) / 240))
        self.bar = (seconds - 1.2) / self.bars                   # the last chord always has 1.2 seconds to ring
        self.beat, self.ev, self.rng = self.bar / 4, [], np.random.default_rng(film.seed)
        self.light, self.dark, self.worry = r.choice(LIGHT).split(), r.choice(DARK).split(), r.choice(WORRY).split()
        self.tune = [self._phrase(r) for _ in range(2)]

    @staticmethod
    def _phrase(r):
        """four bars: idea, answer, idea a little changed, one long note"""
        a, b, last, out = r.choice(RHYTHM), r.choice(RHYTHM), r.choice((74, 76, 79)), []
        for shape in (a, b, a, ((0, 2.6),)):
            bar = []
            for t, d in shape:
                last = min((p for p in range(71, 87) if p % 12 in SCALE and p != last), key=lambda p, g=last + r.choice((-5, -3, -2, 2, 3, 5)): abs(p - g))
                bar.append((t, last, d))
            out.append(bar)
        return out

    def n(self, ch, beat, notes, length, vel=60):
        for p in notes if isinstance(notes, (list, tuple)) else [notes]:
            j = self.rng.normal(0, .006) if beat > .1 else 0     # no machine plays exactly on the beat
            self.ev.append((max(0, beat + j), max(.05, length), ch, int(p), int(max(1, min(127, vel * self.rng.uniform(.93, 1.05))))))

    def compose(self):
        scenes = self.film.scenes
        for i in range(self.bars):
            s = next(s for s in reversed(scenes) if s["_a"] <= i * self.bar + .4)
            kind, b, end = s["music"], i * 4, i == self.bars - 1
            if kind == "none" and not end:
                continue
            loop = {"worry": self.worry, "night": self.dark, "quiet": self.light}.get(kind, self.light)
            name = {self.bars - 1: "C", self.bars - 2: "G", self.bars - 3: "F"}.get(i, loop[i % len(loop)])
            root, c = CHORD[name]
            if end:
                self.n(PIANO, b, (36, 43, 60, 64, 67), 4, 56)
                self.n(BELLS, b + 1, 84, 2, 46)
                self.n(PAD, b, (48, 55, 64), 4, 40)
                break
            soft, full, v = kind in ("night", "quiet"), kind == "full", {"quiet": 44, "night": 52}.get(kind, 57)
            for j, p in enumerate((c[0], c[2], c[3], c[4], c[3], c[2], c[1], c[2])):
                if not (soft and j % 2):
                    self.n(PIANO, b + j * .5, p, 1.1, v * (1.12 if j == 0 else .86 if j % 2 else .95))
            self.n(PIANO, b, root + 12, 3.6, v * .95)
            low = root + (12 if root < 33 else 0)
            if kind != "quiet":
                self.n(BASS, b, low, 1.6, 54 if soft else 62)
            if not soft:
                self.n(BASS, b + 2.5, low + 7, .9, 50)
                for x in (1, 1.5, 3):
                    self.n(PLUCK, b + x, (c[1], c[3]), .2, 52 if x == 1 else 47)
                for x in np.arange(0, 4, .5):
                    self.n(SHAKER, b + x, 70, .1, 34 if x % 1 == 0 else 25)
            if soft or full:
                self.n(PAD, b, c[:3], 4.05, 46)
            if kind == "worry":
                self.n(REED, b + 2, c[2], 1.7, 42)
            if kind == "curious":
                self.n(PLUCK, b, (low + 12, low + 19), .3, 58)
                self.n(BELLS, b + 3.5, c[4] + 12, .4, 34)
            if full:
                self.n(STRINGS, b, (c[0], c[2], c[3]), 4.05, 46)
            if (i % 8 >= 4 or full or i >= self.bars - 5) and kind != "worry":      # the tune rests as long as it sings
                for t, p, d in self.tune[(i // 8) % 2][i % 4]:
                    self.n(BELLS if soft else REED if kind == "curious" else KEYS, b + t, p, d, 58)
        for s in scenes:                                         # the harp runs up when everything falls into place
            if s["music"] == "full":
                for k, p in enumerate((60, 64, 67, 72, 76, 79)):
                    self.n(HARP, s["_a"] / self.beat + k * .28, p, 1.6, 58 - k * 2)
        return self


def soundfont():
    from .voice import CACHE
    for p in (os.environ.get("INK_SOUNDFONT", ""), os.path.join(CACHE, "FluidR3_GM.sf2"), "/usr/share/sounds/sf2/FluidR3_GM.sf2",
              "/usr/share/soundfonts/FluidR3_GM.sf2", "/usr/share/sounds/sf2/default-GM.sf2"):
        if p and os.path.exists(p):
            return p


def play(film, seconds):
    """returns the music as an array of (samples, 2)"""
    s, font, exe = Score(film, seconds).compose(), soundfont(), shutil.which("fluidsynth")
    if not s.ev:
        return np.zeros((int(seconds * SR), 2))
    if font and exe:
        x = fluid(s, film, font, exe)
    else:
        print("  note: FluidSynth or a sound font is missing, using the built-in synthesiser (see references/setup.md)")
        x = builtin(s, film, seconds)
    n = int(seconds * SR)
    return np.vstack([x, np.zeros((max(0, n - len(x)), 2))])[:n]


def fluid(s, film, font, exe):
    import mido
    import soundfile as sf
    TB, mid, tr = 480, mido.MidiFile(ticks_per_beat=480), mido.MidiTrack()
    mid.tracks.append(tr)
    tr.append(mido.MetaMessage("set_tempo", tempo=int(s.beat * 1e6)))
    for ch, (prog, vol, pan) in BAND.items():
        tr.append(mido.Message("program_change", channel=ch, program=prog))
        for cc, v in ((7, vol), (10, pan), (91, 30 if ch in (BASS, SHAKER) else 74)):
            tr.append(mido.Message("control_change", channel=ch, control=cc, value=v))
    msgs = []
    for b, d, ch, p, v in s.ev:
        msgs += [(int(b * TB), 1, ch, p, v), (int((b + d) * TB) - 6, 0, ch, p, 0)]
    now = 0
    for t, on, ch, p, v in sorted(msgs):
        tr.append(mido.Message("note_on" if on else "note_off", channel=ch, note=p, velocity=v, time=max(0, t - now)))
        now = max(now, t)
    midi, wav = os.path.join(film.build, "score.mid"), os.path.join(film.build, "music.wav")
    mid.save(midi)
    subprocess.run([exe, "-ni", "-g", "0.5", "-r", str(SR), "-F", wav, "-o", "synth.reverb.level=0.75", "-o", "synth.reverb.room-size=0.8", font, midi], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return sf.read(wav, always_2d=True)[0]


def builtin(s, film, seconds):
    from scipy.signal import butter, sosfilt
    rng, out = np.random.default_rng(1), np.zeros((int((seconds + 3) * SR), 2))
    noise, cache = rng.standard_normal(SR * 2), {}
    low = lambda x, f: sosfilt(butter(2, f, "lp", fs=SR, output="sos"), x)
    bright = sosfilt(butter(2, 6000, "hp", fs=SR, output="sos"), noise)
    saw = lambda f, t: 2 * ((f * t) % 1) - 1

    def tone(ch, p, d):
        t = np.arange(int((d + .3) * SR)) / SR
        rel = np.clip((d + .25 - t) / .25, 0, 1)
        if ch == SHAKER:
            return bright[:len(t)] * np.exp(-t * 60) * .25
        f = 440 * 2 ** ((p - 69) / 12)
        if ch in (PAD, STRINGS):
            return low(saw(f, t) + saw(f * 1.004, t), 1200) * np.minimum(1, t * 4) * rel * .22
        if ch == REED:
            return low(np.sign(np.sin(2 * np.pi * f * t)), 1500) * np.minimum(1, t * 14) * rel * .22
        if ch == BELLS:
            return np.sin(2 * np.pi * f * t + 1.2 * np.exp(-t * 6) * np.sin(2 * np.pi * f * 3.5 * t)) * np.exp(-t * 4) * .6
        if ch in (PLUCK, HARP):
            return low(saw(f, t), 2600) * np.exp(-t * (11 if ch == PLUCK else 4)) * .5
        return sum(g * np.sin(2 * np.pi * f * m * t) * np.exp(-t * (1.6 + m)) for m, g in ((1, .6), (2, .25), (3, .12), (4, .06))) * rel

    for b, d, ch, p, v in s.ev:
        key = (ch, p, round(d, 2))
        if key not in cache:
            cache[key] = tone(ch, p, min(6, d * s.beat))
        x, i = cache[key], int(b * s.beat * SR)
        x = x[:len(out) - i]
        g, pan = BAND[ch][1] / 127 * (v / 127) ** 1.5 * .3, (BAND[ch][2] - 64) / 80
        out[i:i + len(x)] += np.outer(x * g, (1 - pan, 1 + pan))
    return np.tanh(out)
