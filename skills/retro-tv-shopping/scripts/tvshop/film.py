"""Load film.json, fill in defaults, check it, and turn beats and voice cues into frames."""
import ast
import difflib
import hashlib
import json
import os
import re

import numpy as np

W, H, FPS = 1080, 1920, 30
TICKER_Y = 1476          # top of the running ticker
# phrases end at punctuation, or at a space between Chinese characters ("5TB 空間" and "3.5" stay whole)
PHRASE = re.compile(r"[，。！？、；：!?;…]+\s*|[,.:]+(?!\d)\s*|(?<=[\u4e00-\u9fff])\s+(?=[\u4e00-\u9fff])")

# Kokoro speaker number, reading speed, then the pitch the voice is moved to.
VOICES = {
    "M": {"sid": 76, "speed": 1.27, "f0": 178, "range": 1.25},                      # excited male host
    "F": {"sid": 11, "speed": 1.20, "f0": 285, "range": 1.20},                      # excited female host
    "LOW": {"sid": 76, "speed": 1.04, "f0": 104, "range": 0.90},                    # deep trailer voice
    "KID": {"sid": 3, "speed": 1.08, "f0": 325, "range": 1.30, "formant": 1.12},    # small character
    "GUEST": {"sid": 58, "speed": 1.17, "f0": 190, "range": 1.25, "formant": 1.08}, # customer
    "FINE": {"sid": 76, "speed": 1.35, "f0": 128, "range": 0.80},                   # mumbled fine print
}

LAYERS = {
    "headline", "text", "ribbon", "strip", "bubble", "seal", "card", "prop", "confetti", "streaks",
    "ring", "flare", "cross", "circle", "particles", "custom",
}
WORDS = {"headline", "text", "ribbon", "strip", "bubble", "seal", "card"}     # layers people have to read
MUSIC = {"groove", "lead", "break", "build", "tension", "lounge", "hum", "stop", "final"}
STYLES = {"gold", "red", "chrome", "blue", "green", "pink", "mint", "cream", "orange"}
LOOKS = {"green", "red", "gold", "orange", "blue", "sky", "purple", "pink", "teal", "cream", "gray", "night",
         "mono", "curtain", "title"}


SHOT_FIELDS = set("id look then music lines layers beats cut cut_out off floor bokeh sfx zoom key note".split())
LINE_FIELDS = set("v say tts at gap gain voice note".split())
LAYER_FIELDS = set("""t at out x y w h rot size color align text style font spin from ring ring_size hit strike count side tail up sub kind
    title rows note mark step bar name args enter exit move talk play wait loop bounce rate phase pace speed curve screen screen_color tint flip
    alpha shadow glow face power n stroke ok sound""".split())


class FilmError(SystemExit):
    pass


