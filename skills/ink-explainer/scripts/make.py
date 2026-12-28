#!/usr/bin/env python3
"""Make a slow hand-drawn explainer film from one film.json.

  python make.py setup                 download the free voice and speech models (once, about 230 MB)
  python make.py doctor                say what is installed and what is missing
  python make.py new   my-film         start a film from the bundled example
  python make.py plan  my-film         voices + timeline: how long it is, when every line starts
  python make.py stills my-film 3 9.5  look at the film at these seconds (no numbers: one picture per phrase; up to three numbers: large pictures)
  python make.py check my-film         words cut off, objects under the headline or behind the caption
  python make.py strip my-film 3 9.5   every second frame between two moments, to judge a movement
  python make.py all   my-film         everything, then the finished MP4 in my-film/out/final.mp4 and its checks
"""
import os
import shutil
import sys
import time

sys.dont_write_bytecode = True                               # keep the skill folder clean
os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
HERE = os.path.dirname(os.path.abspath(__file__))
MODELS = "https://github.com/k2-fsa/sherpa-onnx/releases/download/"
WANT = {
    "kokoro-int8-multi-lang-v1_1": MODELS + "tts-models/kokoro-int8-multi-lang-v1_1.tar.bz2",
    "sherpa-onnx-paraformer-zh-small-2024-03-09": MODELS + "asr-models/sherpa-onnx-paraformer-zh-small-2024-03-09.tar.bz2",
}


def step(name):
    print(f"[{name}]", flush=True)


def setup():
    import tarfile
    import urllib.request
    from inkfilm.voice import CACHE
    os.makedirs(CACHE, exist_ok=True)
    for name, url in WANT.items():
        if os.path.exists(os.path.join(CACHE, name, "tokens.txt")):
            print(f"  {name}: already here")
            continue
        print(f"  downloading {name} ...", flush=True)
        tmp = os.path.join(CACHE, name + ".part")
        with urllib.request.urlopen(url) as r, open(tmp, "wb") as f:
            shutil.copyfileobj(r, f)
        with tarfile.open(tmp) as t:
            t.extractall(CACHE, filter="data")
        os.unlink(tmp)
    doctor()


def doctor():
    import importlib.util
    from inkfilm.music import soundfont
    from inkfilm.voice import CACHE
    bad = 0
    for mod, why in (("skia", "drawing"), ("sherpa_onnx", "voice"), ("opencc", "voice"), ("pypinyin", "voice check"),
                     ("scipy", "sound"), ("soundfile", "sound"), ("mido", "music"), ("PIL", "pictures"), ("fontTools", "fonts")):
        if importlib.util.find_spec(mod) is None:
            bad += 1
            print(f"  missing: {mod} ({why})")
    if importlib.util.find_spec("pyworld") is None:
        print("  optional: pyworld is not installed; all characters will share one natural voice height")
    for exe in ("ffmpeg", "ffprobe"):
        if not shutil.which(exe):
            bad += 1
            print(f"  missing: {exe}")
    for name in WANT:
        if not os.path.exists(os.path.join(CACHE, name, "tokens.txt")):
            bad += 1
            print(f"  missing: {name}; run: python make.py setup")
    if not (shutil.which("fluidsynth") and soundfont()):
        print("  optional: FluidSynth with a General MIDI sound font is not installed; the built-in synthesiser will play the music")
    print("  ready" if not bad else f"  {bad} thing(s) to install; see references/setup.md")
    return bad


def new(folder):
    if os.path.exists(os.path.join(folder, "film.json")):
        raise SystemExit(f"{folder} already has a film.json")
    os.makedirs(folder, exist_ok=True)
    for name in ("film.json", "props.py"):
        shutil.copy(os.path.join(HERE, "..", "assets", "example", name), folder)
    print(f"  {folder} holds a copy of the example: film.json, and props.py with one object drawn for that film. Rewrite both for your subject, then: python make.py all {folder}")


def main():
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"):
        raise SystemExit(__doc__)
    cmd, rest = a[0], a[1:]
    if cmd == "setup":
        return setup()
    if cmd == "doctor":
        raise SystemExit(1 if doctor() else 0)
    if cmd not in ("new", "plan", "stills", "strip", "check", "all") or not rest:
        raise SystemExit(__doc__)
    if cmd == "new":
        return new(rest[0])
    if cmd == "strip" and len(rest) < 3:
        raise SystemExit("strip needs two times in seconds: python make.py strip my-film 3 5.5")
    from inkfilm import audio, fonts, qa, render, voice
    from inkfilm.film import Film
    began, film = time.time(), Film(rest[0])
    step("fonts")
    lost = fonts.fetch(film)
    step("voice")
    voice.make(film)
    film.schedule()
    step("timeline")
    film.table()
    if cmd == "plan":
        return
    if cmd == "stills":
        step("stills")
        at = [float(x) for x in rest[1:]] or film.moments()
        return render.stills(film, at)
    if cmd == "strip":
        step("strip")
        a, z = float(rest[1]), float(rest[2])
        if z - a > 4:
            print("  only the first 4 seconds; ask for the rest separately")
        return render.stills(film, [a + i / 15 for i in range(min(60, int((z - a) * 15) + 1))], f"strip_{a:g}.jpg", 10, 190)
    if cmd == "check":
        step("check")
        raise SystemExit(1 if qa.layout(film) or lost else 0)
    step("sound")
    audio.mix(film)
    step("picture")
    path = render.make(film)
    step("checks")
    qa.film_facts(path)
    qa.loudness(path)
    qa.silence(path)
    qa.flashes(path)
    qa.understood(film, path)
    qa.layout(film)
    qa.sheets(film, path)
    print(f"done in {(time.time() - began) / 60:.1f} min")


if __name__ == "__main__":
    main()
