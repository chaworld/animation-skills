"""An original score for every film. Chords, a short tune and its variations come from the film's seed; every scene's "music" word picks the
arrangement. FluidSynth plays it with a General MIDI sound font; without FluidSynth a small built-in synthesiser does."""
import os
import random
import shutil
import subprocess

import numpy as np

SR = 48000
KICK, RIM, SNARE, CLAP, HAT, CRASH = 36, 37, 38, 39, 42, 49
PIANO, PLUCK, BASS, KEYS, PAD, BELLS, STRINGS, TUBA, HARP, DRUMS = range(10)
# channel: (General MIDI program, volume, pan)
BAND = {PIANO: (0, 104, 60), PLUCK: (45, 112, 80), BASS: (38, 104, 64), KEYS: (4, 84, 48), PAD: (89, 74, 64), BELLS: (11, 92, 88), STRINGS: (48, 84, 58),
        TUBA: (58, 78, 64), HARP: (46, 88, 40), DRUMS: (0, 104, 64)}
C, D, E, F, G, A = (36, (60, 64, 67)), (38, (57, 62, 65)), (28, (56, 62, 64)), (29, (57, 60, 65)), (31, (59, 62, 67)), (33, (57, 60, 64))
MINOR = ([A, F, G, C], [A, F, C, G], [A, D, F, G])
MAJOR = ([F, G, A, C], [C, G, A, F], [C, A, F, G])
SHAPES = ((0, .5, 1, 2, 2.5, 3, 3.5), (0, 1, 1.5, 2, 3), (0, .5, 1.5, 2, 2.5, 3.5), (0, .75, 1.5, 2, 3, 3.5))
SCALE = (0, 2, 4, 7, 9)                                          # five notes that never clash with the chords


