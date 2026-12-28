#!/usr/bin/env python3
"""Per-line narration with a switchable engine.

  python3 tts.py --script script.json --out voice/ [--engine auto|gemini|kokoro] [--only 3,7] [--env-file path/.env]

auto   = Gemini if a GEMINI_API_KEY is found (env var or .env), otherwise local Kokoro (free).
Each line becomes voice/lineNN.wav, trimmed by loudness (RMS) so the file starts where speech starts;
voice/durs.json holds the real durations that drive the whole timeline.
Gemini usage is logged to voice/usage.json and an estimated cost is printed. The key is never printed.
"""
import argparse, base64, io, json, os, sys, time
import numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gemini_key import load_key, redact
from paths import KOKORO

# Gemini API price list, paid tier, gemini-3.8-flash-tts (checked 2026-12-22 on aistudio.google.com/docs/pricing).
# Through 2026-12-31: $0.50 / 1M text in, $9.00 / 1M audio out. From 2027-01-01: $1.00 / $18.00. Free tier: no charge.
PRICE = {"in": 0.50, "out": 9.00, "in_2027": 1.00, "out_2027": 18.00}

def trim(s, sr, thr=0.012, lead=0.03, tail=0.06):
    if s.ndim > 1: s = s.mean(1)
    w = int(0.01 * sr)
    e = np.array([np.sqrt((s[i:i + w] ** 2).mean()) for i in range(0, max(1, len(s) - w), w)])
    idx = np.where(e > thr)[0]
    if len(idx) == 0: return s
    return s[max(0, idx[0] * w - int(lead * sr)):min(len(s), (idx[-1] + 1) * w + int(tail * sr))]

def gemini_synth(text, key, model, voice, style):
    import requests
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
    part = {"text": text}
    if style: part["speech_metadata"] = {"style": style}
    body = {"contents": [{"role": "user", "parts": [part]}],
            "generationConfig": {"responseModalities": ["AUDIO"], "speechConfig": {"voiceConfig": {"voice": voice}}}}
    for attempt in range(8):
        r = requests.post(url, headers={"x-goog-api-key": key, "Content-Type": "application/json"}, json=body, timeout=120)
        if r.status_code == 200:
            j = r.json(); p = j["candidates"][0]["content"]["parts"][0]["inlineData"]
            raw = base64.b64decode(p["data"])
            if raw[:4] == b"RIFF": s, sr = sf.read(io.BytesIO(raw), dtype="float32")
            else: s = np.frombuffer(raw, dtype="<i2").astype(np.float32) / 32768; sr = 24000
            return s, sr, j.get("usageMetadata", {})
        if r.status_code in (429, 500, 503):
            time.sleep(20 * (attempt + 1)); continue
        try: msg = r.json().get("error", {}).get("message", "")
        except Exception: msg = r.text[:200]
        raise RuntimeError(redact(f"Gemini HTTP {r.status_code}: {msg[:200]}", key))
    raise RuntimeError("Gemini: gave up after retries")

