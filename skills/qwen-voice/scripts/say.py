#!/usr/bin/env python3
"""Speak lines with Qwen3-TTS on this computer: one WAV per line, checked by a speech recogniser, spoken again when it was misread.

  python say.py doctor                             what is installed and what is missing
  python say.py setup [0.6b|1.7b]                  download the model and the recogniser (once; 2.6 GB or 4.6 GB)
  python say.py voices                             the voices
  python say.py text lines.txt -o out              one line of text = one file; or a JSON list [{"id": "a1", "text": "...", "voice": "...", "style": "...", "tts": "..."}]
  python say.py film my-film --voice Serena        all lines of a film.json (or script.json) of this plugin, into my-film/voice/

  --voice NAME        voice for every line (default Serena)
  --map A=Vivian,B=Uncle_Fu   a voice for each speaker of the film ("who", "v" or the voice name in film.json; NARRATOR is who speaks without a name)
  --model 0.6b|1.7b   default 0.6b; 1.7b is calmer, follows --style, and needs about 11 GB of memory
  --style "像跟朋友聊天一样，轻松、自然"    how to say it, only with 1.7b
  --speed 1.1         faster or slower at the same pitch (needs ffmpeg)
  --only a1,a3        only these lines
  --tries 3 --min 0.95    how often a line below this score is spoken again
  --seed 2            another reading; with --only for single lines. Good takes stay on the next run
  --replace           also speak lines whose file came from somewhere else (another program, a recording)
  --batch 6           lines spoken together; smaller needs less memory
  --device auto       cpu, cuda or mps; auto takes cuda if there is one, otherwise cpu
  --language Chinese  or English Japanese Korean German French Russian Portuguese Spanish Italian (the check by ear works for Chinese and English)

Voice, map, style, model, speed and language are remembered in the folder with the files, so a later run needs none of them.
"""
import argparse
import contextlib
import difflib
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

sys.dont_write_bytecode = True
CACHE = os.environ.get("ANIMATION_SKILLS_CACHE") or os.path.join(os.path.expanduser("~"), ".cache", "animation-skills")
MODELS = {"0.6b": ("Qwen/Qwen3-TTS-12Hz-0.6B-CustomVoice", "85e237c12c027371202489a0ec509ded67b5e4b5"), "1.7b": ("Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice", "0c0e3051f131929182e2c023b9537f8b1c68adfe")}
ASR = os.path.join(CACHE, "sherpa-onnx-paraformer-zh-small-2024-03-09")
ASR_URL = "https://github.com/k2-fsa/sherpa-onnx/releases/download/asr-models/sherpa-onnx-paraformer-zh-small-2024-03-09.tar.bz2"
VOICES = {"Serena": "warm, gentle young woman", "Vivian": "bright, slightly edgy young woman", "Uncle_Fu": "seasoned man, low and mellow", "Dylan": "young man, Beijing accent", "Eric": "lively man, Sichuan accent",
          "Ryan": "energetic man (English)", "Aiden": "sunny American man (English)", "Ono_Anna": "light Japanese woman (Japanese)", "Sohee": "warm Korean woman (Korean)"}
LANGUAGES = ("Chinese", "English", "Japanese", "Korean", "German", "French", "Russian", "Portuguese", "Spanish", "Italian")
SR = 48000


def folder(model):
    return os.path.join(CACHE, "qwen3-tts-" + model)


def stop(text):
    raise SystemExit("say.py: " + text)


def doctor(model="0.6b"):
    import importlib.util
    bad = 0
    for mod, why in (("torch", "the model"), ("qwen_tts", "the model"), ("soundfile", "sound files"), ("scipy", "sound"), ("opencc", "traditional characters"), ("sherpa_onnx", "the check by ear"), ("pypinyin", "the check by ear")):
        if importlib.util.find_spec(mod) is None:
            bad += 1
            print(f"  missing: {mod} ({why}); pip install -r requirements.txt")
    have = [m for m in MODELS if os.path.exists(os.path.join(folder(m), "ready"))]
    if not have:
        bad += 1
        print("  missing: the voice model; python say.py setup")
    if not os.path.exists(os.path.join(ASR, "tokens.txt")):
        bad += 1
        print("  missing: the recogniser; python say.py setup")
    if not shutil.which("ffmpeg"):
        print("  optional: ffmpeg, only for --speed and for turning the files into other formats")
    print(f"  models here: {', '.join(have) or 'none'}")
    print("  ready" if not bad else f"  {bad} thing(s) to do; see references/setup.md")
    return bad


