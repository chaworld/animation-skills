"""story.json: the shots in order, what is written over them, what is heard. Everything has a time that hangs on a shot, so shots can grow and shrink."""
import json
import os
import re
import sys

FPS, W, H = 24, 1080, 1920
SHOT = {"id", "sec", "what", "draw", "place", "clip", "in", "native", "crop", "image", "motion", "still", "note"}
TOP = {"title", "seed", "look", "cast", "shots", "captions", "sfx", "ambience", "music", "voice", "cover", "never", "ending"}
CAPTION = {"at", "for", "text", "sub", "x", "y", "size", "tone"}
SFX = {"at", "s", "gain", "pan"}
PART = {"from", "to", "mood"}
BED = {"from", "to", "s", "gain"}
VOICE = {"at", "file", "gain"}
COVER = {"at", "text", "sub", "y", "tone", "size"}


def stop(text):
    raise SystemExit("story.json: " + text)


class Story:
    def __init__(self, folder):
        self.dir = os.path.abspath(folder)
        path = os.path.join(self.dir, "story.json")
        if not os.path.exists(path):
            raise SystemExit(f"no story.json in {folder}; start with: python make.py new {folder}")
        try:
            with open(path, encoding="utf-8-sig") as f:
                self.d = d = json.load(f)
        except json.JSONDecodeError as e:
            stop(f"line {e.lineno}: {e.msg}")
        self.words(d, TOP, "the film")
        self.build, self.out = os.path.join(self.dir, "build"), os.path.join(self.dir, "out")
        for p in (self.build, self.out):
            os.makedirs(p, exist_ok=True)
        self.told = set()
        self.title, self.seed, self.shots = d.get("title", ""), d.get("seed", 7), d.get("shots") or stop("no shots")
        at, seen = 0, set()
        for i, s in enumerate(self.shots):
            self.words(s, SHOT, f"shot {s.get('id', i + 1)}")
            s["id"] = str(s.get("id", f"{i + 1:02d}"))
            if s["id"] in seen or not re.fullmatch(r"[A-Za-z0-9_]+", s["id"]):
                stop(f"shot id {s['id']!r}: every id once, only letters, digits and _")
            seen.add(s["id"])
            if not 0.3 <= float(s.get("sec", 0)) <= 15:
                stop(f"shot {s['id']}: \"sec\" must be between 0.3 and 15 seconds")
            if s.get("draw") and not s["draw"].isidentifier():
                stop(f"shot {s['id']}: \"draw\" is the name of a function in shots.py")
            s["n"], s["a"] = round(s["sec"] * FPS), at
            at += s["n"]
        self.frames, self.sec = at, at / FPS
        self.lists = {k: d.get(k) or [] for k in ("captions", "sfx", "ambience", "music", "voice")}
        for k, words in (("captions", CAPTION), ("sfx", SFX), ("ambience", BED), ("music", PART), ("voice", VOICE)):
            for i, x in enumerate(self.lists[k]):
                self.words(x, words, f"{k}[{i}]")
                if "at" in words:
                    x["_a"] = self.when(x.get("at"), f"{k}[{i}]")
                else:
                    x["_a"] = self.when(x.get("from", 0), f"{k}[{i}]")
                    x["_z"] = self.when(x["to"], f"{k}[{i}]") if "to" in x else None
        for i, c in enumerate(self.lists["captions"]):
            c["_z"] = c["_a"] + float(c.get("for", 0) or stop(f"captions[{i}]: \"for\" says how many seconds it stays"))
        for a in ("music", "ambience"):
            v = self.lists[a]
            for x, y in zip(v, v[1:] + [None]):
                if x["_z"] is None:
                    x["_z"] = y["_a"] if y and a == "music" else self.sec
        self.cover = d.get("cover") or {}
        self.words(self.cover, COVER, "the cover")
        self.cover["_a"] = self.when(self.cover.get("at", 0), "the cover")

    @staticmethod
    def words(x, known, where):
        if not isinstance(x, dict):
            stop(f"{where} must be {{...}}")
        wrong = [k for k in x if k not in known and not k.startswith("_")]
        if wrong:
            stop(f"{where}: I do not know {', '.join(map(repr, wrong))}; I know {', '.join(sorted(known))}")

    def when(self, cue, where="a time"):
        """12.5 = seconds of the film; "03" = where shot 03 starts; "03+0.8"; "03.end-0.5"; "end-1" """
        if isinstance(cue, (int, float)):
            return float(cue)
        m = re.fullmatch(r"\s*([A-Za-z0-9_]+?)(\.end)?\s*([+-]\s*[\d.]+)?\s*", str(cue))
        if m:
            more, s = float((m[3] or "0").replace(" ", "")), next((s for s in self.shots if s["id"] == m[1]), None)
            if s:
                return (s["a"] + (s["n"] if m[2] else 0)) / FPS + more
            if m[1] == "end":
                return self.sec + more
        if m:
            stop(f"{where}: there is no shot {m[1]!r}; shots: {', '.join(s['id'] for s in self.shots)}")
        stop(f"{where}: {cue!r} is not a time. Write \"03+0.8\", \"03.end-0.5\", \"end-1\" or seconds")

    def shot(self, t):
        return next((s for s in reversed(self.shots) if s["a"] / FPS <= t + 1e-6), self.shots[0])

    def clip(self, s):
        """the file of a shot that came from a video model: my-film/clips/<name>*.mp4"""
        name, d = s.get("clip"), os.path.join(self.dir, "clips")
        if not name or not os.path.isdir(d):
            return None
        plain = lambda x: re.sub(r"[^a-z0-9]+", "_", x.lower()).strip("_")
        files = [f for f in sorted(os.listdir(d)) if f.lower().endswith((".mp4", ".mov", ".webm"))]
        hit = [f for f in files if f == name or os.path.splitext(f)[0] == name] or [f for f in files if plain(f).startswith(plain(name))]
        if len(hit) > 1:
            stop(f"shot {s['id']}: several clips begin with {name!r}: {', '.join(hit)}. Write the whole file name")
        return os.path.join(d, hit[0]) if hit else None

    def source(self, s, drawn=False):
        """where the picture of a shot comes from right now: clip, drawing, still picture, or only its description. drawn: count shots that can be drawn"""
        if self.clip(s):
            return "clip", self.clip(s)
        if s.get("draw") and (drawn or os.path.exists(os.path.join(self.build, "drawn", s["id"] + ".mp4"))):
            return "draw", s["draw"]
        still = s.get("still") and os.path.join(self.dir, s["still"])
        if still and os.path.exists(still):
            return "still", still
        return "card", None

    def texts(self):
        out = [self.title]
        for c in self.lists["captions"] + [self.cover]:
            out += [c.get("text", ""), c.get("sub", "")]
        return "".join(out) + "".join(s.get("what", "") + s["id"] for s in self.shots)

    def check(self):
        """everything that would otherwise stop the film after the long part"""
        import ast

        from . import cut, music, sound
        for k, names in (("sfx", sound.KIT), ("ambience", sound.BEDS)):
            for i, x in enumerate(self.lists[k]):
                if x.get("s") not in names:
                    stop(f"{k}[{i}]: {x.get('s')!r}; I know {', '.join(names)}")
        for i, x in enumerate(self.lists["music"]):
            if x.get("mood") not in (*music.MOODS, "none"):
                stop(f"music[{i}]: mood {x.get('mood')!r}; I know {', '.join(music.MOODS)}, none")
        for x in self.lists["voice"]:
            if not os.path.isfile(os.path.join(self.dir, x.get("file", ""))):
                stop(f"voice file {x.get('file')!r} is not there")
        if self.d.get("ending", "fade") not in ("fade", "cut"):
            stop('"ending" is "fade" (half a second into paper) or "cut"')
        for s in self.shots:
            if self.clip(s):
                cut.picture(self, s)
        path, todo = os.path.join(self.dir, "shots.py"), [s for s in self.shots if self.source(s, True)[0] == "draw"]
        if todo and os.path.exists(path):
            with open(path, encoding="utf8") as f:
                tree = ast.parse(f.read(), "shots.py")
            have = {n.name for n in tree.body if isinstance(n, ast.FunctionDef)}
            places = next((n.value for n in tree.body if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "PLACES"), None)
            places = {k.value for k in places.keys if isinstance(k, ast.Constant)} if isinstance(places, ast.Dict) else None
            for s in todo:
                if s["draw"] not in have:
                    stop(f"shot {s['id']}: shots.py has no function {s['draw']}")
                if places and s.get("place") not in places:
                    stop(f"shot {s['id']}: place {s.get('place')!r} is not in PLACES of shots.py ({', '.join(sorted(places))})")

    def table(self):
        kind = {"clip": "clip", "draw": "drawn", "still": "still picture", "card": "only a card so far"}
        for s in self.shots:
            how = self.source(s)[0]
            how = kind[how] if how == "draw" or not s.get("draw") else "not drawn yet"
            print(f"  {s['id']:>4}  {s['a'] / FPS:5.1f}-{(s['a'] + s['n']) / FPS:5.1f} s  {s['sec']:4.1f} s  {how:<18} {s.get('what', '')}")
        print(f"  {len(self.shots)} shots, {self.sec:.1f} s")
        if self.sec > 90:
            print("  note: longer than 90 seconds; a story without narration rarely holds that long")
        for s in self.shots:
            if s["sec"] > 6:
                print(f"  note: shot {s['id']} lasts {s['sec']} s; most hold 2 to 5")
        for c in self.lists["captions"]:
            n = len(re.sub(r"\W", "", c.get("text", "")))
            if n / max(0.1, c["_z"] - c["_a"]) > 7 and re.search(r"[\u3400-\u9fff]", c.get("text", "")):
                print(f"  note: {c['text']!r} is hard to read in {c['_z'] - c['_a']:.1f} s")
            if self.d.get("ending", "fade") == "fade" and self.sec - 0.5 < c["_z"] < self.sec and c["_z"] - c["_a"] < 1.5:
                print(f"  note: {c['text']!r} ends inside the last half second, while the film fades out")
            if c["_z"] > self.sec + 0.01:
                print(f"  note: {c.get('text')!r} would stay longer than the film")


def tell(*a):
    print(*a, flush=True)
    sys.stdout.flush()
