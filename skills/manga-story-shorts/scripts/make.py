#!/usr/bin/env python3
"""Make a manga-style story film from story.json. Every shot is either drawn here (shots.py: 3D figures turned into ink) or a clip from a video model.

  python make.py doctor                   say what is installed and what is missing
  python make.py new     my-film          start from the bundled example, shots drawn here
  python make.py new     my-film --clips  the same story, prepared for clips from a video model
  python make.py plan    my-film          the shots, their times, and what each is made of so far
  python make.py look    my-film 01+1 03  drawn shots: pictures at these moments (nothing given: the middle of every shot)
  python make.py look    my-film 04 --full the same as single pictures in full size, in my-film/stills/
  python make.py strip   my-film 03       drawn shots: the whole movement, six pictures a second
  python make.py draw    my-film 03 04    draw these shots in full (nothing given: all that are missing or changed)
  python make.py prompts my-film          clips: writes prompts.md, the sheet to work through on the video model's page
  python make.py clips   my-film          clips: finds them, measures them, one sheet per clip to look for things that vanish
  python make.py cut     my-film          the film from what is there now; shots without a picture show their description
  python make.py all     my-film          draw what is missing, cut, check; the film is my-film/out/final.mp4
"""
import json
import os
import re
import shutil
import sys
import time

sys.dont_write_bytecode = True                               # keep the skill folder clean
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("NUMBA_CACHE_DIR", os.path.join(os.environ.get("ANIMATION_SKILLS_CACHE") or os.path.join(os.path.expanduser("~"), ".cache", "animation-skills"), "numba"))


def doctor():
    import importlib.util
    from mangafilm.music import soundfont
    bad = 0
    for mod, why in (("numpy", "everything"), ("PIL", "captions"), ("fontTools", "fonts"), ("soundfile", "sound"), ("scipy", "sound"), ("mido", "music")):
        if importlib.util.find_spec(mod) is None:
            bad += 1
            print(f"  missing: {mod} ({why})")
    for exe in ("ffmpeg", "ffprobe"):
        if not shutil.which(exe):
            bad += 1
            print(f"  missing: {exe}")
    if not (shutil.which("fluidsynth") and soundfont()):
        print("  optional: FluidSynth with a General MIDI sound font is not installed; the built-in synthesiser will play the music")
    print("  ready to cut" if not bad else f"  {bad} thing(s) to install; see references/setup.md")
    three = [m for m in ("bpy", "numba", "skimage", "cv2", "OpenEXR") if importlib.util.find_spec(m) is None]
    print("  ready to draw shots" if not three else f"  drawing shots here needs also: {', '.join(three)} (pip install -r requirements-draw.txt, Python {'3.13' if sys.version_info[:2] == (3, 13) else '3.13; this is ' + sys.version.split()[0]})")
    return bad


def new(folder, clips):
    if os.path.exists(os.path.join(folder, "story.json")):
        raise SystemExit(f"{folder} already has a story.json")
    os.makedirs(folder, exist_ok=True)
    src = os.path.join(HERE, "..", "assets", "example")
    if not clips:
        for n in ("story.json", "shots.py"):
            shutil.copy(os.path.join(src, n), folder)
        print(f"  {folder} holds a copy of the example: story.json (shots, words, sound) and shots.py (who does what). Rewrite both, then: python make.py look {folder}")
        return
    with open(os.path.join(src, "story.json"), encoding="utf8") as f:
        text = re.sub(r'"draw": "[^"]*", "place": "[^"]*"', lambda m: '"clip": ' + m[0].split('"draw": ')[1].split(",")[0], f.read())
    json.loads(text)
    with open(os.path.join(folder, "story.json"), "w", encoding="utf8") as f:
        f.write(text)
    os.makedirs(os.path.join(folder, "clips"), exist_ok=True)
    print(f"  {folder}/story.json holds the example story without pictures. Rewrite it, then: python make.py cut {folder} (a draft with cards), python make.py prompts {folder}")


def moment(story, cue):
    t = story.when(cue)
    s = story.shot(t)
    return s, min(s["n"] - 1, max(0, round(t * 24) - s["a"]))


def main():
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"):
        raise SystemExit(__doc__)
    cmd, flags, rest = a[0], [x for x in a[1:] if x.startswith("--")], [x for x in a[1:] if not x.startswith("--")]
    if cmd == "doctor":
        raise SystemExit(1 if doctor() else 0)
    if cmd not in ("new", "plan", "look", "strip", "draw", "prompts", "clips", "cut", "all") or not rest:
        raise SystemExit(__doc__)
    if cmd == "new":
        return new(rest[0], "--clips" in flags)
    from mangafilm.story import Story
    began, story, rest = time.time(), Story(rest[0]), rest[1:]
    drawn = [s for s in story.shots if story.source(s, True)[0] == "draw"]
    if cmd in ("plan", "draw", "cut", "all"):
        story.check()
    if cmd == "plan":
        return story.table()
    if cmd == "prompts":
        from mangafilm import prompts
        return prompts.write(story)
    if cmd == "clips":
        from mangafilm import cut
        return cut.check_clips(story)
    if cmd in ("look", "strip"):
        from mangafilm import draw
        if not drawn:
            raise SystemExit("no shot is drawn here; for clips use: python make.py clips")
        known = [s["id"] for s in story.shots]
        clips = [i for i in known if i not in [s["id"] for s in drawn]]
        if cmd == "look":
            at = [moment(story, x) for x in rest] or [(s, s["n"] // 2) for s in drawn]
            wrong = sorted({s["id"] for s, _ in at if s["id"] in clips})
            if wrong:
                raise SystemExit(f"not drawn here: {', '.join(wrong)}; for clips use: python make.py clips")
            if "--full" in flags:
                return draw.look(story, at, 1.0, "", 1, keep=True)
            return draw.look(story, at, 0.5 if len(at) <= 4 else 0.3, "look.jpg", 6)
        for x in rest:
            if x not in known or x in clips:
                raise SystemExit(f"{x}: " + ("not drawn here; for clips use: python make.py clips" if x in clips else f"no such shot; drawn shots: {', '.join(s['id'] for s in drawn)}"))
        pick = [s for s in drawn if s["id"] in rest] or drawn[:1]
        return draw.look(story, [(s, i) for s in pick for i in range(0, s["n"], 4)], 0.2, f"strip_{'_'.join(s['id'] for s in pick)}.jpg", 9)
    if cmd in ("draw", "all"):
        from mangafilm import draw
        print("[draw]", flush=True)
        unknown = [x for x in rest if x not in [s["id"] for s in story.shots]]
        if unknown:
            raise SystemExit(f"no shot {', '.join(unknown)}")
        if not draw.make(story, rest):
            print("  nothing to draw")
        if cmd == "draw":
            return
    from mangafilm import cut, fonts, qa, sound
    print("[words]", flush=True)
    fonts.fetch(story)
    story.table()
    print("[sound]", flush=True)
    mix = sound.mix(story)
    print("[cut]", flush=True)
    path = cut.make(story, mix)
    print(f"  {path}\n[checks]", flush=True)
    qa.run(story, path)
    print(f"done in {(time.time() - began) / 60:.1f} min")


if __name__ == "__main__":
    main()
