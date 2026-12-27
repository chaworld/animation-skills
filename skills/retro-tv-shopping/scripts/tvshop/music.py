"""An original tune for every film: chords, bass and a melody are generated from the film's seed, arranged shot by shot,
and played by FluidSynth with a General MIDI sound font. Without FluidSynth a small built-in synthesiser plays it."""
import os
import random
import shutil
import subprocess

import numpy as np

SR = 48000
KICK, SNARE, HAT, OPEN, CLAP, CRASH, TAMB, TOM_L, TOM_H, BELL = 36, 38, 42, 46, 39, 49, 54, 45, 50, 56
# channel: (General MIDI program, volume)
BAND = {0: (38, 112), 1: (61, 104), 2: (7, 66), 3: (50, 70), 4: (55, 96), 5: (27, 70), 6: (45, 100), 7: (47, 110), 8: (81, 60),
        9: (0, 118), 10: (9, 92), 11: (106, 104)}
BASS, BRASS, CLAV, PAD, STAB, GUITAR, PLUCK, TIMP, SAW, DRUMS, CHIME, LEAD = range(12)
# minor-key and major-key loops: (bass note, chord)
MINOR = [[(33, (69, 72, 76)), (41, (69, 72, 77)), (43, (67, 71, 74)), (40, (68, 71, 76))],
         [(33, (69, 72, 76)), (38, (69, 74, 77)), (41, (69, 72, 77)), (40, (68, 71, 76))],
         [(33, (69, 72, 76)), (43, (67, 71, 74)), (41, (69, 72, 77)), (43, (67, 71, 74))]]
MAJOR = [[(36, (67, 72, 76)), (43, (67, 71, 74)), (33, (69, 72, 76)), (41, (69, 72, 77))],
         [(36, (67, 72, 76)), (33, (69, 72, 76)), (38, (69, 74, 77)), (43, (67, 71, 74))]]
RHYTHMS = [(0, .5, .75, 1.25, 1.5), (0, .5, 1, 1.5), (0, .75, 1.5), (0, .25, .5, 1, 1.75), (0, 1, 1.5, 1.75)]
SCALE = [0, 2, 4, 5, 7, 9, 11]                                  # white keys: C major and A minor


