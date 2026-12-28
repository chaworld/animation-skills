"""The edit: every shot to its exact number of frames, words on top, sound underneath, one MP4 for upload, a small one for chat apps, a cover."""
import json
import os
import shutil
import subprocess

from PIL import Image, ImageDraw, ImageFont

from . import draw, fonts
from .story import FPS, H, W, stop, tell

BT = ["-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-movflags", "+faststart"]
LIGHT, DARK, EDGE = (255, 250, 240), (34, 28, 30), (24, 20, 22)
SAFE = (40, 180, 1040, 1560)                                     # phone apps cover the top and, with buttons and description, the bottom


def ff(*a, cwd=None):
    r = subprocess.run(["ffmpeg", "-y", "-hide_banner", "-nostdin", "-loglevel", "error", *map(str, a)], capture_output=True, cwd=cwd)
    if r.returncode:
        raise SystemExit("ffmpeg: " + r.stderr.decode("utf8", "replace")[-1500:])


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,avg_frame_rate:format=duration", "-of", "json", path], capture_output=True, text=True).stdout
    d = json.loads(r or "{}")
    v = next((s for s in d.get("streams", []) if s["codec_type"] == "video"), None) or stop(f"{path} is not a video")
    a, b = map(int, v["avg_frame_rate"].split("/"))
    return dict(w=v["width"], h=v["height"], fps=a / b if b else 0, sec=float(d["format"]["duration"]), sound=any(s["codec_type"] == "audio" for s in d["streams"]))


def words(story, c, path, big=False):
    """one caption as a transparent picture; returns the box it fills"""
    im = Image.new("RGBA", (W, H))
    d, size = ImageDraw.Draw(im), c.get("size", 150 if big else 60)
    x, y, dark = c.get("x", 540), c.get("y", 430 if big else 1380), c.get("tone") == "dark"
    ink, box = (DARK if dark else LIGHT), None
    rows = [(t, "text", size) for t in c.get("text", "").split("|") if t] + [(t, "sub", size * (0.37 if big else 0.75)) for t in c.get("sub", "").split("|") if t]
    for text, key, px in rows:
        f = ImageFont.truetype(fonts.path(story, key), int(px))
        while d.textlength(text, font=f) > 960 and px > 24:
            px *= 0.95
            f = ImageFont.truetype(fonts.path(story, key), int(px))
        y += px * 0.6
        st = 0 if dark else max(3, round(px * 0.095))
        d.text((x, y), text, font=f, fill=ink, anchor="mm", stroke_width=st, stroke_fill=EDGE)
        b = d.textbbox((x, y), text, font=f, anchor="mm", stroke_width=st)
        box = b if box is None else (min(box[0], b[0]), min(box[1], b[1]), max(box[2], b[2]), max(box[3], b[3]))
        y += px * 0.66
    im.save(path)
    if box and (box[0] < SAFE[0] or box[2] > SAFE[2] or box[1] < SAFE[1] or box[3] > SAFE[3]):
        tell(f"  note: {c.get('text') or c.get('sub')!r} leaves the part of the picture that phones keep free (x {SAFE[0]}-{SAFE[2]}, y {SAFE[1]}-{SAFE[3]})")
    return box


def card(story, s, path):
    """stands in for a shot that has no picture yet, so the rhythm can be judged first"""
    im = Image.new("RGB", (W, H), "#e9ddc3")
    d, f, g = ImageDraw.Draw(im), ImageFont.truetype(fonts.path(story, "text"), 200), ImageFont.truetype(fonts.path(story, "text"), 56)
    d.text((540, 620), s["id"], font=f, fill="#8b9a90", anchor="mm")
    row, y = "", 860
    for ch in s.get("what", "") + "\n":
        if ch == "\n" or (d.textlength(row + ch, font=g) > 860 and ch not in "，。、！？,.!? "):
            d.text((110, y), row.strip(), font=g, fill=DARK)
            row, y = "", y + 84
        row += ch if ch != "\n" else ""
    im.save(path)