def setup(model):
    if model not in MODELS:
        stop(f"model {model!r}: 0.6b or 1.7b")
    import tarfile
    import urllib.request
    from huggingface_hub import snapshot_download
    os.makedirs(CACHE, exist_ok=True)
    if not os.path.exists(os.path.join(ASR, "tokens.txt")):
        print("  downloading the recogniser, 75 MB", flush=True)
        tmp = ASR + ".part"
        with urllib.request.urlopen(ASR_URL) as r, open(tmp, "wb") as f:
            shutil.copyfileobj(r, f)
        with tarfile.open(tmp) as t:
            t.extractall(CACHE, filter="data")
        os.unlink(tmp)
    d, (repo, rev) = folder(model), MODELS[model]
    if not os.path.exists(os.path.join(d, "ready")):
        print(f"  downloading {repo}", flush=True)
        snapshot_download(repo, revision=rev, local_dir=d)       # continues where it stopped
        with open(os.path.join(d, "ready"), "w") as f:
            f.write(rev)
    doctor()


# ---------- what is to be said ----------
def read_json(path):
    with open(path, encoding="utf-8-sig") as f:
        try:
            return json.load(f)
        except json.JSONDecodeError as e:
            stop(f"{path}, line {e.lineno}: {e.msg}")


def from_text(path):
    if not os.path.isfile(path):
        stop(f"no file {path}")
    if path.lower().endswith(".json"):
        d = read_json(path)
        d = d.get("lines") if isinstance(d, dict) else d
        if not isinstance(d, list) or not all(isinstance(l, dict) and "id" in l and ("text" in l or "tts" in l) for l in d):
            stop(f'{path} must be a list of {{"id": "a1", "text": "..."}}')
        return [{**l, "id": str(l["id"])} for l in d]
    with open(path, encoding="utf-8-sig") as f:
        return [dict(id=f"{i:02d}", text=t.strip()) for i, t in enumerate((t for t in f.read().splitlines() if t.strip()), 1)]


def from_film(film):
    """the lines of a film, with the names under which the film engines look for them"""
    path = next((p for p in (os.path.join(film, n) for n in ("film.json", "script.json")) if os.path.isfile(p)), None)
    d = read_json(path) if path else stop(f"no film.json or script.json in {film}")
    parts, name = (d["scenes"], "scene") if "scenes" in d else (d["shots"], "shot") if "shots" in d else (None, None)
    if parts is None:
        if not isinstance(d.get("lines"), list):
            stop(f"{path} has no scenes, shots or lines")
        return [dict(id=f"line{i:02d}", text=l.get("sub") or l["tts"], tts=l["tts"], who="NARRATOR") for i, l in enumerate(d["lines"])]
    out, cast = [], d.get("cast") if isinstance(d.get("cast"), dict) else {}
    for k, s in enumerate(parts):
        for i, l in enumerate(s.get("lines", [])):
            who = l.get("v") or l.get("who") or "NARRATOR"
            own = l.get("voice") if isinstance(l.get("voice"), str) else cast.get(who, {}).get("voice") or (d.get("narrator") if who == "NARRATOR" else None)
            out.append(dict(id=f"{s.get('id', f'{name}{k + 1}')}_{i + 1}", text=l["say"], tts=l.get("tts", l["say"]), who="NARRATOR" if who.lower() == "narrator" else who, also=own))
    return out


