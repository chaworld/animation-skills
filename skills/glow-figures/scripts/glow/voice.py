"""Free local narration: Kokoro speaks. The narrator keeps the natural voice; characters get their own pitch and body size.
A speech recogniser listens back to every line, so a mispronounced one shows up as a low score."""
import difflib
import json
import os

import numpy as np
import soundfile as sf
from scipy.signal import butter, resample_poly, sosfilt

from .film import digest

CACHE = os.environ.get("ANIMATION_SKILLS_CACHE", os.path.expanduser("~/.cache/animation-skills"))
KOKORO = os.path.join(CACHE, "kokoro-int8-multi-lang-v1_1")
ASR = os.path.join(CACHE, "sherpa-onnx-paraformer-zh-small-2024-03-09")
SR = 48000


def recogniser():
    import sherpa_onnx
    return sherpa_onnx.OfflineRecognizer.from_paraformer(paraformer=ASR + "/model.int8.onnx", tokens=ASR + "/tokens.txt", num_threads=2)


def heard(asr, x, sr, text, cc):
    """0..1: how much of the line a recogniser understands, compared by sound (so homophones count as correct)"""
    from pypinyin import lazy_pinyin
    if sr != 16000:                                             # the recogniser's own rate; it logs a warning for any other
        x = resample_poly(x, 1, sr // 16000)
    s = asr.create_stream()
    s.accept_waveform(16000, x.astype(np.float32))
    asr.decode_stream(s)
    flat = lambda t: [p.replace("ng", "n").lower() for p in lazy_pinyin("".join(c for c in t if c.isalnum()).lower())]
    return difflib.SequenceMatcher(None, flat(cc.convert(text)), flat(s.result.text)).ratio(), s.result.text


def score(asr, x, sr, line, cc):
    """a line with its own "tts" spelling counts as right if either spelling was understood"""
    return max((heard(asr, x, sr, t, cc) for t in {line["say"], line.get("tts", line["say"])}), key=lambda r: r[0])


def rms(x, w):
    return np.sqrt(np.convolve(x ** 2, np.ones(w) / w, "same") + 1e-9)


def tighten(x, sr, longest=0.20):
    """cut silence at both ends and shorten long pauses"""
    e = rms(x, int(sr * 0.01))
    on = np.where(e > 0.010)[0]
    if len(on) == 0:
        return x
    x = x[max(0, on[0] - int(0.015 * sr)):on[-1] + int(0.11 * sr)]
    quiet, keep, i = rms(x, int(sr * 0.02)) < 0.007, np.ones(len(x), bool), 0
    while i < len(x):
        if quiet[i]:
            j = i
            while j < len(x) and quiet[j]:
                j += 1
            if j - i > longest * sr:
                keep[i + int(longest / 2 * sr):j - int(longest / 2 * sr)] = False
            i = j
        else:
            i += 1
    return x[keep].copy()


def repitch(x, sr, v):
    """WORLD vocoder: new median pitch, wider melody, optional smaller-body formants"""
    import pyworld as pw
    f, t = pw.harvest(x, sr, f0_floor=60, f0_ceil=600)
    f = pw.stonemask(x, f, t, sr)
    sp, ap = pw.cheaptrick(x, f, t, sr), pw.d4c(x, f, t, sr)
    on = f > 0
    f2 = f.copy()
    f2[on] = v["f0"] * (f[on] / np.median(f[on])) ** v.get("range", 1)
    a = v.get("formant", 1.0)
    if a != 1:
        n = sp.shape[1]
        ix = np.clip(np.arange(n) / a, 0, n - 1)
        lo = ix.astype(int)
        hi, fr = np.minimum(lo + 1, n - 1), ix - lo
        sp = np.ascontiguousarray(np.exp(np.log(sp[:, lo]) * (1 - fr) + np.log(sp[:, hi]) * fr))
    return pw.synthesize(np.clip(f2, 0, 700), sp, ap, sr)


def close_mic(y):
    """no rumble, a little presence, light compression: somebody talking to one person"""
    y = sosfilt(butter(2, 75, "hp", fs=SR, output="sos"), y)
    y = y + 0.22 * sosfilt(butter(2, [2500, 6000], "bp", fs=SR, output="sos"), y)
    y = y * (np.maximum(rms(y, int(0.03 * SR)), 0.03) / 0.12) ** -0.25
    y = np.tanh(y * 0.12 / np.sqrt((y ** 2).mean()) * 1.2) / 1.2
    k = int(0.012 * SR)
    y[-k:] *= np.linspace(1, 0, k)
    return y


def make(film):
    import opencc
    d = os.path.join(film.build, "voice")
    os.makedirs(d, exist_ok=True)
    log = os.path.join(d, "voice.json")
    done = json.load(open(log, encoding="utf8")) if os.path.exists(log) else {}
    try:
        import warnings
        warnings.filterwarnings("ignore", message="pkg_resources")
        import pyworld  # noqa: F401
        world = True
    except ImportError:
        world = False
        print("  note: pyworld cannot be loaded, so characters keep Kokoro's own pitch (see references/setup.md)")
    jobs = []
    for _, l in film.lines():
        own = l.get("voice", {})
        v = {**film.voices[own if isinstance(own, str) else l["_voice"]], **(own if isinstance(own, dict) else {})}
        key = digest(l.get("tts", l["say"]), v, world)
        if done.get(l["id"], {}).get("key") != key or not os.path.exists(os.path.join(d, l["id"] + ".wav")):
            jobs.append((l, v, key))
    if jobs:
        import sherpa_onnx
        if not os.path.exists(KOKORO + "/model.int8.onnx"):
            raise SystemExit(f"voice model not found in {CACHE}; run: python make.py setup")
        k = KOKORO
        kokoro = sherpa_onnx.OfflineTtsKokoroModelConfig(
            model=k + "/model.int8.onnx", voices=k + "/voices.bin", tokens=k + "/tokens.txt", data_dir=k + "/espeak-ng-data",
            dict_dir=k + "/dict", lexicon=k + "/lexicon-us-en.txt," + k + "/lexicon-zh.txt")
        tts = sherpa_onnx.OfflineTts(sherpa_onnx.OfflineTtsConfig(model=sherpa_onnx.OfflineTtsModelConfig(kokoro=kokoro, num_threads=2)))
        cc, asr = opencc.OpenCC("tw2s"), recogniser() if os.path.exists(ASR) else None
        for l, v, key in jobs:
            g = tts.generate(cc.convert(l.get("tts", l["say"])), sid=v["sid"], speed=v["speed"])
            sr = g.sample_rate
            x = tighten(np.array(g.samples, np.float64), sr)
            y = close_mic(resample_poly(repitch(x, sr, v) if world and "f0" in v else x, SR, sr))
            sf.write(os.path.join(d, l["id"] + ".wav"), y, SR)
            k, text = score(asr, y, SR, l, cc) if asr else (1, "")
            done[l["id"]] = {"key": key, "seconds": round(len(y) / SR, 2), "score": round(k, 2), "heard": text}
            json.dump(done, open(log, "w", encoding="utf8"), ensure_ascii=False, indent=1)
    print(f"  {len(jobs)} line(s) spoken, {len(film.lines()) - len(jobs)} unchanged")
    for _, l in film.lines():
        r = done[l["id"]]
        if r["score"] < 0.8:
            print(f"  check {l['id']}: wrote {l['say']!r}, heard {r['heard']!r} ({r['score']})")