def picture(story, s):
    """ffmpeg input and filter for the bare picture of a shot"""
    kind, src = story.source(s)
    long = s["n"] / FPS
    fit = f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H}"
    if kind == "clip":
        p, a = probe(src), float(s.get("in", 0))
        if p["sec"] + 0.02 < a + long:
            stop(f"shot {s['id']}: the clip has {p['sec']:.2f} s, but {a} + {long:.2f} s are asked for. Shorten \"sec\" or start earlier with \"in\"")
        part = ""
        if s.get("crop"):                                        # [left, top, width] as parts of the clip, 0 to 1; always 9:16
            try:
                x, y, w = map(float, s["crop"])
            except (TypeError, ValueError):
                stop(f"shot {s['id']}: \"crop\" is [left, top, width], each between 0 and 1")
            pw = w * p["w"]
            ph = pw * H / W
            if min(x, y) < 0 or x + w > 1.001 or y * p["h"] + ph > p["h"] * 1.001 or w <= 0.1:
                stop(f"shot {s['id']}: this crop leaves the clip; with width {w} it is {ph / p['h']:.2f} high, so top may be at most {max(0, 1 - ph / p['h']):.2f} and left {1 - w:.2f}")
            part = f"crop={pw:.0f}:{ph:.0f}:{x * p['w']:.0f}:{y * p['h']:.0f},"
            if pw < 500 and s["id"] not in story.told:
                story.told.add(s["id"])
                tell(f"  note: shot {s['id']} is enlarged {W / pw:.1f} times and will look softer than its neighbours")
        sharp = ",unsharp=5:5:0.35:5:5:0" if part or p["h"] < 1900 else ""
        return ["-i", src], f"fps={FPS},trim=start={max(0, a - 0.0005):.4f},setpts=PTS-STARTPTS,{part}{fit}{sharp}"
    if kind == "draw":
        return ["-i", draw.movie(story, s)], fit
    if kind == "card":
        src = os.path.join(story.build, f"card_{s['id']}.png")
        card(story, s, src)
        return ["-loop", "1", "-framerate", str(FPS), "-i", src], fit
    # a still picture: a slow push in, so the draft is alive
    return ["-loop", "1", "-framerate", str(FPS), "-i", src], f"scale={2 * W}:{2 * H}:force_original_aspect_ratio=increase,crop={2 * W}:{2 * H},zoompan=z='1+0.05*on/{s['n']}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d=1:s={W}x{H}:fps={FPS}"


def make(story, mix, name="final.mp4"):
    parts = os.path.join(story.build, "parts")
    os.makedirs(parts, exist_ok=True)
    caps = story.lists["captions"]
    for i, c in enumerate(caps):
        words(story, c, os.path.join(story.build, f"cap{i:02d}.png"))
    empty = [s["id"] for s in story.shots if story.source(s)[0] == "card"]
    if empty:
        tell(f"  a draft: {len(empty)} of {len(story.shots)} shots show only their description ({', '.join(empty)})")
    for k, s in enumerate(story.shots):
        a, z = s["a"] / FPS, (s["a"] + s["n"]) / FPS
        inp, flt = picture(story, s)
        g = [f"[0:v]{flt},trim=end_frame={s['n']},setpts=N/{FPS}/TB,setsar=1,format=yuv420p[v0]"]
        here = [(i, c) for i, c in enumerate(caps) if c["_a"] < z - 0.02 and c["_z"] > a + 0.02]
        for j, (i, c) in enumerate(here):                        # a caption may run on over the cut
            inp = [*inp, "-loop", "1", "-framerate", str(FPS), "-t", f"{z - a:.4f}", "-i", os.path.join(story.build, f"cap{i:02d}.png")]
            fade = f",fade=t=in:st={c['_a'] - a:.3f}:d=0.16:alpha=1" if c["_a"] >= a else ""
            fade += f",fade=t=out:st={c['_z'] - a - 0.16:.3f}:d=0.16:alpha=1" if c["_z"] < z else ""
            g += [f"[{j + 1}:v]format=rgba{fade}[c{j}]", f"[v{j}][c{j}]overlay=0:0:format=auto:eof_action=pass[v{j + 1}]"]
        last = f"[v{len(here)}]"
        if k == len(story.shots) - 1 and story.d.get("ending", "fade") == "fade":
            g += [f"{last}fade=t=out:st={z - a - 0.5:.3f}:d=0.5:color=0xEFE4CB[vz]"]
            last = "[vz]"
        ff(*inp, "-filter_complex", ";".join(g), "-map", last, "-frames:v", s["n"], "-r", FPS, "-c:v", "libx264", "-preset", "veryfast", "-crf", "10", "-pix_fmt", "yuv420p", os.path.join(parts, f"{k:03d}.mp4"))
    with open(os.path.join(parts, "list.txt"), "w", encoding="ascii") as f:
        f.write("".join(f"file {k:03d}.mp4\n" for k in range(len(story.shots))))
    norm = "loudnorm=I=-14:TP=-1.5:LRA=11"
    log = subprocess.run(["ffmpeg", "-hide_banner", "-nostdin", "-i", mix, "-af", norm + ":print_format=json", "-f", "null", "-"], capture_output=True, text=True, errors="replace").stderr
    m = json.loads(log[log.rindex("{"):log.rindex("}") + 1])
    if "inf" not in m["input_i"]:
        norm += f":measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}:measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true"
    dest, small, cover = (os.path.join(story.out, n) for n in (name, name.replace(".mp4", "-small.mp4"), "cover.jpg"))
    ff("-f", "concat", "-safe", "0", "-i", "list.txt", "-i", mix, "-map", "0:v", "-map", "1:a", "-c:v", "libx264", "-preset", "slow", "-crf", "18", "-maxrate", "14M", "-bufsize", "28M", *BT,
       "-af", norm + ",aresample=48000", "-c:a", "aac", "-b:a", "256k", "-t", f"{story.sec:.4f}", dest, cwd=parts)
    if os.path.getsize(dest) > 18e6:                             # chat and mail apps refuse large files
        kb = int(17e6 * 8 / story.sec / 1000) - 150
        both = ["-i", dest, "-map", "0:v", "-c:v", "libx264", "-preset", "medium", "-b:v", f"{kb}k", "-maxrate", f"{2 * kb}k", "-bufsize", f"{4 * kb}k", "-passlogfile", "p2", *BT]
        ff(*both, "-pass", "1", "-an", "-f", "null", "-", cwd=parts)
        ff(*both, "-map", "0:a", "-pass", "2", "-c:a", "aac", "-b:a", "128k", small, cwd=parts)
        tell(f"  {small}  {os.path.getsize(small) / 1e6:.1f} MB")
    elif os.path.exists(small):
        os.unlink(small)
    make_cover(story, cover)
    return dest