def prepare(lines, a, clean):
    if not lines:
        stop("there is nothing to say")
    pairs = [x.split("=", 1) for x in a.map.split(",") if x]
    if any(len(x) != 2 for x in pairs):
        stop("--map looks like this: --map NARRATOR=Serena,P=Vivian")
    roles, known, used = dict(pairs), {v.lower(): v for v in VOICES}, set()
    for l in lines:
        l["text"] = clean(str(l.get("text", "")))
        l["tts"] = clean(str(l.get("tts") or l["text"]))
        if not l["tts"]:
            stop(f"line {l['id']} is empty")
        if not re.fullmatch(r"[\w\-]+", l["id"]):
            stop(f"id {l['id']!r} becomes a file name: letters, digits, _ and - only")
        role = next((r for r in (l.get("who"), l.get("also")) if r in roles), None)
        used.update((l.get("who"), l.get("also")))
        v = (l.get("voice") if a.command == "text" else None) or roles.get(role) or a.voice
        l["voice"] = known.get(str(v).lower()) or stop(f"voice {v!r}: I know {', '.join(VOICES)}")
        l["style"] = l.get("style", a.style)
        if l["style"] and a.model != "1.7b":
            stop("a style is only understood by --model 1.7b")
    if set(roles) - used:
        names = sorted({f"{l.get('who') or '-'}" + (f" (or {l['also']})" if l.get("also") else "") for l in lines})
        stop(f"--map: nobody here is called {', '.join(sorted(set(roles) - used))}; speakers: {', '.join(names)}")
    if len({l["id"] for l in lines}) != len(lines):
        stop("two lines have the same id")
    only = {x for x in a.only.split(",") if x}
    if only - {l["id"] for l in lines}:
        stop(f"--only: no line {', '.join(sorted(only - {l['id'] for l in lines}))}; lines: {', '.join(l['id'] for l in lines)}")
    return [l for l in lines if not only or l["id"] in only]


# ---------- speaking ----------
@contextlib.contextmanager
def hush():
    """the official package talks about sox and flash-attention, which are not needed here; if loading fails, its words are shown"""
    with tempfile.TemporaryFile() as t, contextlib.redirect_stdout(io.StringIO()):
        sys.stderr.flush()
        keep = os.dup(2)
        os.dup2(t.fileno(), 2)
        try:
            yield
        except BaseException:
            t.seek(0)
            os.write(keep, t.read())
            raise
        finally:
            os.dup2(keep, 2)
            os.close(keep)


def load(a):
    import numpy as np
    d = folder(a.model)
    if not os.path.exists(os.path.join(d, "ready")):
        stop(f"model {a.model} is not here yet: python say.py setup {a.model}")
    with hush():
        import torch
        import transformers
        from qwen_tts import Qwen3TTSModel
    transformers.logging.set_verbosity_error()
    dev = a.device if a.device != "auto" else "cuda" if torch.cuda.is_available() else "cpu"
    flags = open("/proc/cpuinfo").read() if os.path.exists("/proc/cpuinfo") else ""
    half = dev == "cuda" or (dev == "cpu" and "amx_bf16" in flags)
    if dev == "cpu":
        torch.set_num_threads(os.cpu_count())
    kind = torch.bfloat16 if half else torch.float32             # int8 was tried: faster, but it misreads words
    more = {} if dev == "cpu" else {"device_map": dev}
    with hush():
        m = Qwen3TTSModel.from_pretrained(d, dtype=kind, attn_implementation="sdpa", **more)
    m.model.speech_tokenizer.model.to(torch.float32)

    def speak(lines, seed):
        torch.manual_seed(seed)
        most = int(12.5 * (3 + 0.45 * max(len(l["read"]) for l in lines)))       # 12.5 steps a second; a line that uses them all has not found its end
        w, sr = m.generate_custom_voice(text=[l["read"] for l in lines], speaker=[l["voice"] for l in lines], language=[a.language] * len(lines), instruct=[l["style"] for l in lines], max_new_tokens=most)
        return [(np.asarray(x, np.float64), sr, len(x) / sr * 12.5 > most - 2) for x in w]
    print(f"  {a.model} on {dev}, {'bf16' if half else 'f32'}", flush=True)
    return speak