class Kokoro:
    def __init__(self, model_dir, sid, speed):
        import sherpa_onnx, opencc
        M = model_dir.rstrip("/") + "/"
        cfg = sherpa_onnx.OfflineTtsConfig(model=sherpa_onnx.OfflineTtsModelConfig(
            kokoro=sherpa_onnx.OfflineTtsKokoroModelConfig(model=M + "model.int8.onnx", voices=M + "voices.bin", tokens=M + "tokens.txt",
                data_dir=M + "espeak-ng-data", dict_dir=M + "dict", lexicon=M + "lexicon-us-en.txt," + M + "lexicon-zh.txt"), num_threads=4),
            rule_fsts=M + "phone-zh.fst," + M + "date-zh.fst," + M + "number-zh.fst", max_num_sentences=1)
        self.tts = sherpa_onnx.OfflineTts(cfg); self.t2s = opencc.OpenCC("t2s"); self.sid = sid; self.speed = speed
    def synth(self, text, speed=None):
        a = self.tts.generate(self.t2s.convert(text), sid=self.sid, speed=speed or self.speed)
        return np.array(a.samples, dtype=np.float32), a.sample_rate

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--script", required=True); ap.add_argument("--out", required=True)
    ap.add_argument("--engine", default="auto", choices=["auto", "gemini", "kokoro", "files"], help="files: line00.wav, line01.wav ... are already in --out (your own recording, or the qwen-voice skill)")
    ap.add_argument("--only", default=""); ap.add_argument("--env-file", action="append", default=[])
    a = ap.parse_args()
    sc = json.load(open(a.script, encoding="utf8")); lines = sc["lines"]; v = sc.get("voice", {})
    only = {int(x) for x in a.only.split(",") if x}
    os.makedirs(a.out, exist_ok=True)
    key = load_key(a.env_file) if a.engine in ("auto", "gemini") else ""
    engine = "files" if a.engine == "files" else "gemini" if key else "kokoro"
    if a.engine == "gemini" and not key: sys.exit("No GEMINI_API_KEY found (env var or .env). Refusing to fall back because --engine gemini was given.")
    print(f"engine: {engine}" + (" (key found, value hidden)" if key else ""))
    kok = None
    if engine == "kokoro" and not os.path.exists(os.path.join(KOKORO, "model.int8.onnx")): sys.exit(f"voice model not found in {KOKORO}: run scripts/setup_env.sh first")
    if engine == "kokoro":
        kok = Kokoro(KOKORO, int(v.get("kokoro_sid", 60)), float(v.get("kokoro_speed", 1.06)))
    uf = os.path.join(a.out, "usage.json"); usage = json.load(open(uf)) if os.path.exists(uf) else {"calls": []}
    for i, l in enumerate(lines):
        if only and i not in only: continue
        if engine == "files":
            if not os.path.exists(os.path.join(a.out, f"line{i:02d}.wav")): sys.exit(f"{a.out}/line{i:02d}.wav is not there: {l['tts']}")
            continue
        if engine == "gemini":
            s, sr, u = gemini_synth(l["tts"], key, v.get("gemini_model", "gemini-3.8-flash-tts"), v.get("gemini_voice", "Charon"), l.get("style", v.get("gemini_style", "")))
            usage["calls"].append({"i": i, "in": u.get("promptTokenCount", 0), "out": u.get("candidatesTokenCount", 0)}); json.dump(usage, open(uf, "w"))
        else:
            s, sr = kok.synth(l["tts"], l.get("kokoro_speed"))
        s = trim(s, sr); sf.write(os.path.join(a.out, f"line{i:02d}.wav"), s, sr)
        print(i, round(len(s) / sr, 2), l["tts"], flush=True)
    durs = []
    for i in range(len(lines)):
        p = os.path.join(a.out, f"line{i:02d}.wav")
        if os.path.exists(p):
            s, sr = sf.read(p); durs.append({"i": i, "file": p, "dur": round(len(s) / sr, 3)})
    json.dump({"engine": engine, "lines": durs}, open(os.path.join(a.out, "durs.json"), "w", encoding="utf8"), indent=0)
    print("total speech", round(sum(d["dur"] for d in durs), 1), "s over", len(durs), "lines")
    if usage["calls"]:
        ti = sum(c["in"] for c in usage["calls"]); to = sum(c["out"] for c in usage["calls"])
        print(f"Gemini tokens so far in {a.out}: text {ti}, audio {to} -> ~US${ti*PRICE['in']/1e6+to*PRICE['out']/1e6:.3f} (paid tier, 2026 price; "
              f"~US${ti*PRICE['in_2027']/1e6+to*PRICE['out_2027']/1e6:.3f} from 2027-01-01; free tier: 0)")

if __name__ == "__main__":
    main()
