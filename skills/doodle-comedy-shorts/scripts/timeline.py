#!/usr/bin/env python3
"""Real line durations -> frame timeline (+ subtitle PNGs + audio copied into the Remotion project).

  python3 timeline.py --script script.json --voice voice/ --project film/

Never place pictures on a fixed beat and squeeze the voice in afterwards: every scene change,
subtitle and punch-in later hangs off startF / commaF / end computed here from the audio itself.
"""
import argparse, json, os, re, subprocess, sys, tempfile
import numpy as np, soundfile as sf
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import font as find_font

def pause_split(path):
    s, sr = sf.read(path); w = int(0.02 * sr)
    e = np.array([np.sqrt((s[i:i + w] ** 2).mean()) for i in range(0, len(s) - w, w)])
    sil = e < 0.015; best = None; i = 0
    while i < len(sil):
        if sil[i]:
            j = i
            while j < len(sil) and sil[j]: j += 1
            if i > 5 and j < len(sil) - 5 and j - i >= 4 and (best is None or j - i > best[1] - best[0]): best = (i, j)
            i = j
        else: i += 1
    return best[1] * w / sr if best else None

def lufs(path):
    log = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True, errors="replace").stderr
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", log)
    return float(m[-1]) if m else None

def louder(files, target=-15.0):
    """One gain for all lines, so the film is as loud as phones expect (raw speech is about 8 dB too quiet)."""
    try:
        parts = [sf.read(f, always_2d=True) for f in files]; sr = parts[0][1]
        tmp = os.path.join(tempfile.mkdtemp(), "all.wav"); sf.write(tmp, np.concatenate([p[0].mean(1) for p in parts if p[1] == sr]), sr)
        now = lufs(tmp)
    except FileNotFoundError:
        print("ffmpeg not found: voice volume left as it is"); return 1.0
    return 10 ** ((target - now) / 20) if now and now > -60 else 1.0

def limit(x, knee=0.7):
    """soft limiter: everything below the knee is untouched, peaks bend instead of clipping"""
    a = np.abs(x); return np.where(a > knee, np.sign(x) * (knee + (0.95 - knee) * np.tanh((a - knee) / (0.95 - knee))), x)

def subtitle_png(text, path, font):
    f = ImageFont.truetype(font, 62); im = Image.new("RGBA", (1080, 160), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    w = d.textlength(text, font=f)
    if w > 1000: f = ImageFont.truetype(font, int(62 * 1000 / w))
    d.text((540, 80), text, font=f, fill="white", anchor="mm", stroke_width=7, stroke_fill="black"); im.save(path)

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--script", required=True); ap.add_argument("--voice", required=True); ap.add_argument("--project", required=True)
    ap.add_argument("--fps", type=int, default=30)
    a = ap.parse_args()
    sc = json.load(open(a.script, encoding="utf8")); L = sc["lines"]
    D = json.load(open(os.path.join(a.voice, "durs.json"), encoding="utf8"))["lines"]
    for d in D: d["file"] = os.path.join(a.voice, os.path.basename(d["file"]))      # works from any folder
    assert len(D) == len(L), f"{len(D)} voice files for {len(L)} lines - regenerate the missing ones"
    gap, lead, tail = sc.get("gap", 0.25), sc.get("lead", 0.3), sc.get("tail", 1.6)
    font = find_font()
    pub = os.path.join(a.project, "public"); os.makedirs(os.path.join(pub, "voice"), exist_ok=True); os.makedirs(os.path.join(pub, "img"), exist_ok=True)
    t = lead; out = []; FPS = a.fps; gain = louder([d["file"] for d in D])
    for k, (l, d) in enumerate(zip(L, D)):
        if k > 0: t += gap + L[k - 1].get("beat", 0)
        sub = l.get("sub") or re.sub(r"[，、]", " ", l["tts"]).rstrip("。：").strip().replace("：", " ")
        cs = pause_split(d["file"]); parts = re.split("[，：]", l["tts"].rstrip("。？，：！"))
        if len(parts) > 1:
            est = d["dur"] * len(parts[0]) / max(1, len("".join(parts)))
            if cs is None or abs(cs - est) > 0.3: cs = est
        else: cs = None
        s, sr = sf.read(d["file"]); sf.write(os.path.join(pub, "voice", f"line{k:02d}.wav"), limit(s * gain), sr)
        subtitle_png(sub, os.path.join(pub, "img", f"sub{k}.png"), font)
        out.append({"i": k, "shot": l["shot"], "sub": sub, "start": round(t, 3), "dur": d["dur"], "audio": f"voice/line{k:02d}.wav",
                    "startF": round(t * FPS), "durF": round(d["dur"] * FPS), "commaF": round((t + cs) * FPS) if cs else None})
        t += d["dur"]
    total = round(t + tail + L[-1].get("beat", 0), 2)
    os.makedirs(os.path.join(a.project, "src"), exist_ok=True)
    json.dump({"fps": FPS, "total": total, "totalF": round(total * FPS), "lines": out}, open(os.path.join(a.project, "src", "timeline.json"), "w", encoding="utf8"), ensure_ascii=False, indent=0)
    print(f"{len(out)} lines, speech ends {t:.2f}s, video {total:.2f}s ({int(total//60)}:{total%60:04.1f})")

if __name__ == "__main__":
    main()