def tidy(x, sr, speed):
    """silence off both ends, every line equally loud, 48 kHz; pauses inside a line stay"""
    import numpy as np
    from scipy.signal import resample_poly
    level = lambda y, w: np.sqrt(np.convolve(y ** 2, np.ones(w) / w, "same") + 1e-12)
    if speed != 1:
        f = ["-f", "f32le", "-ar", str(sr), "-ac", "1"]
        r = subprocess.run(["ffmpeg", "-v", "error", *f, "-i", "-", "-af", f"atempo={speed}", *f, "-"], input=x.astype("<f4").tobytes(), capture_output=True)
        if r.returncode:
            stop("ffmpeg could not change the speed: " + r.stderr.decode()[-300:])
        x = np.frombuffer(r.stdout, "<f4").astype(np.float64)
    e = level(x, int(sr * 0.01))
    on = np.where(e > max(0.006, e.max() * 0.03))[0]
    if len(on) == 0:
        return np.zeros(SR // 10)
    x = x[max(0, on[0] - int(0.02 * sr)):on[-1] + int(0.12 * sr)]
    y = resample_poly(x, SR // np.gcd(SR, sr), sr // np.gcd(SR, sr))
    e = level(y, int(SR * 0.03))
    y = y * 0.1 / np.sqrt((y[e > 0.1 * e.max()] ** 2).mean())
    y *= min(1, 0.89 / np.abs(y).max())
    n = int(0.01 * SR)
    y[:n] *= np.linspace(0, 1, n)
    y[-n:] *= np.linspace(1, 0, n)
    return y


def numbers(t):
    """the two ways a number may be read aloud in Chinese: digit by digit, or as an amount"""
    d = "零一二三四五六七八九"
    each = re.sub(r"\d", lambda m: d[int(m[0])], t)

    def amount(m):
        n = int(m[0])
        if n >= 10000:
            return m[0]
        out = "".join(d[int(c)] + u for c, u in zip(m[0].lstrip("0").rjust(4, "0"), "千百十 "))
        out = re.sub("零[千百十]", "零", out).strip()
        out = re.sub("零+", "零", out).strip("零") or "零"
        return out[1:] if out.startswith("一十") else out
    return {each, re.sub(r"\d+", amount, t), re.sub(r"\d+", lambda m: "".join(d[int(c)] for c in m[0]) if len(m[0]) == 4 else amount(m), t)}


class Ear:
    """a small recogniser writes down what it hears; compared by sound, so homophones count as right. It does not hear tones."""

    def __init__(self):
        import sherpa_onnx
        self.asr = sherpa_onnx.OfflineRecognizer.from_paraformer(paraformer=ASR + "/model.int8.onnx", tokens=ASR + "/tokens.txt", num_threads=2)

    @staticmethod
    def sound(t):
        from pypinyin import lazy_pinyin
        out = []
        for run in re.findall(r"[a-z0-9]+|[\u3400-\u9fff]+", t.lower()):
            out += list(run) if run.isascii() else lazy_pinyin(run)
        return out

    def __call__(self, x, *texts):
        import numpy as np
        from scipy.signal import resample_poly
        s = self.asr.create_stream()
        s.accept_waveform(16000, resample_poly(x, 1, 3).astype(np.float32))
        self.asr.decode_stream(s)
        h = s.result.text
        return max(difflib.SequenceMatcher(None, self.sound(n), self.sound(h), autojunk=False).ratio() for t in texts for n in {t} | numbers(t)), h


def mark(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()[:16]


REMEMBER = dict(voice="Serena", map="", style="", model="0.6b", speed=1.0, language="Chinese")


def recall(a, out):
    """what was chosen for this folder last time counts until something else is said"""
    path, old = os.path.join(out, "say.json"), {}
    if os.path.exists(path):
        old = read_json(path)
    for k, default in REMEMBER.items():
        if getattr(a, k) is None:
            setattr(a, k, old.get(k, default))
    now = {k: getattr(a, k) for k in REMEMBER}
    if old and any(old.get(k) != REMEMBER[k] for k in REMEMBER):
        print("  " + ", ".join(f"{k} {v}" for k, v in now.items() if v != REMEMBER[k] or k == "voice"))
    return lambda: json.dump(now, open(path, "w", encoding="utf8"), ensure_ascii=False, indent=1)


def run(lines, a, out):
    import numpy as np
    import opencc
    import soundfile as sf
    keep = recall(a, out)
    a.language = next((x for x in LANGUAGES if x.lower() == a.language.lower()), None) or stop(f"language {a.language!r}: I know {', '.join(LANGUAGES)}")
    if not 0.5 <= a.speed <= 2:
        stop("--speed goes from 0.5 to 2")
    if a.speed != 1 and not shutil.which("ffmpeg"):
        stop("--speed needs ffmpeg")
    cc = opencc.OpenCC("tw2s")                                   # the model reads simplified characters more safely; only the shapes change, not the words
    lines = prepare(lines, a, lambda t: re.sub(r"[\[\]|]", "", t).strip())
    raw = os.path.join(out, ".takes")                            # the takes as the model spoke them: another speed needs no new reading
    os.makedirs(raw, exist_ok=True)
    log = os.path.join(out, "times.json")
    done = read_json(log) if os.path.exists(log) else {}
    path = lambda l: os.path.join(out, l["id"] + ".wav")
    todo, faster, theirs = [], [], []

    def note():
        with open(log, "w", encoding="utf8") as f:
            json.dump(done, f, ensure_ascii=False, indent=1)

    for l in lines:
        l["key"] = hashlib.sha256(json.dumps([MODELS[a.model][1], a.language, l["tts"], l["voice"], l["style"]], ensure_ascii=False).encode()).hexdigest()[:16]
        mine, there = done.get(l["id"], {}), [p for p in (os.path.join(out, l["id"] + e) for e in (".wav", ".flac", ".mp3")) if os.path.exists(p)]
        if there and not a.replace and (there[0] != path(l) or mine.get("file") != mark(there[0])):
            theirs.append(there[0])
        elif not there or mine.get("key") != l["key"] or a.replace and mine.get("file") != mark(there[0]) or a.seed not in (None, mine.get("seed")):
            todo.append(l)
        elif mine.get("speed") != a.speed:
            faster.append(l)
    print(f"  {len(lines)} lines, {len(todo)} to speak" + (f", {len(faster)} only to change in speed" if faster else ""), flush=True)
    if theirs:
        print(f"  not made by this program, so left alone: {', '.join(os.path.basename(p) for p in theirs)}. To speak these too: --replace")
    keep()

    def finish(l, x, sr):
        y = tidy(x, sr, a.speed)
        sf.write(path(l), y, SR, subtype="PCM_16")
        for e in (".flac", ".mp3"):
            if a.replace and os.path.exists(os.path.join(out, l["id"] + e)):
                os.replace(os.path.join(out, l["id"] + e), os.path.join(raw, "old_" + l["id"] + e))
        return y

    for l in faster:
        x, sr = sf.read(os.path.join(raw, l["id"] + ".flac"))
        y = finish(l, x, sr)
        done[l["id"]].update(speed=a.speed, seconds=round(len(y) / SR, 2), file=mark(path(l)))
        note()
    if todo:
        ear = Ear() if a.language in ("Chinese", "English") and os.path.exists(os.path.join(ASR, "tokens.txt")) else None
        if not ear:
            print("  nobody listens to this language here, so the lines are not checked")
        speak, spent, best, first, letters = load(a), 0, {}, a.seed or 1, 0
        for l in todo:
            l["read"] = cc.convert(l["tts"]) if a.language == "Chinese" else l["tts"]
        for k in range(a.tries if ear else 1):
            again = sorted((l for l in todo if l["id"] not in best or best[l["id"]][3] or best[l["id"]][1] < a.min), key=lambda l: len(l["read"]))
            for i in range(0, len(again), a.batch):
                group, t0 = again[i:i + a.batch], time.time()
                here = sum(len(l["read"]) for l in group)
                print(f"  speaking {', '.join(l['id'] for l in group)}" + (f", about {spent / letters * here / 60:.1f} min" if letters else " ..."), flush=True)
                got = speak(group, first + k)
                spent += time.time() - t0
                letters += here
                for l, (x, sr, endless) in zip(group, got):
                    y = tidy(x, sr, a.speed)
                    score, heard = ear(y, cc.convert(l["text"] or l["tts"]), cc.convert(l["tts"])) if ear else (1, "")
                    old = best.get(l["id"])
                    if old is None or (not endless, score) > (not old[3], old[1]):
                        best[l["id"]] = (len(y) / SR, score, heard, endless)
                        sf.write(os.path.join(raw, l["id"] + ".flac"), np.clip(x, -1, 1), sr)
                        finish(l, x, sr)
                        done[l["id"]] = dict(text=l["text"], voice=l["voice"], seconds=round(len(y) / SR, 2), score=round(score, 2) if ear else None, heard=heard, key=l["key"], seed=a.seed or 1, speed=a.speed, file=mark(path(l)))
                        note()
                    b = best[l["id"]]
                    print(f"  {l['id']:>8} {b[0]:5.2f} s  try {k + 1}  " + (f"{b[1]:.2f}  {b[2]}" if ear else "not checked") + ("   <- did not stop" if b[3] else "   <- listen to this one" if b[1] < a.min else ""), flush=True)
        made = sum(b[0] for b in best.values())
        print(f"  {made:.1f} s of voice in {spent:.0f} s ({spent / made:.1f} s for each second)")
        low = [i for i, b in best.items() if b[3] or b[1] < a.min]
        if low:
            print(f"  not sure about: {', '.join(low)}. Listen, or write the words another way in \"tts\", or try --seed {first + a.tries} --only {','.join(low)}")
    made = [sf.read(path(l))[0] for l in lines if os.path.exists(path(l))]
    if made and a.command == "text":
        gap = np.zeros(int(0.35 * SR))
        sf.write(os.path.join(out, "all.wav"), np.concatenate([y.mean(1) if y.ndim > 1 else y for x in made for y in (x, gap)]), SR, subtype="PCM_16")
    print(f"  {out}")


def main():
    if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"):
        raise SystemExit(__doc__)
    p = argparse.ArgumentParser(usage=__doc__)
    p.add_argument("command", choices=("doctor", "setup", "voices", "text", "film"))
    p.add_argument("what", nargs="?")
    p.add_argument("-o", "--out")
    for name in ("voice", "map", "style", "language"):
        p.add_argument("--" + name)
    p.add_argument("--model", choices=MODELS)
    p.add_argument("--speed", type=float)
    p.add_argument("--seed", type=int)
    p.add_argument("--only", default="")
    p.add_argument("--replace", action="store_true")
    p.add_argument("--device", default="auto", choices=("auto", "cpu", "cuda", "mps"))
    for name, kind, default in (("min", float, 0.95), ("tries", int, 3), ("batch", int, 6)):
        p.add_argument("--" + name, type=kind, default=default)
    a = p.parse_args()
    if a.command == "doctor":
        raise SystemExit(1 if doctor() else 0)
    if a.command == "setup":
        return setup(a.what or a.model or "0.6b")
    if a.command == "voices":
        for v, text in VOICES.items():
            print(f"  {v:<9} {text}")
        return
    if not a.what:
        stop(f"{a.command} needs a {'folder' if a.command == 'film' else 'file'}")
    if a.batch < 1 or a.tries < 1:
        stop("--batch and --tries start at 1")
    if a.command == "film":
        if a.out:
            stop("film writes into the film's own folder voice/, where the film skills look; leave out -o")
        run(from_film(a.what), a, os.path.join(a.what, "voice"))
    else:
        run(from_text(a.what), a, a.out or stop("text needs -o folder"))


if __name__ == "__main__":
    main()
