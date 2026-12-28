"""A small original score. The film's seed gives one tune; every part of the film ("music" in story.json) plays it with another mood and other instruments, and
each part is stretched so that its first bar falls exactly on its cut. FluidSynth plays it with a General MIDI sound font, otherwise a small built-in synthesiser."""
import os
import random
import shutil
import subprocess

import numpy as np

SR = 48000
CACHE = os.environ.get("ANIMATION_SKILLS_CACHE") or os.path.join(os.path.expanduser("~"), ".cache", "animation-skills")
# name: (channel, General MIDI program, volume, pan)
BAND = {"piano": (0, 0, 96, 58), "pizz": (1, 45, 100, 74), "bass": (2, 32, 90, 64), "clarinet": (3, 71, 80, 50), "box": (4, 10, 88, 66), "guitar": (5, 24, 84, 80),
        "bassoon": (6, 70, 98, 46), "strings": (7, 48, 74, 70), "bells": (8, 9, 66, 86), "violin": (10, 40, 70, 42), "harp": (11, 46, 82, 40)}
CHORD = {"C": (0, 4, 7), "Dm": (2, 5, 9), "Em": (4, 7, 11), "F": (5, 9, 0), "G": (7, 11, 2), "Am": (9, 0, 4), "Bb": (10, 2, 5), "E7": (4, 8, 2), "Fm": (5, 8, 0)}
LOOPS = {"bright": ("C Am F G", "C Em F G", "C F Dm G"), "soft": ("F C Dm Am", "C Em Am F", "Am F C G"), "dark": ("Am F Dm E7", "Am Dm F E7")}
MOODS = {  # beats in a bar, seconds for a bar, chords, who plays chords, who plays the tune, how loud
    "waltz": (3, 1.9, "bright", "piano", "clarinet", 58), "tender": (4, 3.2, "soft", "piano", "violin", 50), "walk": (4, 2.1, "bright", "guitar", "clarinet", 58),
    "sneak": (4, 1.9, "dark", "pizz", "bassoon", 58), "wonder": (3, 2.4, "soft", "harp", "box", 50), "tense": (4, 2.4, "dark", "strings", None, 54), "still": (4, 4.0, "soft", "strings", None, 38)}


class Score:
    def __init__(self, story):
        r = random.Random(story.seed)
        self.ev, self.rng, self.shift = [], np.random.default_rng(story.seed), r.choice((-3, -2, 0, 2, 3))
        shape = r.choice((((0, .5, 0), (.5, .16, 2), (.67, .3, 1)), ((.33, .3, 2), (.67, .3, 1)), ((0, .3, 2), (.33, .3, 1), (.67, .3, -1)), ((0, .16, 0), (.17, .16, 1), (.33, .6, 2))))
        answer = r.choice((((0, .6, 1), (.67, .3, -1)), ((0, .3, -1), (.33, .6, 1)), ((0, .9, 0),)))
        self.tune = [shape, answer, shape, ((0, .95, r.choice((-2, 2))),)]
        self.loop = {k: r.choice(v).split() for k, v in LOOPS.items()}
        self.home = r.choice((72, 74, 76))

    def n(self, who, t, p, long, v):
        self.ev.append((max(0, t + self.rng.uniform(-.006, .006)), long, who, int(p) + self.shift, int(np.clip(v + self.rng.integers(-4, 5), 1, 127))))

    @staticmethod
    def near(chord, goal):
        """the note of the chord closest to a pitch"""
        return min((p for p in range(40, 100) if p % 12 in chord), key=lambda p: (abs(p - goal), p))

    def part(self, a, z, mood, last):
        if mood == "none" or z - a < 0.8:
            return
        beats, ideal, loop, body, lead, v = MOODS[mood]
        room = z - a - (1.6 if last else 0)                      # the last chord of the film rings out
        bars = max(1, round(room / ideal))
        bar = room / bars
        b, pitch = bar / beats, self.home
        for i in range(bars):
            t = a + i * bar
            name = ("G" if loop != "dark" else "E7") if last and i == bars - 1 else self.loop[loop][i % 4]
            c = CHORD[name]
            root, mid = 36 + c[0] if c[0] < 8 else 24 + c[0], [self.near((x,), 60) for x in c]
            if mood in ("waltz", "walk"):
                self.n("bass", t, root, b * 1.6, v + 4)
                if beats == 4:
                    self.n("bass", t + 2 * b, root + 7, b * 1.4, v - 4)
                for j in range(1, beats):
                    for p in mid if beats == 3 or j % 2 else ():
                        self.n(body, t + j * b, p, b * .8, v - 13)
            elif mood == "sneak":
                self.n("bass", t, root, b * .5, v)
                for j, k in ((1, 0), (1.5, 1), (3, 2)):
                    self.n("pizz", t + j * b, mid[k], .18, v - 4)
            elif mood == "tense":
                for p in (root + 12, mid[0], mid[1] - (1 if i % 2 else 0)):
                    self.n("strings", t, p, bar * .98, v - 6)
                for j in range(beats * 2):
                    self.n("pizz", t + j * b / 2, root + 12, .1, v - 16 + (8 if j % 4 == 0 else 0))
            elif mood == "still":
                for p in (root + 12, *mid):
                    self.n("strings", t, p, bar, v)
                self.n("bells", t + b, mid[0] + 24, 1.5, v - 4)
            else:                                                # tender, wonder: broken chords
                self.n("piano" if mood == "tender" else "harp", t, root + 12, bar * .95, v)
                for j in range(beats * 2 - 1):
                    self.n(body, t + (j + 1) * b / 2, (*mid, mid[0] + 12)[(0, 1, 2, 3, 2, 1, 2)[j]], b * 1.4, v - 10)
                if mood == "tender":
                    for p in mid[:2]:
                        self.n("strings", t, p, bar, v - 16)
            if lead and not (i == 0 and bars > 3):               # the first bar only sets the place
                for k, (x, long, up) in enumerate(self.tune[i % 4]):
                    goal = pitch + up * 2
                    pitch = self.near(c, goal) if k == 0 else self.near((0, 2, 4, 7, 9) if loop != "dark" else (0, 2, 4, 5, 9), goal)
                    pitch = min(84, max(67, pitch))
                    self.n(lead, t + x * bar, pitch - (24 if lead == "bassoon" else 0), long * bar, v + 4)
        if last:
            for p in (36, 43, 60, 64, 67):
                self.n("piano", z - 1.6, p, 1.8, v - 4)
            self.n("bells", z - 1.2, 84, 1.4, v - 12)

    def compose(self, parts):
        for i, p in enumerate(parts):
            if p.get("mood") not in (*MOODS, "none"):
                raise SystemExit(f"story.json: music mood {p.get('mood')!r}; I know {', '.join(MOODS)}, none")
            self.part(p["_a"], p["_z"], p["mood"], i == len(parts) - 1)
        return self


