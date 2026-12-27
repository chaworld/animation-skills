"""Load film.json, check it, and turn every cue into seconds once the voices exist."""
import ast
import difflib
import hashlib
import json
import math
import os
import re

import numpy as np

W, H, FPS = 1080, 1920, 30

# Kokoro speaker number and speed; f0, range and formant (all optional) give a character its own voice.
VOICES = {
    "NARRATOR": {"sid": 96, "speed": 1.14},                                             # calm man, the default
    "WOMAN": {"sid": 11, "speed": 1.12},
    "MAN": {"sid": 60, "speed": 1.05},
    "SMALL": {"sid": 3, "speed": 1.08, "f0": 330, "range": 1.25, "formant": 1.12},      # little creature
    "KID": {"sid": 3, "speed": 1.02, "f0": 290, "range": 1.15, "formant": 1.06},
    "DEEP": {"sid": 76, "speed": 1.0, "f0": 100, "range": 0.9, "formant": 0.94},        # something big
}
MUSIC = ("open", "pulse", "tense", "quiet", "warm", "lift", "sneak", "low", "end", "none")
HOW = ("smooth", "out", "in", "spring")
ENTER = ("cut", "pop", "drop", "rise", "left", "right", "fade", "door")
LOOKS = ("auto", "front", "up", "down", "left", "right")
BROWS = {"flat": (0, 0), "up": (1, 0), "angry": (-0.2, 1), "worried": (0.7, -0.8), "doubt": (0.7, 0.55)}
SCENE = set("id music lines figures props camera light alarm text notes in out iris head tail floor sfx note".split())
LINE = set("who say tts show key y size big gap keep voice at bubble hit from gain note".split())
FIGURE_NOW = set("x up lum lean scale power face glint droop pose look eyes brow hold wear torch aim".split())
MOVES = "hop times nod shake sweat surprise".split()
FIGURE = FIGURE_NOW | set(MOVES) | set("who at out enter exit front do note".split())
FIGURE_DO = FIGURE_NOW | set("at for how hop times nod shake sweat surprise note".split())
PROP = set("t id x up scale rot at out enter exit front do content note alpha sound".split())
PROP_DO = set("at for how hop swing note".split())
CAMERA, LIGHT, ALARM = set("at x zoom floor for how shake note".split()), set("at to on for note".split()), set("at to for note".split())
NOTES, SFX = set("text at out x y size lum sound note".split()), set("name at gain x note".split())
FILM = set("title bpm seed cast voices narrator scenes note".split())


class FilmError(SystemExit):
    pass


