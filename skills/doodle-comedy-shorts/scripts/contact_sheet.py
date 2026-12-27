#!/usr/bin/env python3
"""Sample a rendered video into contact sheets for looking at every second.

  python3 contact_sheet.py out.mp4 sheets/ [--fps 1] [--per 60]
Each thumbnail is stamped with its second. Look at every sheet: rhythm, empty frames,
items cut at the edge, labels over the subtitle, same shot held too long.
"""
import argparse, glob, os, subprocess, tempfile
from PIL import Image, ImageDraw
ap = argparse.ArgumentParser(); ap.add_argument("video"); ap.add_argument("out"); ap.add_argument("--fps", type=float, default=1); ap.add_argument("--per", type=int, default=60)
a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
tmp = tempfile.mkdtemp()
subprocess.run(["ffmpeg", "-v", "error", "-i", a.video, "-vf", f"fps={a.fps},scale=135:240", f"{tmp}/%04d.png"], check=True)
fs = sorted(glob.glob(f"{tmp}/*.png")); cols = 12
for p in range(0, len(fs), a.per):
    sel = fs[p:p + a.per]; rows = (len(sel) + cols - 1) // cols
    sh = Image.new("RGB", (cols * 137, rows * 242), (255, 0, 255))
    for i, f in enumerate(sel):
        im = Image.open(f).convert("RGB"); ImageDraw.Draw(im).text((3, 3), f"{(p + i) / a.fps:.1f}s", fill=(255, 0, 0)); sh.paste(im, ((i % cols) * 137, (i // cols) * 242))
    path = os.path.join(a.out, f"sheet_{p // a.per:02d}.png"); sh.save(path); print(path)
