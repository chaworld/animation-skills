#!/usr/bin/env python3
"""Audio/visual QA.

  python3 check_av.py lines  --script script.json --voice voice/           # before rendering: ASR each line file
  python3 check_av.py video  --script script.json --project film/ --video out.mp4   # after rendering
      -> speech onset vs planned start for every line, ASR of every line window in the final mix.
A line flagged here is not automatically wrong (onomatopoeia and homophones mis-recognise);
regenerate it only if the transcript is clearly a different word, then listen.
"""
import argparse, difflib, json, os, re, subprocess, sys, tempfile
import numpy as np, soundfile as sf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import ASR

def recognizer():
    import sherpa_onnx
    M = ASR.rstrip("/") + "/"
    return sherpa_onnx.OfflineRecognizer.from_paraformer(paraformer=M + "model.int8.onnx", tokens=M + "tokens.txt", num_threads=4)

def score(rec, s, sr, ref):
    import opencc
    if sr != 16000: s, sr = np.interp(np.arange(0, len(s), sr / 16000), np.arange(len(s)), s), 16000   # the recogniser logs a warning for any other rate
    st = rec.create_stream(); st.accept_waveform(sr, s.astype(np.float32)); rec.decode_stream(st)
    r = re.sub(r"[，。：？！、\s]", "", opencc.OpenCC("t2s").convert(ref)).lower(); h = st.result.text.replace(" ", "").lower()
    return difflib.SequenceMatcher(None, r, h).ratio(), h

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("mode", choices=["lines", "video"])
    ap.add_argument("--script", required=True); ap.add_argument("--voice"); ap.add_argument("--project"); ap.add_argument("--video")
    ap.add_argument("--min", type=float, default=0.6)
    a = ap.parse_args(); L = json.load(open(a.script, encoding="utf8"))["lines"]; rec = recognizer(); flagged = []
    if a.mode == "lines":
        for i, l in enumerate(L):
            s, sr = sf.read(os.path.join(a.voice, f"line{i:02d}.wav"), dtype="float32")
            r, h = score(rec, s if s.ndim == 1 else s.mean(1), sr, l["tts"])
            print(f"{i:3d} {r:.2f} {l['tts']}  heard: {h}")
            if r < a.min: flagged.append((i, round(r, 2), l["tts"], h))
    else:
        TL = json.load(open(os.path.join(a.project, "src", "timeline.json"), encoding="utf8"))
        wav = os.path.join(tempfile.mkdtemp(), "mix.wav"); subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", a.video, "-ac", "1", "-ar", "16000", wav], check=True)
        s, sr = sf.read(wav, dtype="float32"); w = int(0.01 * sr)
        e = np.array([np.sqrt((s[i:i + w] ** 2).mean()) for i in range(0, len(s) - w, w)]); on = e > 0.012
        onsets = [i / 100 for i in range(8, len(on)) if on[i] and not on[i - 8:i].any()]
        offs = [min(onsets, key=lambda o: abs(o - l["start"])) - l["start"] for l in TL["lines"]]
        late = [(i, round(o, 2)) for i, o in enumerate(offs) if abs(o) > 0.1]
        print(f"speech onset vs plan: max {max(map(abs, offs)):.3f}s, mean {np.mean(offs):+.3f}s; lines off by >0.1s: {late}")
        from timeline import lufs
        loud = lufs(a.video); print(f"loudness {loud} LUFS" + ("" if loud and -18 <= loud <= -12 else "  <- phones expect about -14 to -16"))
        for l in TL["lines"]:
            seg = s[int((l["start"] - .05) * sr):int((l["start"] + l["dur"] + .05) * sr)]
            r, h = score(rec, seg, sr, L[l["i"]]["tts"])
            if r < a.min: flagged.append((l["i"], round(r, 2), L[l["i"]]["tts"], h))
    for f in flagged: print("check line", f)
    print(f"{len(L)} lines, {len(flagged)} flagged by ASR (<{a.min})")

if __name__ == "__main__":
    main()