def soundfont():
    for p in (os.environ.get("MANGA_SOUNDFONT", ""), os.path.join(CACHE, "FluidR3_GM.sf2"), "/usr/share/sounds/sf2/FluidR3_GM.sf2",
              "/usr/share/soundfonts/FluidR3_GM.sf2", "/usr/share/sounds/sf2/default-GM.sf2"):
        if p and os.path.exists(p):
            return p


def play(story):
    """the music as an array of (samples, 2)"""
    n = int(story.sec * SR)
    s, font, exe = Score(story).compose(story.lists["music"]), soundfont(), shutil.which("fluidsynth")
    if not s.ev:
        return np.zeros((n, 2))
    if font and exe:
        x = fluid(s, story, font, exe)
    else:
        print("  note: FluidSynth or a sound font is missing, using the built-in synthesiser (see references/setup.md)")
        x = builtin(s, story.sec)
    return np.vstack([x, np.zeros((max(0, n - len(x)), 2))])[:n]


def fluid(s, story, font, exe):
    import mido
    import soundfile as sf
    mid, tr = mido.MidiFile(ticks_per_beat=960), mido.MidiTrack()
    mid.tracks.append(tr)
    tr.append(mido.MetaMessage("set_tempo", tempo=500000))
    for ch, prog, vol, pan in BAND.values():
        tr.append(mido.Message("program_change", channel=ch, program=prog))
        for cc, v in ((7, vol), (10, pan), (91, 46)):
            tr.append(mido.Message("control_change", channel=ch, control=cc, value=v))
    msgs = []
    for t, d, who, p, v in s.ev:
        msgs += [(int(t * 1920), 1, BAND[who][0], p, v), (int((t + d) * 1920) - 4, 0, BAND[who][0], p, 0)]
    now = 0
    for t, on, ch, p, v in sorted(msgs):
        tr.append(mido.Message("note_on" if on else "note_off", channel=ch, note=p, velocity=v, time=max(0, t - now)))
        now = max(now, t)
    midi, wav = os.path.join(story.build, "score.mid"), os.path.join(story.build, "music.wav")
    mid.save(midi)
    subprocess.run([exe, "-ni", "-g", "0.6", "-r", str(SR), "-F", wav, font, midi], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return sf.read(wav, always_2d=True)[0]


def builtin(s, seconds):
    from scipy.signal import butter, sosfilt
    out, cache = np.zeros((int((seconds + 4) * SR), 2)), {}
    low = lambda x, f: sosfilt(butter(2, f, "lp", fs=SR, output="sos"), x)
    saw = lambda f, t: 2 * ((f * t) % 1) - 1

    def tone(who, p, d):
        t, f = np.arange(int((d + .3) * SR)) / SR, 440 * 2 ** ((p - 69) / 12)
        rel = np.clip((d + .25 - t) / .25, 0, 1)
        if who in ("strings", "violin"):
            f = f * (1 + .004 * np.sin(2 * np.pi * 5.2 * t) * (who == "violin"))
            return low(saw(f, t) + saw(f * 1.004, t), 1500) * np.minimum(1, t * 6) * rel * .22
        if who in ("clarinet", "bassoon"):
            return low(np.sign(np.sin(2 * np.pi * f * t)), 1500 if who == "clarinet" else 900) * np.minimum(1, t * 20) * rel * .24
        if who in ("box", "bells"):
            return np.sin(2 * np.pi * f * t + 1.2 * np.exp(-t * 6) * np.sin(2 * np.pi * f * 3.5 * t)) * np.exp(-t * 4) * .6
        if who in ("pizz", "harp", "guitar"):
            return low(saw(f, t), 2600) * np.exp(-t * (11 if who == "pizz" else 4)) * .5
        return sum(g * np.sin(2 * np.pi * f * m * t) * np.exp(-t * (1.6 + m)) for m, g in ((1, .6), (2, .25), (3, .12), (4, .06))) * rel

    for t, d, who, p, v in s.ev:
        key = who, p, round(min(d, 5), 2)
        if key not in cache:
            cache[key] = tone(*key)
        i, pan = int(t * SR), (BAND[who][3] - 64) / 80
        x = cache[key][:len(out) - i]
        out[i:i + len(x)] += np.outer(x * BAND[who][2] / 127 * (v / 127) ** 1.5 * .3, (1 - pan, 1 + pan))
    return np.tanh(out)