def make_cover(story, dest):
    c = story.cover
    s = story.shot(c["_a"])
    inp, flt = picture(story, s)
    raw = os.path.join(story.build, "cover.png")
    ff(*inp, "-vf", f"{flt},trim=start={c['_a'] - s['a'] / FPS:.4f}", "-frames:v", "1", "-update", "1", raw)
    im = Image.open(raw).convert("RGBA")
    if c.get("text") or story.title:
        top = os.path.join(story.build, "cover_words.png")
        words(story, {"text": story.title, **{k: v for k, v in c.items() if k[0] != "_" and k != "at"}}, top, big=True)
        im.alpha_composite(Image.open(top))
    im.convert("RGB").save(dest, quality=92)
    tell(f"  {dest}")


def check_clips(story):
    """one sheet per clip, five pictures a second: things that vanish, melt or appear can be seen at a glance"""
    import numpy as np
    n = 0
    for s in story.shots:
        path = story.clip(s)
        if not path:
            continue
        n += 1
        p = probe(path)
        a, z = float(s.get("in", 0)), float(s.get("in", 0)) + s["n"] / FPS
        tell(f"  {s['id']}  {os.path.basename(path)}  {p['w']}x{p['h']} {p['fps']:g} fps {p['sec']:.2f} s, used {a:.2f}-{z:.2f} s" + ("" if p["sound"] else ", no sound"))
        if abs(p["w"] / p["h"] - W / H) > 0.01:
            tell("     not 9:16: the sides will be cut off")
        if p["sec"] < z:
            tell("     too short for \"in\" + \"sec\"")
        raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", path, "-vf", "scale=54:96,format=gray", "-f", "rawvideo", "-"], capture_output=True).stdout
        v = np.frombuffer(raw, np.uint8).reshape(-1, 96, 54).astype(float)
        jump = np.abs(np.diff(v, axis=0)).mean((1, 2))
        for i in np.nonzero((jump > 14) & (jump > 5 * np.median(jump) + 1))[0]:
            t = (i + 1) / p["fps"]
            tell(f"     jumps at {t:.2f} s, a cut or a ghost: " + ("INSIDE the part you use; move \"in\" or shorten \"sec\"" if a < t < z else "outside the part you use, fine"))
        d = os.path.join(story.build, "clip")
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(d)
        ff("-i", path, "-vf", "fps=5,scale=200:-2", os.path.join(d, "%04d.png"))
        pics = [Image.open(os.path.join(d, f)) for f in sorted(os.listdir(d))]
        w, h = pics[0].size
        sheet = Image.new("RGB", (9 * (w + 6), -(-len(pics) // 9) * (h + 6)), "#444")
        for i, im in enumerate(pics):
            t, x, y, q = i / 5, i % 9 * (w + 6), i // 9 * (h + 6), ImageDraw.Draw(sheet)
            if a - 0.01 <= t <= z:                               # orange frame: this part is in the film
                q.rectangle([x, y, x + w + 5, y + h + 5], fill="#e8963c")
            sheet.paste(im, (x + 3, y + 3))
            q.rectangle([x + 3, y + 3, x + 40, y + 17], fill="black")
            q.text((x + 6, y + 4), f"{t:.1f} s", fill="white")
        dest = os.path.join(story.out, f"clip_{s['id']}.jpg")
        sheet.save(dest, quality=88)
        tell(f"     {dest}")
    if not n:
        tell("  no clips yet; put the files into the folder clips/ and name each shot's file with \"clip\"")
    for s in story.shots:
        if s.get("clip") and not story.clip(s):
            tell(f"  {s['id']}: no file in clips/ begins with {s['clip']!r}")