class Score:
    def __init__(self, film):
        self.film, self.ev, r = film, [], random.Random(film.seed)
        self.minor, self.major = r.choice(MINOR), r.choice(MAJOR)
        self.tunes = {"minor": self.tune(r, self.minor, 76), "major": self.tune(r, self.major, 79)}

    def n(self, ch, beat, notes, length, vel=90):
        for p in notes if isinstance(notes, (list, tuple)) else [notes]:
            self.ev.append((max(0, beat), max(0.05, length), ch, int(p), int(max(1, min(127, vel)))))

    @staticmethod
    def tune(r, loop, start):
        """eight beats: a four-beat idea, then the same rhythm answering it"""
        shape, last, out = r.choice(SHAPES), start, []
        for half in (0, 4):
            for t in shape:
                chord = loop[int(half + t) // 2 % 4][1]
                tones = [p + 12 * o for p in chord for o in (1, 2) if 71 <= p + 12 * o <= 86] if t % 1 == 0 else [p for p in range(71, 87) if p % 12 in SCALE]
                goal = last + r.choice((-5, -3, -2, 2, 3, 5))
                last = min(tones, key=lambda p: (p == last, abs(p - goal)))
                out.append((half + t, last))
        return out

    # ----- parts
    def groove(self, a, z, loop, level=1.0, fill=True, kick=True):
        for i in range(int(np.ceil(z - a - 1e-6))):
            b, (root, chord) = a + i, loop[i // 2 % 4]
            if kick:
                self.n(DRUMS, b, KICK, .2, 100 * level)
            if i % 2:
                self.n(DRUMS, b, (CLAP, RIM), .2, 72 * level)
            for s, v in ((0, 40), (.25, 26), (.5, 54), (.75, 28)):
                self.n(DRUMS, b + s, HAT, .1, v * level)
            self.n(BASS, b, root, .42, 96 * level)
            self.n(BASS, b + .75, root + 12, .2, 70 * level)
            self.n(KEYS, b + .5, chord, .3, 58 * level)
            if fill and z - b <= 1:
                for q in range(4):
                    self.n(DRUMS, b + q / 4, SNARE, .1, (40 + 16 * q) * level)

    def sing(self, a, z, key, ch=PLUCK, vel=84):
        k = a
        while k < z:
            for t, p in self.tunes[key]:
                if k + t < z - .1:
                    self.n(ch, k + t, p, .35, vel - (12 if t % 1 else 0))
            k += 8

    def hit(self, b, chord, vel=104):
        root, c = chord
        self.n(KEYS, b, c, 1.6, vel)
        self.n(PIANO, b, (c[0] - 12, *c), 1.8, vel * .9)
        self.n(BASS, b, root + (12 if root < 33 else 0), 1.2, vel)
        self.n(DRUMS, b, (KICK, CRASH), .4, vel * .8)
        self.n(STRINGS, b, [p + 12 for p in c], 1.8, vel * .55)

    # ----- one arrangement per "music" word
    def scene(self, i, s):
        beat = self.film.beat
        a, z, kind = round(s["_a"] / beat, 3), round(s["_z"] / beat, 3), s["music"]
        minor, major = self.minor, self.major
        if kind == "open":                                       # one chord, a run of bells, then the groove comes in quietly
            first = (s["lines"][0]["_a"] if s["lines"] else s["_a"]) / beat
            self.n(PAD, a, (45, 52, 57), max(1, first - a + 1.5), 58)                # sound from the very first moment
            self.n(HARP, a, (57, 64), 1.5, 62)
            self.hit(first, C, 104)
            for k, p in enumerate((72, 76, 79, 84, 88)):
                self.n(BELLS, first + .5 + k * .25, p, .6, 84 - k * 4)
            b = np.ceil(first + 2)
            self.groove(b, z, minor, .6, True)
            self.sing(b, z, "minor", vel=72)
        elif kind == "pulse":                                    # something is being done
            self.groove(a, z, minor, .85)
            self.sing(a, z, "minor")
        elif kind == "sneak":                                    # plucked strings on tiptoe
            for k, p in enumerate((60, 63, 67, 63, 58, 62, 65, 62) * int(z - a)):
                if a + k * .5 < z - .3:
                    self.n(PLUCK, a + k * .5, p, .2, 78)
            for k in range(int(z - a)):
                self.n(BASS, a + k, (36, 36, 34, 34)[k % 4], .3, 64)
                self.n(DRUMS, a + k + .5, RIM, .1, 40)
        elif kind == "tense":                                    # low and close
            for k in range(int((z - a) * 2)):
                root, c = minor[int(k // 8) % 4]
                self.n(BASS, a + k * .5, root + (12 if k % 4 == 3 else 0), .22, 60 if k % 2 else 84)
                self.n(DRUMS, a + k * .5, HAT, .1, 34)
            for k in range(0, int(z - a), 2):
                self.n(DRUMS, a + k, KICK, .2, 74)
                self.n(DRUMS, a + k + 1, RIM, .2, 52)
            self.n(PAD, a, [p - 12 for p in minor[0][1]], z - a, 48)
            self.n(HARP, a + .5, 76, .5, 60)
            self.n(HARP, a + 1.5, 72, .5, 56)
        elif kind == "low":                                      # the bad news: brass falls down three steps
            self.n(TUBA, a, (45, 51), 1.3, 92)
            self.n(PIANO, a, (33, 45), 1.6, 104)
            for k, p in enumerate((75, 74, 72)):
                self.n(PLUCK, a + .6 + k * .33, p, .25, 86 - k * 6)
            self.n(PAD, a + 2, (45, 52), max(1, z - a - 2.2), 46)
        elif kind == "quiet":                                    # piano alone
            for k in range(int(z - a)):
                root, c = major[k // 2 % 4]
                if k % 2 == 0:
                    self.n(PIANO, a + k, (root + 12, root + 19), 1.9, 54)
                    self.n(PAD, a + k, (c[0], c[1]), 1.9, 34)
                self.n(PIANO, a + k + (.5 if k % 4 == 3 else 0), c[(2, 0, 1, 2)[k % 4]] + (12 if k % 4 == 0 else 0), 1.4, 66)
        elif kind == "warm":                                     # it starts to work
            self.groove(a, z, major, .85, False)
            self.sing(a, z, "major")
            for k in range(0, int(z - a), 2):
                self.n(PAD, a + k, major[k // 2 % 4][1], min(2, z - a - k), 44)
        elif kind == "lift":                                     # everybody plays
            self.hit(a, C, 118)
            for k, p in enumerate((60, 64, 67, 72, 76, 79, 84, 88, 91, 96)):
                self.n(HARP, a + k * .125, p, .8, 90 - k * 3)
            self.n(STRINGS, a, (48, 60, 64, 67, 72, 76), z - a - .3, 80)
            self.groove(a + 1, z, major, .95)
            self.sing(a + 1, z, "major", vel=92)
        elif kind == "end":                                      # the tune once more, slowly
            first = (s["lines"][-1]["_a"] if s["lines"] else s["_a"]) / beat
            self.hit(first, C, 90)
            for k, (_, p) in enumerate(self.tunes["minor"][:5]):
                if first + 1 + k * .5 < z - 1.5:
                    self.n(BELLS, first + 1 + k * .5, p, .9, 80 - k * 5)
            self.n(PAD, first, (48, 55, 60), max(1, z - first - 1), 46)
            self.n(PIANO, z - 1.4, (48, 60, 67), 1.2, 56)
        for l in s["lines"]:                                     # words that slam in get the whole band
            if l.get("hit"):
                self.hit(l["_a"] / beat, C if kind in ("warm", "lift", "end", "open") else A, 112)

    def compose(self):
        for i, s in enumerate(self.film.scenes):
            self.scene(i, s)
        return self


def soundfont():
    from .voice import CACHE
    for p in (os.environ.get("GLOW_SOUNDFONT", ""), os.path.join(CACHE, "FluidR3_GM.sf2"), "/usr/share/sounds/sf2/FluidR3_GM.sf2",
              "/usr/share/soundfonts/FluidR3_GM.sf2", "/usr/share/sounds/sf2/default-GM.sf2"):
        if p and os.path.exists(p):
            return p


def play(film, seconds):
    """returns the music as an array of (samples, 2)"""
    s, font, exe = Score(film).compose(), soundfont(), shutil.which("fluidsynth")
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
    tr.append(mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(film.bpm)))
    for ch, (prog, vol, pan) in BAND.items():
        tr.append(mido.Message("program_change", channel=ch, program=prog))
        for cc, v in ((7, vol), (10, pan), (91, 18 if ch in (BASS, DRUMS) else 66)):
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
    subprocess.run([exe, "-ni", "-g", "0.5", "-r", str(SR), "-F", wav, "-o", "synth.reverb.level=0.6", "-o", "synth.reverb.room-size=0.7", font, midi], check=True,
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
        if ch == DRUMS:
            if p == KICK:
                return np.sin(2 * np.pi * (48 * t + 4 * (1 - np.exp(-t * 32)))) * np.exp(-t * 10)
            if p in (SNARE, CLAP, RIM):
                return (low(noise[:len(t)], 5000) * .5 + np.sin(2 * np.pi * 210 * t) * .4) * np.exp(-t * (40 if p == RIM else 22))
            if p == CRASH:
                t = np.arange(int(1.6 * SR)) / SR
                return bright[:len(t)] * np.exp(-t * 3) * .35
            return bright[:len(t)] * np.exp(-t * 55) * .35
        f = 440 * 2 ** ((p - 69) / 12)
        if ch == BASS:
            return low(saw(f, t), 700) * np.exp(-t * 3) * rel
        if ch in (PAD, STRINGS):
            return low(saw(f, t) + saw(f * 1.004, t), 1400) * np.minimum(1, t * 5) * rel * .25
        if ch == TUBA:
            return low(saw(f, t), 600) * np.minimum(1, t * 30) * rel * .7
        if ch == BELLS:
            return np.sin(2 * np.pi * f * t + 1.4 * np.exp(-t * 6) * np.sin(2 * np.pi * f * 3.5 * t)) * np.exp(-t * 4) * .6
        if ch in (PIANO, KEYS):
            return sum(g * np.sin(2 * np.pi * f * m * t) * np.exp(-t * (2 + m)) for m, g in ((1, .6), (2, .25), (3, .12), (4, .06))) * rel
        return low(saw(f, t), 3000) * np.exp(-t * 11) * .6       # plucked string and harp

    for b, d, ch, p, v in s.ev:
        key = (ch, p, round(d, 2))
        if key not in cache:
            cache[key] = tone(ch, p, min(6, d * film.beat))
        x, i = cache[key], int(b * film.beat * SR)
        x = x[:len(out) - i]
        g, pan = BAND[ch][1] / 127 * (v / 127) ** 1.5 * .3, (BAND[ch][2] - 64) / 80
        out[i:i + len(x)] += np.outer(x * g, (1 - pan, 1 + pan))
    return np.tanh(out)
