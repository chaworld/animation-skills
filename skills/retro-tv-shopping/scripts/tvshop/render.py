"""Frames -> video -> worn VHS tape -> final MP4."""
import os
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

from .film import FPS, H, W

FF = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"]
BT709 = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709"]


def pieces(folder, a, b, path):
    """worker: paint frames a..b straight into ffmpeg"""
    from .film import Film
    from .paint import Painter
    p = Painter(Film(folder).schedule())
    ff = subprocess.Popen(FF + ["-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-vf",
                                "scale=out_color_matrix=bt709:out_range=tv,format=yuv444p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "9", *BT709, path],
                          stdin=subprocess.PIPE)
    for f in range(a, b):
        ff.stdin.write(p.array(f).tobytes())
    ff.stdin.close()
    if ff.wait():
        raise SystemExit("ffmpeg could not encode the frames")


def tape(film, video, audio, out, crf=19):
    """bloom, colour bleeding, scan lines, grain, vignette"""
    lines = os.path.join(film.build, "scanlines.png")
    if not os.path.exists(lines):
        a = np.zeros((H, W, 4), np.uint8)
        a[..., 3] = ((np.cos(2 * np.pi * np.arange(H) / 6) * 0.5 + 0.5) ** 1.4 * 46)[:, None]
        Image.fromarray(a).save(lines)
    graph = f"""[0:v]fps={FPS},setpts=PTS-STARTPTS,format=gbrp,split[a][b];
[b]scale=270:480,gblur=sigma=9,scale={W}:{H}:flags=bicubic[g];[a][g]blend=all_mode=screen:all_opacity=.20,
eq=contrast=1.05:saturation=1.16:gamma=1.16,format=yuv444p,chromashift=cbh=-4:crh=5:cbv=1:crv=0:edge=smear,format=yuv444p[c];
[c]split=3[l][s1][s2];[s1]scale=360:{H}:flags=area,scale={W}:{H}:flags=bilinear,format=yuv444p[ch];[l]extractplanes=y[yy];[ch]extractplanes=u[uu];
[s2]scale=360:{H}:flags=area,scale={W}:{H}:flags=bilinear,format=yuv444p,extractplanes=v[vv];
[yy][uu][vv]mergeplanes=0x001020:yuv444p,unsharp=5:3:.55,noise=c0s=8:c0f=t+u:c1s=11:c1f=t,vignette=PI/9[t];[t][1:v]overlay=shortest=1,format=yuv420p[v]"""
    subprocess.run(FF + [*video, "-loop", "1", "-i", lines, "-i", audio, "-filter_complex", graph.replace("\n", ""), "-map", "[v]", "-map", "2:a",
                         "-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-maxrate", "9M", "-bufsize", "14M", "-pix_fmt", "yuv420p", *BT709,
                         "-af", "loudnorm=I=-14:TP=-1.2:LRA=9,aresample=48000", "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", out], check=True)


def make(film, out="final.mp4"):
    n = max(1, min(os.cpu_count() or 2, 8))
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    parts, procs = [], []
    for i in range(n):
        path = os.path.join(film.build, f"part{i}.mp4")
        a, b = film.total * i // n, film.total * (i + 1) // n
        code = f"from tvshop.render import pieces; pieces({film.dir!r}, {a}, {b}, {path!r})"
        procs.append(subprocess.Popen([sys.executable, "-c", code], env={**os.environ, "PYTHONPATH": here}, stdout=subprocess.DEVNULL))
        parts.append(path)
    if any([p.wait() for p in procs]):
        raise SystemExit("a render worker failed; see the error above")
    listing = os.path.join(film.build, "parts.txt")
    open(listing, "w", encoding="utf8").write("".join(f"file '{os.path.basename(p)}'\n" for p in parts))
    dest = os.path.join(film.out, out)
    tape(film, ["-f", "concat", "-safe", "0", "-i", listing], os.path.join(film.build, "mix.wav"), dest)
    for p in parts:
        os.unlink(p)
    print(f"  {dest}")
    return dest


def stills(film, frames, name="stills.jpg", cols=6, width=300):
    """look at a few moments without rendering the film"""
    from .paint import Painter
    p, pics = Painter(film), []
    for f in frames:
        f = max(0, min(film.total - 1, int(f)))
        im = Image.fromarray(p.array(f)[..., :3]).resize((width, width * H // W), Image.LANCZOS)
        s = next(s for s in film.shots if s["_from"] <= f < s["_from"] + s["_dur"])
        d = ImageDraw.Draw(im)
        label = f"{s['id']} b{(f - s['_from']) / film.beat:.1f}  f{f}"
        d.rectangle([0, 0, 10 + 7 * len(label), 16], fill="black")
        d.text((4, 2), label.encode("ascii", "replace").decode(), fill="white")
        pics.append(im)
    cols = min(cols, len(pics))
    h = width * H // W
    sheet = Image.new("RGB", (cols * (width + 6), -(-len(pics) // cols) * (h + 6)), "#222")
    for i, im in enumerate(pics):
        sheet.paste(im, (i % cols * (width + 6) + 3, i // cols * (h + 6) + 3))
    dest = os.path.join(film.out, name)
    sheet.save(dest, quality=88)
    print(f"  {dest}")
    return dest
