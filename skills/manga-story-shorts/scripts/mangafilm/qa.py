"""Checks of the finished file."""
import math
import os
import re
import subprocess

import numpy as np

from .story import FPS


def facts(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,width,height,avg_frame_rate,duration", "-of", "csv=p=0", path], capture_output=True, text=True).stdout.split()
    print("  " + "  ".join(out) + f"  {os.path.getsize(path) / 1e6:.1f} MB")


def loudness(path):
    log = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True, errors="replace").stderr
    i, peak = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", log)[-1]), float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", log)[-1])
    print(f"  loudness {i:.1f} LUFS, peak {peak:.1f} dB" + ("" if -16.5 <= i <= -12.5 else "  <- phones expect about -14"))


def silence(path):
    log = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", "silencedetect=noise=-46dB:d=0.8", "-f", "null", "-"], capture_output=True, text=True, errors="replace").stderr
    for z, d in re.findall(r"silence_end: ([\d.]+) \| silence_duration: ([\d.]+)", log):
        print(f"  almost silent for {float(d):.1f} s from {float(z) - float(d):.1f} s: meant?")


def flashes(path):
    """general-flash rule behind WCAG 2.3.1: at most three light/dark swings over a quarter of the picture in one second"""
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", path, "-vf", "scale=27:48,format=rgb24", "-f", "rawvideo", "-"], capture_output=True, check=True).stdout
    v = np.frombuffer(raw, np.uint8).reshape(-1, 48, 27, 3) / 255
    lum = (np.where(v <= 0.04045, v / 12.92, ((v + 0.055) / 1.055) ** 2.4) * [0.2126, 0.7152, 0.0722]).sum(-1)
    lo, hi, way, up, down = lum[0].copy(), lum[0].copy(), np.zeros(lum.shape[1:]), [], []
    for x in lum[1:]:
        rise, fall = (x - lo >= 0.1) & (lo < 0.8) & (way != 1), (hi - x >= 0.1) & (x < 0.8) & (way != -1)
        way[rise], way[fall] = 1, -1
        hi, lo = np.where(rise | (way == 1) & (x > hi), x, hi), np.where(fall | (way == -1) & (x < lo), x, lo)
        lo, hi = np.where(way == 1, np.where(x < hi, lo, x), lo), np.where(way == -1, np.where(x > lo, hi, x), hi)
        up.append(rise.mean() > 0.25)
        down.append(fall.mean() > 0.25)
    up, down = np.array(up), np.array(down)
    worst = max(((min(up[i:i + FPS].sum(), down[i:i + FPS].sum()), i / FPS) for i in range(max(1, len(up) - FPS + 1))), default=(0, 0))
    print(f"  flashes: at most {worst[0]} in one second" + ("" if worst[0] <= 3 else f" (at {worst[1]:.1f} s)  <- too many"))


def sheets(story, path):
    n = math.ceil(story.sec * 2 / 24)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", path, "-vf", "fps=2,scale=216:-1,tile=8x3:color=0x444444", "-q:v", "3", os.path.join(story.out, "sheet_%02d.jpg")], check=True)
    print(f"  look at {story.out}/sheet_*.jpg ({n} sheets)")


def run(story, path):
    facts(path)
    loudness(path)
    silence(path)
    flashes(path)
    sheets(story, path)