def digest(*parts):
    return hashlib.sha1(json.dumps(parts, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:10]


class Film:
    def __init__(self, folder):
        self.dir = os.path.abspath(folder)
        path = os.path.join(self.dir, "film.json")
        if not os.path.exists(path):
            raise FilmError(f"no film.json in {self.dir}")
        try:
            self.data = json.load(open(path, encoding="utf8"))
        except json.JSONDecodeError as e:
            raise FilmError(f"film.json is not valid JSON: {e}")
        self.build = os.path.join(self.dir, "build")
        self.out = os.path.join(self.dir, "out")
        for d in (self.build, self.out):
            os.makedirs(d, exist_ok=True)
        d = self.data
        self.bpm = d.get("bpm", 150)
        self.beat = 60 * FPS / self.bpm
        self.seed = int(d.get("seed", int(digest(d.get("title", "film")), 16) % 10000))
        self.voices = {**VOICES, **d.get("voices", {})}
        self.ticker = d.get("ticker")
        self.shots = d.get("shots", [])
        self._check()

    # ---------- validation: name the shot and the field, so a wrong value is quick to find ----------
    def functions(self, path):
        """{name: argument names} of the top-level functions in a Python file, without running it"""
        if not os.path.exists(path):
            return {}
        tree = ast.parse(open(path, encoding="utf8").read(), path)
        return {f.name: [a.arg for a in f.args.args + f.args.kwonlyargs] for f in tree.body
                if isinstance(f, ast.FunctionDef) and not f.name.startswith("_")}

    def _check(self):
        bad, odd = [], []
        here = os.path.dirname(os.path.abspath(__file__))
        built_in = self.functions(os.path.join(here, "blender", "props.py"))
        built_in.pop("prop", None)
        own = self.functions(os.path.join(self.dir, "props.py"))
        props, custom = {**built_in, **own}, self.functions(os.path.join(self.dir, "shots.py"))

        def fields(where, x, known):
            for k in x:
                if k not in known and not k.startswith("_"):
                    near = difflib.get_close_matches(k, known, 1)
                    odd.append(f"{where}: field {k!r} is not used" + (f"; did you mean {near[0]!r}?" if near else ""))

        def named(where, name, known, what):
            if name not in known:
                near = difflib.get_close_matches(name, known, 1)
                bad.append(f"{where}: no {what} called {name!r}" + (f"; did you mean {near[0]!r}?" if near else f"; there are: {', '.join(sorted(known)) or 'none'}"))

        if self.beat != int(self.beat):
            bad.append(f"bpm {self.bpm}: a beat must be a whole number of frames; use 100, 120, 150 or 180")
        self.beat = int(self.beat)
        if not self.shots:
            bad.append("no shots")
        seen = set()
        for n, s in enumerate(self.shots):
            sid = s.setdefault("id", f"shot{n + 1}")
            if sid in seen:
                bad.append(f"two shots are called {sid}")
            seen.add(sid)
            fields(sid, s, SHOT_FIELDS)
            for look in [s.setdefault("look", "green")] + [c.get("look") for c in s.get("then", [])]:
                if isinstance(look, str) and look not in LOOKS:
                    bad.append(f"{sid}: unknown look {look!r}; choose from {', '.join(sorted(LOOKS))}")
            if s.setdefault("music", "hum" if s["look"] == "mono" else "groove") not in MUSIC:
                bad.append(f"{sid}: unknown music {s['music']!r}; choose from {', '.join(sorted(MUSIC))}")
            for i, l in enumerate(s.setdefault("lines", [])):
                fields(f"{sid} line {i + 1}", l, LINE_FIELDS)
                l["id"] = f"{sid}_{i + 1}"
                if not l.get("say"):
                    bad.append(f"{sid} line {i + 1}: no \"say\"")
                if l.setdefault("v", "M") not in self.voices:
                    bad.append(f"{sid} line {i + 1}: unknown voice {l['v']!r}")
            for i, y in enumerate(s.setdefault("layers", [])):
                where = f"{sid} layer {i + 1} ({y.get('t')})"
                if y.get("t") not in LAYERS:
                    bad.append(f"{where}: unknown layer type; choose from {', '.join(sorted(LAYERS))}")
                    continue
                if y["t"] != "custom":                            # a custom layer may have any fields: its function gets them
                    fields(where, y, LAYER_FIELDS)
                y["_n"] = i
                y.setdefault("at", 0)
                if y["t"] == "headline":
                    y.setdefault("style", "gold")
                    if y["style"] not in STYLES:
                        bad.append(f"{where}: unknown style {y['style']!r}; choose from {', '.join(sorted(STYLES))}")
                    y["_job"] = {"text": y.get("text", ""), "style": y["style"], "font": y.get("font", "han"), "spin": bool(y.get("spin"))}
                    y["_sprite"] = "h_" + digest(y["_job"])
                if y["t"] in ("headline", "text", "ribbon", "strip", "bubble", "seal") and not str(y.get("text", "")).strip() \
                        and "count" not in y:
                    bad.append(f"{where}: no \"text\"")
                if y["t"] in ("prop", "custom") and not y.get("name"):
                    bad.append(f"{where}: no \"name\"")
                if y["t"] == "custom" and y.get("name"):
                    named(where, y["name"], custom, "function in shots.py")
                if y["t"] == "card" and not y.get("rows"):
                    bad.append(f"{where}: no \"rows\"")
                if y["t"] == "prop" and y.get("name"):
                    y["_job"] = {"name": y["name"], "args": y.get("args", {})}
                    y["_sprite"] = self.sprite_id(y["_job"])
                    named(where, y["name"], props, "prop")
                    if "talk" in y and "mouth" in props.get(y["name"], ()):   # a second set of pictures with the mouth open
                        y["_open_job"] = {"name": y["name"], "args": {**y.get("args", {}), "mouth": 0.9}}
                        y["_open"] = self.sprite_id(y["_open_job"])
        for o in odd:
            print("  note:", o)
        if bad:
            raise FilmError("film.json needs fixing:\n  - " + "\n  - ".join(bad))

    def sprite_id(self, job):
        """hash of what is drawn, so only changed objects are rendered again"""
        own = os.path.join(self.dir, "props.py")
        code = open(own, encoding="utf8").read() if os.path.exists(own) else ""
        return f"p_{job['name']}_" + digest(job, code if f"def {job['name']}(" in code else "")

    def lines(self):
        return [(s, l) for s in self.shots for l in s["lines"]]

    def layers(self, *types):
        return [(s, y) for s in self.shots for y in s["layers"] if not types or y["t"] in types]

    def all_text(self):
        """every character that can appear on screen (used to fetch fonts and look for missing glyphs)"""
        out = []

        def walk(x):
            if isinstance(x, str):
                out.append(x)
            elif isinstance(x, dict):
                for k, v in x.items():
                    if k not in ("t", "at", "out", "name", "look", "music", "id", "v", "say", "tts") and not k.startswith("_"):
                        walk(v)
            elif isinstance(x, list):
                for v in x:
                    walk(v)
        for s in self.shots:
            walk(s["layers"])
        walk(self.ticker or {})
        for name in ("props.py", "shots.py"):                       # characters used by the film's own drawing code
            p = os.path.join(self.dir, name)
            if os.path.exists(p):
                out.append("".join(c for c in open(p, encoding="utf8").read() if ord(c) > 0x2e7f))
        return "".join(out)

    # ---------- time ----------
    def schedule(self):
        """place every line, stretch each shot to a whole beat after its last line, resolve all cues to frames"""
        import soundfile as sf
        B, start, warn = self.beat, 0, []
        for s in self.shots:
            s["_from"], t = start, 0.35 * B
            for i, l in enumerate(s["lines"]):
                path = os.path.join(self.build, "voice", l["id"] + ".wav")
                if not os.path.exists(path):
                    raise FilmError(f"no voice for {l['id']}; run the voice step first")
                x, sr = sf.read(path)
                l["_from"] = round(float(l["at"]) * B) if "at" in l else round(t)
                before = s["lines"][i - 1]
                if i and l["_from"] < before["_from"] + before["_dur"]:
                    warn.append(f"{l['id']} was to start at beat {l['at']}, but the line in front of it is longer now; it starts at beat {t / B:.1f}")
                    l["_from"] = round(t)
                l["_dur"] = int(np.ceil(len(x) / sr * FPS))
                l["_env"] = envelope(x, sr, l["_dur"])
                l["_phrases"] = phrases(x, sr, l["say"])
                t = l["_from"] + l["_dur"] + l.get("gap", 0.35) * B
            need = max([l["_from"] + l["_dur"] for l in s["lines"]], default=0) / B + 0.4
            beats = max(int(np.ceil(need)), int(s.get("beats", 2)))
            if "beats" in s and need > s["beats"] + 0.01:
                warn.append(f"{s['id']}: {s['beats']} beats is too short for its lines, using {beats}")
            s["_beats"], s["_dur"] = beats, beats * B
            start += s["_dur"]
        self.total = start
        for s in self.shots:
            for c in s.get("then", []):
                c["_at"] = self.cue(s, c.get("at", 0), "then")
            if "off" in s:
                s["_off"] = self.cue(s, s["off"], "off")
            for x in s.get("sfx", []):
                x["_at"] = self.cue(s, x.get("at", 0), "sfx")
            for y in s["layers"]:
                name = f"layer {y['_n'] + 1} ({y['t']})"
                y["_at"] = self.cue(s, y["at"], name)
                y["_out"] = self.cue(s, y["out"], name) if "out" in y else None
                if "strike" in y:
                    y["_strike"] = self.cue(s, y["strike"], name)
                if y["_at"] >= s["_dur"]:
                    warn.append(f"{s['id']} {name}: appears after the shot has ended")
        for w in warn:
            print("  note:", w)
        return self

    def cue(self, s, c, where=""):
        """2 = beat 2 of the shot; "L1" = first line; "L1.2" = its 2nd phrase; "end-1"; all take +/- beats"""
        if isinstance(c, (int, float)):
            return round(c * self.beat)
        m = re.fullmatch(r"\s*(?:L(\d+)(?:\.(\d+))?|(end))\s*([+-]\s*[\d.]+)?\s*", str(c))
        if not m:
            raise FilmError(f"{s['id']} {where}: cannot read the cue {c!r}; use 2, \"L1\", \"L1.2\", \"L1+0.5\" or \"end-1\"")
        off = float(m[4].replace(" ", "")) * self.beat if m[4] else 0
        if m[3]:
            return round(s["_dur"] + off)
        n = int(m[1]) - 1
        if not 0 <= n < len(s["lines"]):
            raise FilmError(f"{s['id']} {where}: cue {c!r}, but the shot has {len(s['lines'])} line(s)")
        l = s["lines"][n]
        p = int(m[2]) - 1 if m[2] else 0
        if not 0 <= p < len(l["_phrases"]):
            raise FilmError(f"{s['id']} {where}: cue {c!r}, but that line has {len(l['_phrases'])} phrase(s)")
        return round(l["_from"] + (l["_phrases"][p] if m[2] else 0) + off)

    def table(self):
        print(f"{self.total / FPS:.1f} s, {len(self.shots)} shots, 1 beat = {self.beat / FPS:.2f} s")
        for s in self.shots:
            print(f"{s['_from'] / FPS:6.2f}  {s['id']:<10} {s['_beats']:>2} beats  {s['music']}")
            for i, l in enumerate(s["lines"]):
                p = " ".join(f"{(l['_from'] + q) / self.beat:.1f}" for q in l["_phrases"])
                print(f"          L{i + 1} {l['v']:<5} {l['say']}   phrases at beat {p}")


def envelope(x, sr, n):
    w = sr // FPS
    e = [np.sqrt((x[i * w:(i + 1) * w] ** 2).mean()) if i * w < len(x) else 0 for i in range(n)]
    return np.round(np.clip(np.array(e) / 0.16, 0, 1), 2).tolist()


def phrases(x, sr, text):
    """start frame of each phrase. The text says how many there are and roughly where; silences say exactly where"""
    parts = [p for p in PHRASE.split(text) if p and p.strip()]
    want = max(1, len(parts))
    w = int(0.01 * sr)
    e = np.array([np.sqrt((x[i:i + w] ** 2).mean()) for i in range(0, max(1, len(x) - w), w)])
    quiet, gaps, i = e < 0.05, [], 0
    while i < len(e):
        if quiet[i]:
            j = i
            while j < len(e) and quiet[j]:
                j += 1
            if i > 3 and j < len(e) - 3:
                gaps.append((j - i, j))
            i = j
        else:
            i += 1
    size = [max(1, len([c for c in p if c.isalnum()])) for p in parts]
    marks, at, total = [0.0], 0, sum(size)
    for k in range(want - 1):
        at += size[k]
        guess = at / total * len(e)                             # where the comma should be, counted in characters
        near = [(n - abs(j - guess) * 0.2, j) for n, j in gaps if abs(j - guess) < 0.3 * len(e) and j * 0.01 * FPS > marks[-1] + 2]
        marks.append(round((max(near)[1] if near else max(guess, marks[-1] * 100 / FPS + 7)) * 0.01 * FPS, 1))
    return marks
