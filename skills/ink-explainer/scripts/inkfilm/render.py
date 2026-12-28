"""Frames -> video -> final MP4, plus quick looks: stills and motion strips."""
import os
import subprocess
import sys

from PIL import Image, ImageDraw

from .film import FPS, H, W

FF = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error"]
BT709 = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709"]


def pieces(folder, a, b, path):
    """worker: paint frames a..b straight into ffmpeg"""
    from .film import Film
    from .scene import Painter
    p = Painter(Film(folder).schedule())
    ff = subprocess.Popen(FF + ["-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-vf",
                                "scale=out_color_matrix=bt709:out_range=tv,format=yuv420p", "-c:v", "libx264", "-preset", "medium", "-crf", os.environ.get("INK_CRF", "20"),
                                "-maxrate", "9M", "-bufsize", "9M", "-g", "60", "-threads", "2", *BT709, path], stdin=subprocess.PIPE)
    for f in range(a, b):
        ff.stdin.write(p.frame(f).tobytes())
    ff.stdin.close()
    if ff.wait():
        raise SystemExit("ffmpeg could not encode the frames")


def make(film, out="final.mp4"):
    n = max(1, min(os.cpu_count() or 2, 12))
    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    count = n * 3                                                # short pieces, so a slow scene does not hold everything up
    cuts = [film.total * i // count for i in range(count + 1)]
    todo = [(a, b, os.path.join(film.build, f"part{i:02d}.mp4")) for i, (a, b) in enumerate(zip(cuts, cuts[1:])) if b > a]
    waiting, running, done = list(todo), [], 0
    while waiting or running:
        while waiting and len(running) < n:
            a, b, path = waiting.pop(0)
            code = f"from inkfilm.render import pieces; pieces({film.dir!r}, {a}, {b}, {path!r})"
            running.append((subprocess.Popen([sys.executable, "-c", code], env={**os.environ, "PYTHONPATH": here}, stdout=subprocess.DEVNULL), b - a))
        for job in [j for j in running if j[0].poll() is not None]:
            running.remove(job)
            if job[0].returncode:
                for p, _ in running:
                    p.kill()
                raise SystemExit("a render worker failed; see the error above")
            done += job[1]
            print(f"   {done}/{film.total} frames", flush=True)
        if running:
            try:
                running[0][0].wait(0.5)
            except subprocess.TimeoutExpired:
                pass
    listing = os.path.join(film.build, "parts.txt")
    with open(listing, "w", encoding="utf8") as f:
        f.write("".join(f"file '{os.path.basename(p)}'\n" for _, _, p in todo))
    dest = os.path.join(film.out, out)
    subprocess.run(FF + ["-f", "concat", "-safe", "0", "-i", listing, "-i", os.path.join(film.build, "mix.wav"), "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                         "-af", "loudnorm=I=-14:TP=-1.2:LRA=11,aresample=48000", "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", "-shortest", dest], check=True)
    for _, _, p in todo:
        os.unlink(p)
    print(f"  {dest}")
    return dest


def stills(film, times, name="stills.jpg", cols=6, width=0):
    """look at a few moments (seconds) without rendering the film; up to three are painted large"""
    width = width or (620 if len(times) <= 3 else 300)
    from .scene import Painter
    p, pics, h = Painter(film), [], width * H // W
    for t in times:
        f = max(0, min(film.total - 1, round(t * FPS)))
        im = Image.fromarray(p.frame(f)).resize((width, h), Image.LANCZOS)
        s = p.scene(f / FPS)
        label = f"{s.s['id']} +{f / FPS - s.a:.2f}  {f / FPS:.2f}s"
        d = ImageDraw.Draw(im)
        d.rectangle([0, 0, 10 + 7 * len(label), 16], fill="black")
        d.text((4, 2), label.encode("ascii", "replace").decode(), fill="white")
        pics.append(im)
    cols = min(cols, len(pics))
    sheet = Image.new("RGB", (cols * (width + 6), -(-len(pics) // cols) * (h + 6)), "#444")
    for i, im in enumerate(pics):
        sheet.paste(im, (i % cols * (width + 6) + 3, i // cols * (h + 6) + 3))
    dest = os.path.join(film.out, name)
    sheet.save(dest, quality=88)
    print(f"  {dest}")
    return dest