class Score:
    def __init__(self, film):
        self.film, self.ev, self.rng = film, [], random.Random(film.seed)
        self.minor, self.major = self.rng.choice(MINOR), self.rng.choice(MAJOR)
        self.riffs = {k: self.riff(p) for k, p in (("minor", self.minor), ("major", self.major))}

    def n(self, ch, beat, notes, length, vel=100):
        for p in notes if isinstance(notes, (list, tuple)) else [notes]:
            self.ev.append((max(0, beat), max(0.05, length), ch, int(p), int(max(1, min(127, vel)))))

    def riff(self, loop):
        """eight beats, two per chord: chord tones on the beat, steps in between, second half answers the first"""
        out, last = [], 81
        shape = [self.rng.choice(RHYTHMS) for _ in range(2)]
        for i, (_, chord) in enumerate(loop):
            for t in shape[i % 2]:
                if t % 1 == 0:
                    tones = [p + 12 * o for p in chord for o in (0, 1)]
                    last = min(tones, key=lambda p: abs(p - last - self.rng.choice((-4, -2, 0, 3, 5))))
                else:
                    step = last + self.rng.choice((-2, -1, 1, 2))
                    last = min((p for p in range(74, 92) if p % 12 in SCALE), key=lambda p: abs(p - step))
                last = max(74, min(91, last))
                out.append((i * 2 + t, last))
        return [(t, p, (out[k + 1][0] if k + 1 < len(out) else 8) - t) for k, (t, p) in enumerate(out)]

    # ----- parts
    def drums(self, a, z, level=1.0, fill=True):
        b = a
        while b < z - 1e-6:
            k = int(b - a)
            if fill and z - b <= 1:
                for i, (p, v) in enumerate(((SNARE, 96), (SNARE, 104), (TOM_H, 112), (TOM_L, 120))):
                    self.n(DRUMS, b + i * .25, [p, KICK] if i % 2 == 0 else p, .2, v * level)
            else:
                self.n(DRUMS, b, KICK, .2, 118 * level)
                if k % 2:
                    self.n(DRUMS, b, [SNARE, CLAP], .2, 112 * level)
                for s in (0, .25, .5, .75):
                    self.n(DRUMS, b + s, OPEN if s == .5 else HAT, .1, (88 if s in (0, .5) else 58) * level)
                self.n(DRUMS, b + .5, TAMB, .1, 66 * level)
            b += 1

    def bass(self, a, z, loop, per=2):
        for i in range(int(z - a)):
            r = loop[(i // per) % len(loop)][0]
            for t, p, v in ((0, r, 108), (.25, r + 12, 78), (.5, r + 12, 112), (.75, r + (7 if i % 2 else 12), 88)):
                self.n(BASS, a + i + t, p, .18, v)

    def comp(self, a, z, loop, per=2, pad=58):
        for i in range(int(z - a)):
            c = loop[(i // per) % len(loop)][1]
            for s in (0, .5):
                self.n(GUITAR, a + i + s, [p + 12 for p in c], .12, 82 if s else 62)
                self.n(CLAV, a + i + s + .25, c, .1, 60)
            if i % per == 0:
                self.n(PAD, a + i, c, min(per, z - a - i) * .96, pad)

    def melody(self, a, z, key, vel=88):
        k = 0
        while a + k < z:
            for t, p, d in self.riffs[key]:
                if a + k + t < z - .2:
                    self.n(LEAD, a + k + t, p, min(d, .9) * .85, vel)
                    self.n(SAW, a + k + t, p - 12, min(d, .9) * .85, vel)
            k += 8

    def hit(self, b, c, vel=120):
        """whole band on one beat"""
        r, chord = c
        self.n(BRASS, b, [p if p > 66 else p + 12 for p in chord], .5, vel)
        self.n(STAB, b, chord, .5, vel * .9)
        self.n(BASS, b, r, .5, vel)
        self.n(DRUMS, b, [KICK, CRASH, SNARE], .4, vel)
        self.n(TIMP, b, r + 12 if r < 41 else r, .6, vel)

    # ----- one arrangement per "music" word
    def shot(self, i, s):
        a, z, kind = s["_from"] / self.film.beat, (s["_from"] + s["_dur"]) / self.film.beat, s["music"]
        tense = i < len(self.film.shots) * 0.45 or s["look"] in ("red", "gray", "night", "curtain")
        key = s.get("key", "minor" if tense else "major")
        loop = self.minor if key == "minor" else self.major
        lands = [y["_at"] / self.film.beat + a for y in s["layers"] if y["t"] == "headline"]
        first = min(lands, default=a)
        if kind in ("groove", "lead"):
            self.drums(a, z)
            self.bass(a, z, loop)
            self.comp(a, z, loop)
            if kind == "lead":
                self.melody(a, z, key)
        elif kind == "break":                                   # drums and bass only: room for a list or fast talking
            self.drums(a, z, .9)
            self.bass(a, z, loop, 1)
        elif kind == "build":                                   # roll up to the first headline, then the groove drops in
            top = max(a + 1, first)
            for k in range(int((top - a) * 4)):
                self.n(BASS, a + k * .25, loop[-1][0] - (12 if k % 4 else 0), .12, 74 + k * 2)
                self.n(DRUMS, a + k * .25, SNARE if k > (top - a) * 2 else HAT, .1, min(100, 40 + k * 4))
            self.n(PAD, a, loop[-1][1], top - a, 62)
            b = np.ceil(top + .01)
            if b < z:
                self.drums(b, z)
                self.bass(b, z, loop)
                self.comp(b, z, loop)
        elif kind == "tension":                                 # plucked question, off-beat hats
            for k in range(int(z - a)):
                self.n(PLUCK, a + k, 48 + (k % 2) * 7, .3, 84)
                self.n(DRUMS, a + k + .5, HAT, .1, 46)
                self.n(PAD, a + k, loop[(k // 2) % 4][1], .95, 48)
        elif kind == "lounge":                                  # waiting-room music
            for k in range(int((z - a) * 2)):
                self.n(DRUMS, a + k * .5, BELL if k % 2 == 0 else HAT, .1, 48)
            for k in range(int(z - a)):
                r, c = loop[(k // 2) % 4]
                self.n(BASS, a + k, r + (7 if k % 2 else 0), .5, 84)
                if k % 2 == 0:
                    self.n(PAD, a + k, c, 1.9, 58)
                self.n(CHIME, a + k + (.5 if k % 3 == 2 else 0), c[(k * 2) % 3] + 12, .6, 70)
        elif kind == "final":
            b = max(a + 1, z - 3)
            self.drums(a, b)
            self.bass(a, b, loop)
            self.comp(a, b, loop)
            self.melody(a, b, "major", 78)
            for k, c in enumerate((self.major[3], self.major[1], self.major[0])):
                if b + k < z:
                    self.hit(b + k, c, 116 + 4 * k)
            self.n(PAD, z - 1, self.major[0][1], .9, 70)
        if kind not in ("hum", "stop"):
            self.n(DRUMS, a, CRASH, 1.5, 100)
        for k, b in enumerate(lands):
            self.hit(b, loop[(k * 2) % 4] if kind != "stop" else loop[-1], 122)

    def compose(self):
        for i, s in enumerate(self.film.shots):
            self.shot(i, s)
        return self


def soundfont():
    from .voice import CACHE
    for p in (os.environ.get("TVSHOP_SOUNDFONT", ""), os.path.join(CACHE, "FluidR3_GM.sf2"), "/usr/share/sounds/sf2/FluidR3_GM.sf2",
              "/usr/share/soundfonts/FluidR3_GM.sf2", "/usr/share/sounds/sf2/default-GM.sf2"):
        if p and os.path.exists(p):
            return p


def play(film, seconds):
    """returns the music as an array of (samples, 2)"""
    s, font, exe = Score(film).compose(), soundfont(), shutil.which("fluidsynth")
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
    tr.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(film.bpm)))
    for ch, (prog, vol) in BAND.items():
        tr.append(mido.Message("program_change", channel=ch, program=prog))
        tr.append(mido.Message("control_change", channel=ch, control=7, value=vol))
        tr.append(mido.Message("control_change", channel=ch, control=10, value={BRASS: 74, CLAV: 30, GUITAR: 98, PAD: 56}.get(ch, 64)))
    msgs = []
    for b, d, ch, p, v in s.ev:
        msgs += [(int(b * TB), 1, ch, p, v), (int((b + d) * TB) - 8, 0, ch, p, 0)]
    now = 0
    for t, on, ch, p, v in sorted(msgs):
        tr.append(mido.Message("note_on" if on else "note_off", channel=ch, note=p, velocity=v, time=max(0, t - now)))
        now = max(now, t)
    midi, wav = os.path.join(film.build, "score.mid"), os.path.join(film.build, "music.wav")
    mid.save(midi)
    subprocess.run([exe, "-ni", "-g", "0.5", "-r", str(SR), "-F", wav, "-o", "synth.reverb.level=0.35", font, midi], check=True,
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return sf.read(wav, always_2d=True)[0]


def builtin(s, film, seconds):
    from scipy.signal import butter, sosfilt
    rng, out = np.random.default_rng(1), np.zeros((int((seconds + 3) * SR), 2))
    noise = rng.standard_normal(SR * 2)
    low = lambda x, f: sosfilt(butter(2, f, "lp", fs=SR, output="sos"), x)
    high = lambda x, f: sosfilt(butter(2, f, "hp", fs=SR, output="sos"), x)
    bright, cache = high(noise, 6000), {}
    saw = lambda f, t: 2 * ((f * t) % 1) - 1

    def tone(ch, p, d):
        n = int((d + .25) * SR)
        t = np.arange(n) / SR
        rel = np.clip((d + .2 - t) / .2, 0, 1)
        if ch == DRUMS:
            if p == KICK:
                return np.sin(2 * np.pi * (48 * t + 5 * (1 - np.exp(-t * 32)))) * np.exp(-t * 9) * 1.3
            if p in (SNARE, CLAP):
                return (high(noise[:n], 1200) * .5 + np.sin(2 * np.pi * 190 * t) * .5) * np.exp(-t * 18)
            if p in (TOM_L, TOM_H):
                return np.sin(2 * np.pi * (90 if p == TOM_L else 140) * t * (1 + .3 * np.exp(-t * 20))) * np.exp(-t * 9)
            if p == CRASH:
                n = int(1.4 * SR)
                return bright[:n] * np.exp(-np.arange(n) / SR * 3) * .5
            if p == BELL:
                return (np.sign(np.sin(2 * np.pi * 560 * t)) + np.sign(np.sin(2 * np.pi * 845 * t))) * np.exp(-t * 22) * .2
            return bright[:n] * np.exp(-t * (14 if p == OPEN else 50)) * .4
        f = 440 * 2 ** ((p - 69) / 12)
        if ch == BASS:
            return low(saw(f, t) + .5 * saw(f * 1.005, t), 900) * np.exp(-t * 4) * rel
        if ch in (BRASS, STAB):
            return low(saw(f, t) + saw(f * 1.006, t) + saw(f * .994, t), 3200) * np.exp(-t * 3) * rel * .4
        if ch == PAD:
            return low(saw(f, t) + saw(f * 1.004, t), 1500) * np.minimum(1, t * 8) * rel * .25
        if ch in (SAW, LEAD):
            return low(saw(f * (1 + .004 * np.sin(2 * np.pi * 5.5 * t)), t), 3800) * np.exp(-t * 1.5) * rel * .55
        if ch == TIMP:
            return np.sin(2 * np.pi * f * t) * np.exp(-t * 5)
        if ch == CHIME:
            return np.sin(2 * np.pi * f * t + 1.6 * np.exp(-t * 6) * np.sin(2 * np.pi * f * 3.5 * t)) * np.exp(-t * 4) * .6
        return low(saw(f, t), 4200) * np.exp(-t * 14) * .5     # guitar, clavinet, pluck

    for b, d, ch, p, v in s.ev:
        key = (ch, p, round(d, 2))
        if key not in cache:
            cache[key] = tone(ch, p, d * 60 / film.bpm)
        x, i = cache[key], int(b * 60 / film.bpm * SR)
        x = x[:len(out) - i]
        g, pan = BAND[ch][1] / 127 * (v / 127) ** 1.5 * .3, {BRASS: .2, CLAV: -.5, GUITAR: .5, PAD: -.1}.get(ch, 0)
        out[i:i + len(x)] += np.outer(x * g, (1 - pan, 1 + pan))
    return np.tanh(out)