def digest(*parts):
    return hashlib.sha1(json.dumps(parts, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:10]


def functions(path):
    """names of the top-level functions in a Python file, without running it"""
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf8") as f:
        tree = ast.parse(f.read(), path)
    return [n.name for n in tree.body if isinstance(n, ast.FunctionDef) and n.decorator_list]


class Film:
    def __init__(self, folder):
        self.dir = os.path.abspath(folder)
        path = os.path.join(self.dir, "film.json")
        if not os.path.exists(path):
            raise FilmError(f"no film.json in {self.dir}")
        try:
            with open(path, encoding="utf8") as f:
                d = json.load(f)
        except json.JSONDecodeError as e:
            raise FilmError(f"film.json is not valid JSON: {e}")
        self.build, self.out = os.path.join(self.dir, "build"), os.path.join(self.dir, "out")
        for x in (self.build, self.out):
            os.makedirs(x, exist_ok=True)
        self.data, self.bpm = d, d.get("bpm", 100)
        self.beat = 60 / self.bpm
        self.seed = int(d.get("seed", int(digest(d.get("title", "film")), 16) % 10000))
        self.cast, self.scenes = d.get("cast", {}), d.get("scenes", [])
        self.voices = {**VOICES, **d.get("voices", {})}
        self._check()

    # ---------- validation: say which scene and which field
    def _check(self):
        from .figures import EYES, HAIR, POSES, SHAPES, TOPS
        bad, odd = [], []
        here = os.path.dirname(os.path.abspath(__file__))
        props = {*functions(os.path.join(here, "props.py")), *functions(os.path.join(self.dir, "props.py"))}

        def one_of(where, what, value, known):
            if value not in known:
                near = difflib.get_close_matches(str(value), [str(k) for k in known], 1)
                bad.append(f"{where}: no {what} {value!r}" + (f"; did you mean {near[0]!r}?" if near else f"; there are: {', '.join(sorted(map(str, known)))}"))

        def fields(where, x, known):
            for k in x:
                if k not in known and not k.startswith("_"):
                    near = difflib.get_close_matches(k, known, 1)
                    odd.append(f"{where}: field {k!r} is not used" + (f"; did you mean {near[0]!r}?" if near else ""))

        def acting(where, x):
            if "pose" in x and not isinstance(x["pose"], list):
                one_of(where, "pose", x["pose"], POSES)
            if "eyes" in x:
                one_of(where, "eyes", x["eyes"], EYES)
            if isinstance(x.get("look"), str):
                one_of(where, "direction or figure to look at:", x["look"], [*LOOKS, *self.cast])
            if isinstance(x.get("brow"), str):
                one_of(where, "brow", x["brow"], BROWS)
            if isinstance(x.get("hold"), dict):
                one_of(where, "prop", x["hold"].get("t"), props)
            elif x.get("hold") not in (None, "torch", "nothing"):
                bad.append(f"{where}: hold takes \"torch\", \"nothing\" or a prop such as {{\"t\": \"mug\"}}")
            if "how" in x:
                one_of(where, "way of moving", x["how"], HOW)

        def content(where, x):
            for k in ("content", "wear"):
                if isinstance(x.get(k), dict):
                    one_of(f"{where} {k}", "prop", x[k].get("t"), props)
                    content(f"{where} {k}", x[k])

        fields("the film", self.data, FILM)
        for name, v in self.voices.items():
            fields(f"voice {name}", v, set("sid speed f0 range formant note".split()))

        for name, k in self.cast.items():
            one_of(f"cast {name}", "kind", k.setdefault("kind", "person"), ("person", "blob"))
            fields(f"cast {name}", k, set("kind shape top hair glasses dress label mouth lum scale voice note".split()))
            one_of(f"cast {name}", "shape", k.get("shape", "gumdrop"), SHAPES)
            one_of(f"cast {name}", "top", k.get("top", "antenna"), TOPS)
            one_of(f"cast {name}", "hair", k.get("hair", "tuft"), HAIR)
            one_of(f"cast {name}", "voice", k.setdefault("voice", "SMALL" if k["kind"] == "blob" else "MAN"), self.voices)
        if not self.scenes:
            bad.append("no scenes")
        seen = set()
        for n, s in enumerate(self.scenes):
            sid = s.setdefault("id", f"scene{n + 1}")
            if sid in seen:
                bad.append(f"two scenes are called {sid}")
            seen.add(sid)
            fields(sid, s, SCENE)
            one_of(sid, "music", s.setdefault("music", "pulse"), MUSIC)
            one_of(sid, "\"in\"", s.get("in", "cut"), ("cut", "whip", "dark"))
            one_of(sid, "\"out\"", s.get("out", "cut"), ("cut", "iris", "dark"))
            for i, l in enumerate(s.setdefault("lines", [])):
                where = f"{sid} line {i + 1}"
                fields(where, l, LINE)
                l["id"] = f"{sid}_{i + 1}"
                if not l.get("say"):
                    bad.append(f"{where}: no \"say\"")
                one_of(where, "speaker", l.setdefault("who", "narrator"), ["narrator", *self.cast])
                l["_voice"] = self.cast[l["who"]]["voice"] if l["who"] in self.cast else self.data.get("narrator", "NARRATOR")
                if isinstance(l.get("voice"), str):
                    one_of(where, "voice", l["voice"], self.voices)
            for i, a in enumerate(s.setdefault("figures", [])):
                where = f"{sid} figure {i + 1} ({a.get('who')})"
                one_of(where, "figure in the cast called", a.get("who"), self.cast)
                fields(where, a, FIGURE)
                acting(where, a)
                content(where, a)
                now = {k: a.pop(k) for k in MOVES if k in a}     # a jump, nod or shock right at the start
                a.setdefault("do", [])
                if now:
                    a["do"].insert(0, {"at": 0, **now})
                for e in a["do"]:
                    fields(f"{where} do", e, FIGURE_DO)
                    acting(f"{where} do at {e.get('at', 0)}", e)
                    content(f"{where} do at {e.get('at', 0)}", e)
            for i, p in enumerate(s.setdefault("props", [])):
                where = f"{sid} prop {i + 1} ({p.get('t')})"
                one_of(where, "prop", p.get("t"), props)
                content(where, p)
                p.setdefault("do", [])
            for k in ("figures", "props"):
                for i, a in enumerate(s[k]):
                    for f in ("enter", "exit"):
                        one_of(f"{sid} {k} {i + 1}", f, a.get(f, "cut"), ENTER)
            for k in ("camera", "light", "alarm", "notes", "sfx"):
                if isinstance(s.get(k), dict):
                    s[k] = [s[k]]
                for i, e in enumerate(s.get(k, [])):
                    fields(f"{sid} {k} {i + 1}", e, {"camera": CAMERA, "light": LIGHT, "alarm": ALARM, "notes": NOTES, "sfx": SFX}[k])
            if isinstance(s.get("text"), dict):
                fields(f"{sid} text", s["text"], {"y", "size", "big"})
        for o in odd:
            print("  note:", o)
        if bad:
            raise FilmError("film.json needs fixing:\n  - " + "\n  - ".join(bad))

    def load_props(self):
        """import the built-in props and the film's own, and note fields a prop does not know"""
        import importlib.util
        from . import props
        path = os.path.join(self.dir, "props.py")
        if getattr(self, "_own", False):
            return props.PROPS
        if os.path.exists(path):
            spec = importlib.util.spec_from_file_location("film_props", path)
            spec.loader.exec_module(importlib.util.module_from_spec(spec))
        self._own = True

        def look(where, p):
            if not isinstance(p, dict) or p.get("t") not in props.PROPS:
                return
            known = PROP | set(props.PROPS[p["t"]]["defaults"])
            for x in [p, *({k: v for k, v in e.items() if k not in PROP_DO} for e in p.get("do", []))]:
                for k in x:
                    if k not in known and not k.startswith("_"):
                        near = difflib.get_close_matches(k, known, 1)
                        print(f"  note: {where} {p['t']}: field {k!r} is not used; " + (f"did you mean {near[0]!r}?" if near else "it has " + ", ".join(sorted(props.PROPS[p["t"]]["defaults"]))))
            look(where, p.get("content"))
        for s in self.scenes:
            for p in s["props"]:
                look(s["id"], p)
            for a in s["figures"]:
                for x in [a, *a["do"]]:
                    look(f"{s['id']} {a['who']}", x.get("hold"))
                    look(f"{s['id']} {a['who']}", x.get("wear"))
        return props.PROPS

    def lines(self):
        return [(s, l) for s in self.scenes for l in s["lines"]]

    def all_text(self):
        """every character that can appear on screen"""
        got = []

        def walk(x):
            if isinstance(x, str):
                got.append(x)
            elif isinstance(x, dict):
                for k, v in x.items():
                    if k not in ("t", "at", "out", "who", "look", "pose", "eyes", "music", "id", "tts", "note") and not k.startswith("_"):
                        walk(v)
            elif isinstance(x, list):
                for v in x:
                    walk(v)
        for s in self.scenes:
            for k in ("lines", "props", "notes", "figures"):
                walk(s.get(k, []))
        walk([k.get("label", "") for k in self.cast.values()])
        p = os.path.join(self.dir, "props.py")
        if os.path.exists(p):
            with open(p, encoding="utf8") as f:
                got.append("".join(c for c in f.read() if ord(c) > 0x2e7f))
        return "".join(got)

    # ---------- time, in seconds from the start of the film
    def schedule(self):
        import soundfile as sf
        t, warn = 0.0, []
        for s in self.scenes:
            s["_a"] = t
            at = t + s.get("head", 0.35)
            for i, l in enumerate(s["lines"]):
                path = os.path.join(self.build, "voice", l["id"] + ".wav")
                if not os.path.exists(path):
                    raise FilmError(f"no voice for {l['id']}; run the voice step first")
                x, sr = sf.read(path)
                at = t + float(l["at"]) if isinstance(l.get("at"), (int, float)) else at + (l.get("gap", 0.25) if i else l.get("gap", 0))
                l["_a"], l["_z"] = at, at + len(x) / sr
                n = sr // FPS
                l["_env"] = [round(float(min(1, np.sqrt((x[k * n:(k + 1) * n] ** 2).mean()) / 0.18)), 2) for k in range(math.ceil(len(x) / n))]
                l["_on"] = [at + v for v in letters(x, sr, l["say"])]
                at = l["_z"]
            end = max([l["_z"] for l in s["lines"]], default=t + 1) + s.get("tail", 0.45)
            t = math.ceil(end / self.beat - 1e-6) * self.beat                    # scenes change on a beat
            s["_z"] = t
        self.total = round(t * FPS)
        for s in self.scenes:
            for k in ("camera", "light", "alarm", "notes", "sfx"):
                for e in s.get(k, []):
                    self._cues(s, k, e, warn)
            for k in ("figures", "props"):
                for a in s[k]:
                    self._cues(s, a.get("who") or a.get("t"), a, warn)
                    for e in a["do"]:
                        self._cues(s, f"{a.get('who') or a.get('t')} do", e, warn)
                        self._inner(s, e.get("hold"), warn)
                        self._inner(s, e.get("wear"), warn)
                    self._inner(s, a.get("hold"), warn)
                    self._inner(s, a.get("wear"), warn)
                    self._inner(s, a, warn)
        for w in warn:
            print("  note:", w)
        return self

    def _inner(self, s, p, warn):
        """what a prop contains, and what a figure holds, can change over time too"""
        while isinstance(p, dict):
            for e in p.get("do", []):
                if "_at" not in e:
                    self._cues(s, f"{p.get('t')} do", e, warn)
            p = p.get("content")

    def _cues(self, s, where, e, warn):
        e["_at"] = self.cue(s, e.get("at", 0), where)
        e["_out"] = self.cue(s, e["out"], where) if "out" in e else None
        if e["_at"] > s["_z"] - 0.05:
            warn.append(f"{s['id']} {where}: {e.get('at')!r} is after the scene has ended")

    def cue(self, s, c, where=""):
        """1.5 = that many seconds into the scene. "L2" line 2 starts, "L2.end" it ends, "L2.3" its third phrase, "L2:證據" the moment those
        words are said, "end" the cut. All take + or - seconds"""
        if isinstance(c, (int, float)):
            return s["_a"] + c
        m = re.fullmatch(r"\s*(?:L(\d+)(?:\.(end|\d+)|:(.+?))?|(end))\s*([+-]\s*[\d.]+)?\s*", str(c))
        if not m:
            raise FilmError(f"{s['id']} {where}: cannot read the cue {c!r}; use 1.5, \"L1\", \"L1.end\", \"L1.2\", \"L1:字\", \"L1+0.3\" or \"end-0.5\"")
        off = float(m[5].replace(" ", "")) if m[5] else 0.0
        if m[4]:
            return s["_z"] + off
        n = int(m[1]) - 1
        if not 0 <= n < len(s["lines"]):
            raise FilmError(f"{s['id']} {where}: cue {c!r}, but the scene has {len(s['lines'])} line(s)")
        l = s["lines"][n]
        if m[2] == "end":
            return l["_z"] + off
        flat = "".join(ch for ch in l["say"] if ch.isalnum())
        if m[3]:
            i = flat.find("".join(ch for ch in m[3] if ch.isalnum()))
            if i < 0:
                raise FilmError(f"{s['id']} {where}: cue {c!r}, but line {n + 1} is {l['say']!r}")
            return l["_on"][i] + off
        if m[2]:
            parts, p = split(l["say"]), int(m[2]) - 1
            if not 0 <= p < len(parts):
                raise FilmError(f"{s['id']} {where}: cue {c!r}, but that line has {len(parts)} phrase(s)")
            return l["_on"][sum(len([ch for ch in q if ch.isalnum()]) for q in parts[:p])] + off
        return l["_a"] + off

    def loud(self, who, t):
        """0-1: how loudly this figure is speaking"""
        for s in self.scenes:
            if s["_a"] <= t < s["_z"]:
                for l in s["lines"]:
                    if l["who"] == who and l["_a"] <= t < l["_z"]:
                        return l["_env"][min(len(l["_env"]) - 1, int((t - l["_a"]) * FPS))]
        return 0.0

    def table(self):
        print(f"{self.total / FPS:.1f} s, {len(self.scenes)} scenes")
        for s in self.scenes:
            hold = f", {s['_z'] - s['lines'][-1]['_z']:.2f} s after the last word" if s["lines"] else ""
            print(f"{s['_a']:6.2f}  {s['id']:<10} {s['_z'] - s['_a']:5.2f} s{hold}  {s['music']}")
            for i, l in enumerate(s["lines"]):
                print(f"          L{i + 1} {l['_a'] - s['_a']:5.2f}-{l['_z'] - s['_a']:5.2f}  {l['who']}: {l['say']}")


BREAK = re.compile(r"[，。！？、；：!?;…]+\s*|[,.:]+(?!\d)\s*|(?<=[\u4e00-\u9fff])\s+(?=[\u4e00-\u9fff])")


def split(text):
    return [p for p in BREAK.split(text) if p and any(c.isalnum() for c in p)]


def letters(x, sr, say):
    """the second (inside the line) at which each letter is spoken. Punctuation says roughly where the pauses are, silences say exactly where"""
    w = int(0.01 * sr)
    e = np.array([np.sqrt((x[i:i + w] ** 2).mean()) for i in range(0, max(1, len(x) - w), w)])
    on = np.where(e > 0.03)[0]
    first, last = (on[0] / 100, on[-1] / 100) if len(on) else (0.0, len(e) / 100)
    gaps, i = [], 0
    while i < len(e):
        if e[i] <= 0.03:
            j = i
            while j < len(e) and e[j] <= 0.03:
                j += 1
            if i > 3 and j < len(e) - 3:
                gaps.append((i / 100, j / 100))
            i = j
        else:
            i += 1

    def weight(ch):                                              # latin letters are read much faster than Chinese ones
        return 1.0 if ord(ch) > 0x2e7f else 0.45 if ch.isalpha() else 0.9
    parts = [[c for c in p if c.isalnum()] for p in split(say)]
    size = [sum(map(weight, p)) for p in parts]
    total, spans, a, seen = sum(size) or 1, [], first, 0.0
    for k, p in enumerate(parts):
        seen += size[k]
        if k == len(parts) - 1:
            spans.append((a, last))
            break
        guess = first + (last - first) * seen / total
        near = [((z - y) - abs(z - guess) * 0.2, y, z) for y, z in gaps if abs(z - guess) < 0.3 * (last - first) and y > a + 0.05]
        y, z = max(near)[1:] if near else (guess, guess)
        spans.append((a, max(a + 0.02, y)))
        a = z
    got = []
    for p, (a, z), n in zip(parts, spans, size):
        at = a
        for c in p:
            got.append(round(at, 3))
            at += (z - a) * weight(c) / n
    return got or [first]
