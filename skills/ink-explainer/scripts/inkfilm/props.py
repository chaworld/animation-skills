"""Objects. A prop is a function that draws around its own centre:

    @prop(w=240, h=240, fill=0.0)            # its size, and its values with defaults
    def jar(c, p, t): ...                    # c canvas, p values at this moment, t seconds of the film

Every number can be changed over time from film.json. p also holds "u" (seconds since it appeared)."""
import math
import random

import numpy as np
import skia

from .pen import (COLORS, CREAM, INK, TAU, bare, bend, box, brush, bump, clamp, color, curve, drawn, ell, glow, group, ink, lerp, line, mix, poly,
                  resample, rgb, scribble, smooth, tube, turn, wave)
from .words import text, width, write

PROPS = {}
EXTRA = "zZ過關0123456789"
WOOD, WOOD2, AMBER, ORANGE = COLORS["wood"], COLORS["brown"], COLORS["amber"], COLORS["orange"]


def prop(w=300, h=300, stands=True, solid=True, **defaults):
    """stands: rests on the floor unless "up" says otherwise; otherwise it hangs or floats and "up" is needed.
    solid=False: words may lie over it without a warning"""
    def add(fn):
        PROPS[fn.__name__.rstrip("_")] = {"fn": fn, "w": w, "h": h, "stands": stands, "solid": solid, "defaults": dict(defaults)}
        return fn
    return add


def seed_of(p, base):
    """two of the same object should not tremble in step"""
    return base + int(abs(p.get("x", 0)) * 0.37 + abs(p.get("up", 0)) * 0.11) % 50


def rows_of(s):
    return [r for r in str(s).split("|") if r] if s else []


def fit(rows, w, size, face="kai", h=0):
    """the largest size up to "size" at which all rows fit into w (and h)"""
    return min([size, *(size * w / max(1, width(r, size, face)) for r in rows), *([h / (len(rows) * 1.24)] if h and rows else [])])


def words(c, s, w, size, col=INK, face="kai", y=0.0, k=1.0, h=0):
    """one or more rows ("a|b") centred on (0, y), never wider than w or higher than h; k 0-1 writes them letter by letter"""
    rows = rows_of(s)
    z = fit(rows, w, size, face, h)
    for i, r in enumerate(rows):
        yy = y + z * 0.36 + (i - (len(rows) - 1) / 2) * z * 1.24
        if k >= 1:
            text(c, r, 0, yy, z, col, face)
        else:
            write(c, r, 0, yy, z, clamp(k * len(rows) - i), col, face, 0.5)


def inside(c, p, t, w, h, col=INK):
    """what a screen, box or cloud holds: "text" and/or "content": {"t": "clock", ...}"""
    q = p.get("content")
    if q:
        k = min(w / q["_w"], h / q["_h"]) * (0.72 if p.get("text") else 0.92)
        with group(c, 0, -h * 0.12 if p.get("text") else 0, 0, k):
            q["_draw"](c, t, p["u"])
    if p.get("text"):
        words(c, p["text"], w * 0.94, h * (0.24 if q else 0.34), col, "kai", h * 0.36 if q else 0, 1, h * (0.3 if q else 0.95))


# ---------- furniture
@prop(900, 170, width=900, fill="wood")
def desk(c, p, t):
    """a table; draw it in front of a seated figure with "front": true"""
    w = p["width"]
    for q in (-1, 1):
        ink(c, box(q * (w / 2 - 46) - 15, -62, 30, 148, 6), WOOD2, 6, 200 + q, amp=1.2)
    ink(c, box(-w / 2, -85, w, 34, 10), color(p["fill"]), 6.5, 203, amp=2)


@prop(150, 210, on=1.0, fill="orange")
def lamp(c, p, t):
    c.translate(20, 105)
    glow(c, -34, -120, 330, 0.55 * p["on"])
    ink(c, box(-44, -14, 88, 16, 7), color(p["fill"]), 5.5, 210, amp=0.8)
    line(c, curve([(0, -14), (22, -86), (-10, -160)], False), 9, 211)
    ink(c, curve([(-10, -186), (22, -160), (-8, -108), (-74, -128), (-62, -166)]), color(p["fill"]), 6, 212, amp=1)
    if p["on"] > 0.02:
        ink(c, ell(-42, -112, 17, 11), mix((120, 110, 90), (255, 236, 180), p["on"]), 4, 213, amp=0.4, shade=0)


@prop(320, 186, on=1.0, text="", content=None)
def laptop(c, p, t):
    c.translate(0, 79)
    ink(c, box(-120, -160, 240, 152, 12), (92, 108, 114), 6.5, 220, amp=1.4)
    ink(c, box(-104, -146, 208, 124, 6), mix((58, 74, 80), (226, 238, 232), p["on"]), 4.5, 221, amp=0.8, shade=0)
    if p["on"] > 0.5:
        with group(c, 0, -84):
            if p.get("text") or p.get("content"):
                inside(c, p, t, 196, 114)
            else:
                for i in range(4):
                    scribble(c, -80, -36 + i * 24, 150 - (i % 2) * 50, 222 + i, a=0.35)
    ink(c, [(-140, -8), (140, -8), (158, 14), (-158, 14)], (128, 142, 146), 6, 226, amp=1)


@prop(320, 320, stands=False, sky="sky", sun=0.0, moon=0.0)
def window(c, p, t):
    """sun 0-1 rises, moon 1 shows moon and stars; sky takes a colour name"""
    x, y, w, h, sky = -140, -150, 280, 270, color(p["sky"])
    P = box(x, y, w, h, 8)
    path = ink(c, P, sky, None, 230, shade=0)
    c.save()
    c.clipPath(path, skia.ClipOp.kIntersect, True)
    if p["sun"] > 0:
        sy = y + h * (1.05 - 0.72 * p["sun"])
        c.drawCircle(x + w * 0.68, sy, 46, brush(rgb((250, 196, 104))))
        glow(c, x + w * 0.68, sy, 150, 0.35)
    if p["moon"] > 0:
        c.drawCircle(x + w * 0.66, y + h * 0.34, 34, brush(rgb((250, 232, 190), p["moon"])))
        c.drawCircle(x + w * 0.66 + 16, y + h * 0.34 - 9, 30, brush(rgb(sky)))
        r = random.Random(4)
        for i in range(9):
            c.drawCircle(x + r.uniform(0.08, 0.92) * w, y + r.uniform(0.08, 0.8) * h, r.uniform(2, 4.4), brush(rgb((250, 232, 190), p["moon"] * (0.5 + 0.5 * wave(t, 0.3, i)))))
    c.restore()
    line(c, [(x + w / 2, y), (x + w / 2, y + h)], 7, 231, col=INK)
    line(c, [(x, y + h / 2), (x + w, y + h / 2)], 7, 232, col=INK)
    ink(c, P, None, 9, 233, amp=2)
    ink(c, box(x - 18, y + h, w + 36, 22, 6), WOOD, 5.5, 234, amp=1)


@prop(420, 520, rows=3, fill=0.86, lit=0.0, dim=0.0)
def shelf(c, p, t):
    """a shelf full of slips; fill 0-1 how full, lit 0-1 makes a few of them shine"""
    n, r, f = int(p["rows"]), random.Random(240), lambda k: mix(k, (40, 60, 68), p["dim"])
    pal = [(236, 226, 204), (222, 196, 150), (196, 208, 192), (214, 170, 130), (176, 198, 202), (238, 214, 160)]
    ink(c, box(-210, -260, 420, 520, 10), f((112, 84, 64)), 7.5, 240, amp=2.4, shade=0)
    rh = 500 / n
    for i in range(n):
        yy, xx, j = -248 + i * rh, -184, 0
        ink(c, box(-196, yy, 392, rh - 18, 4), f((62, 58, 58)), 4, 241 + i, amp=1, shade=0)
        while xx < 158:
            cw, ch, col, a, here = r.uniform(24, 40), (rh - 34) * r.uniform(0.74, 0.96), pal[r.randrange(6)], r.uniform(-3, 3), r.random() < p["fill"]
            if here:
                k = p["lit"] if (i * 5 + j) % 7 == 3 else 0
                glow(c, xx + cw / 2, yy + rh - 20 - ch / 2, 90, 0.7 * k)
                ink(c, turn(box(xx, yy + rh - 20 - ch, cw, ch, 4), a, xx + cw / 2, yy + rh - 20), mix(f(col), (255, 232, 170), k), 4.2, 245 + i * 20 + j, amp=0.9)
            xx, j = xx + cw + 6, j + 1
        ink(c, box(-204, yy + rh - 20, 408, 15, 4), f(WOOD2), 4.6, 260 + i, amp=1.2)


@prop(330, 700, open=0.0, label="", light=1.0)
def door(c, p, t):
    """opens 0-1 towards the viewer; light shines out"""
    k = p["open"]
    ink(c, box(-165, -350, 330, 700, 8), (112, 84, 64), 7.5, 270, amp=2, shade=0)
    ink(c, box(-135, -310, 270, 660, 4), mix((58, 58, 62), (255, 216, 144), k * p["light"]), 5, 271, amp=1, shade=0)
    glow(c, 0, 30, 330, 0.6 * k * p["light"])
    w = 270 * (1 - k * 0.84)
    ink(c, [(-135, -310), (-135 + w, -310 + k * 30), (-135 + w, 350 - k * 4), (-135, 350)], WOOD, 6.5, 272, amp=1.4, shade=0.05)
    c.drawCircle(-135 + w * 0.86, 35, 11, brush(rgb(INK)))
    if p["label"]:
        words(c, p["label"], 250, 50, bare(), "sans", -396)


# ---------- paper
@prop(260, 330, title="", text="", lines=6, write=1.0, picture=0, content=None, fill="cream", lit=0.0)
def paper(c, p, t):
    """a sheet with a title, real words ("text": "a|b") or lines of scribble. write 0-1 fills it in; picture 1 or a prop as content adds a picture"""
    w, h, s = 260, 330, seed_of(p, 310)
    glow(c, 0, 0, 310, 0.6 * p["lit"])
    ink(c, box(-w / 2, -h / 2, w, h, 6), mix(color(p["fill"]), (255, 226, 158), p["lit"] * 0.7), 5.5, s, amp=1.5, shade=0.06)
    y = -h / 2 + 22
    if p["title"]:
        z = fit([p["title"]], w - 34, 46)
        write(c, p["title"], 0, y + z * 0.9, z, clamp(p["write"] * 3), INK, "kai", 0.5)
        y += z + 16
    if p["picture"] or p.get("content"):
        ink(c, box(-w / 2 + 18, y, w - 36, h * 0.32, 4), COLORS["blue"], 4, s + 1, amp=0.8, shade=0)
        if p.get("content"):
            with group(c, 0, y + h * 0.16):
                inside(c, {**p, "text": ""}, t, w - 50, h * 0.32)
        y += h * 0.32 + 16
    k = clamp((p["write"] - (0.33 if p["title"] else 0)) / (0.67 if p["title"] else 1))
    if p["text"]:
        rows = rows_of(p["text"])
        z = fit(rows, w - 40, 40)
        for i, r in enumerate(rows):
            write(c, r, -w / 2 + 20, y + z * (0.95 + i * 1.3), z, clamp(k * len(rows) - i), INK, "kai", 0)
    else:
        n = max(0, min(int(p["lines"]), int((h / 2 - 14 - y) / 26)))
        for i in range(n):
            scribble(c, -w / 2 + 20, y + 12 + i * 26, (w - 40) * (1 if (i + s) % 3 else 0.66) * clamp(k * n - i), s + i, mix(INK, COLORS["grey"], 0.4), 0.55, 4.5)


@prop(300, 180, text="", write=1.0, fill="cream", bar="amber", lines=-1, lit=0.0)
def card(c, p, t):
    """a slip with a coloured edge and one handwritten sentence"""
    w, h, s = 300, 180, seed_of(p, 330)
    glow(c, 0, 0, 250, 0.6 * p["lit"])
    P = box(-w / 2, -h / 2, w, h, 8)
    c.save()
    c.translate(5, 8)
    c.drawPath(poly(P), brush(rgb((20, 24, 30), 0.20), blur=5))
    c.restore()
    path = ink(c, P, color(p["fill"]), None, s, amp=1.8, shade=0.06)
    c.save()
    c.clipPath(path, skia.ClipOp.kIntersect, True)
    c.drawRect(skia.Rect.MakeXYWH(-w / 2 - 6, -h / 2 - 6, w + 12, 28), brush(rgb(color(p["bar"]))))
    c.restore()
    ink(c, P, None, 5.5, s, amp=1.8)
    n = int(p["lines"]) if p["lines"] >= 0 else 0 if p["text"] else 3       # scribble only where there are no real words
    if len(rows_of(p["text"])) > 1:
        n = 0
    if p["text"]:
        words(c, p["text"], w - 36, 58, INK, "kai", 12 - n * 13, p["write"], h - 50)
    for i in range(n):
        scribble(c, -w / 2 + 26, (28 if p["text"] else -18) + i * 28, (w - 52) * (1 if i < n - 1 else 0.6) * clamp(p["write"] * 2 - 0.6), s + i, mix(INK, COLORS["grey"], 0.4), 0.5, 4.5)


@prop(340, 420, title="", text="", fill="amber", write=1.0)
def book(c, p, t):
    """a ring-bound notebook with a title and up to five entries ("text": "a|b|c")"""
    col = color(p["fill"])
    ink(c, box(-170, -210, 340, 420, 14), col, 7.5, 340, amp=2.2)
    ink(c, box(-138, -188, 286, 376, 6), (255, 251, 240), 5, 341, amp=1.4, shade=0)
    for i in range(4):
        ink(c, ell(-154, -146 + i * 97, 11), CREAM, 4.5, 343 + i, amp=0.5, shade=0)
    y = -188
    if p["title"]:
        with group(c, 8, -140):
            words(c, p["title"], 250, 54)
        scribble(c, -112, -100, 236, 348, col, 1.0, 8)
        y = -100
    rows = rows_of(p["text"])
    z = fit(rows, 208, 40)
    for i, r in enumerate(rows):
        k = clamp(p["write"] * len(rows) - i)
        if k > 0:
            yy = y + 56 + i * min(66, 270 / len(rows))
            c.drawCircle(-104, yy - 12, 8 * min(1, k * 4), brush(rgb(ORANGE)))
            write(c, r, -84, yy, z, k, INK, "kai", 0)
    if not rows:
        for i in range(5):
            scribble(c, -108, y + 48 + i * 48, (226 if i % 2 else 180) * clamp(p["write"] * 5 - i), 350 + i)


@prop(240, 250, count=6)
def stack(c, p, t):
    """a pile of paper; raise count to let it grow"""
    n = p["count"]
    for i in range(int(math.ceil(n))):
        r = random.Random(360 + i)
        k = clamp(n - i)
        with group(c, r.uniform(-12, 12), 112 - i * 22 - (1 - k) * 120, r.uniform(-3, 3), 1, clamp(k * 3)):
            ink(c, box(-108, -11, 216, 22, 4), mix(CREAM, (232, 214, 180), r.random()), 4.5, 360 + i, amp=0.9)


@prop(400, 300, open=0.0, label="", content=None)
def folder(c, p, t):
    k = p["open"] * 46
    ink(c, [(-190, -142), (-66, -142), (-40, -112), (190, -112), (190, 140), (-190, 140)], (222, 160, 86), 6.5, 370, amp=1.6)
    if p.get("content"):
        with group(c, 0, -50 - k * 1.3):
            inside(c, {**p, "text": ""}, t, 260, 200)
    ink(c, [(-190 - k * 0.2, -76 + k), (190 + k * 0.6, -76 + k), (190, 140), (-190, 140)], AMBER, 6.5, 371, amp=1.6)
    if p["label"]:
        words(c, p["label"], 330, 52, INK, "kai", 36 + k * 0.4)


@prop(320, 270, open=0.0, label="", content=None)
def crate(c, p, t):
    """a cardboard box; open 0-1 folds the flaps out and lifts what is inside"""
    k = p["open"]
    ink(c, box(-140, -60, 280, 30, 2), (96, 72, 56), 5, 380, amp=1, shade=0)
    if p.get("content") and k > 0.05:
        with group(c, 0, 20 - 130 * k):
            inside(c, {**p, "text": ""}, t, 220, 200)
    ink(c, box(-145, -52, 290, 186, 6), WOOD, 6.5, 381, amp=1.6)
    ink(c, box(-26, -52, 52, 186, 2), (224, 196, 156), 3.5, 382, amp=0.8, shade=0)
    for q in (-1, 1):
        a = q * lerp(0, 122, k)
        ink(c, turn(np.array([(q * 145, -56), (q * 2, -56), (q * 2, -44), (q * 145, -44)]), a, q * 145, -50), (206, 164, 120), 6, 383 + q, amp=1)
    if p["label"]:
        words(c, p["label"], 250, 48, INK, "kai", 52)


@prop(300, 380, text="", fill="cream", on_a_stick=1)
def sign(c, p, t):
    c.translate(0, -90)
    if p["on_a_stick"]:
        ink(c, box(-10, 40, 20, 240, 4), WOOD2, 5.5, 390, amp=1)
    ink(c, box(-150, -100, 300, 160, 12), color(p["fill"]), 6.5, 391, amp=1.8)
    with group(c, 0, -20):
        words(c, p["text"], 264, 70, INK, "sans", 0, 1, 140)


@prop(280, 300, stands=False, text="1", title="", fill="red")
def calendar(c, p, t):
    ink(c, box(-140, -130, 280, 280, 12), CREAM, 6.5, 395, amp=1.6)
    ink(c, box(-140, -130, 280, 66, 12), color(p["fill"]), 6, 396, amp=1.2, shade=0)
    for q in (-1, 1):
        ink(c, box(q * 70 - 9, -150, 18, 44, 7), COLORS["grey"], 4.5, 397 + q, amp=0.5)
    if p["title"]:
        with group(c, 0, -94):
            words(c, p["title"], 220, 40, CREAM, "sans")
    with group(c, 0, 42):
        words(c, p["text"], 240, 130, INK, "serif", 0, 1, 170)


# ---------- things
@prop(320, 320, stands=False, hour=3.0, face="cream", numbers=0)
def clock(c, p, t):
    """hour 7.05 is 7:03; change it with "do" and the hands run"""
    ink(c, ell(0, 0, 150), color(p["face"]), 8, 400, amp=2.2)
    for i in range(12):
        a = i / 12 * TAU
        if p["numbers"]:
            text(c, str(i or 12), math.sin(a) * 118, -math.cos(a) * 118 + 12, 32, INK, "sans")
        else:
            line(c, [(math.sin(a) * 120, -math.cos(a) * 120), (math.sin(a) * 135, -math.cos(a) * 135)], 5, 401 + i, col=INK)
    a, b = p["hour"] % 12 / 12 * TAU, p["hour"] % 1 * TAU
    line(c, [(0, 0), (math.sin(a) * 70, -math.cos(a) * 70)], 9, 420, col=INK)
    line(c, [(0, 0), (math.sin(b) * 104, -math.cos(b) * 104)], 6.5, 421, col=ORANGE)
    c.drawCircle(0, 0, 8, brush(rgb(INK)))


@prop(140, 200, stands=False, lit=0.0, ring=0.0)
def bell(c, p, t):
    """ring 0-1 lets it swing"""
    sw = 16 * p["ring"] * math.sin(t * 13)
    c.translate(0, -34)
    c.rotate(sw)
    glow(c, 0, 60, 240, 0.6 * p["lit"])
    line(c, [(0, -60), (0, 6)], 6, 430)
    ink(c, ell(0, 8, 11), COLORS["gold"], 5, 431, amp=0.5)
    ink(c, curve([(0, 12), (34, 28), (44, 84), (62, 112), (0, 120), (-62, 112), (-44, 84), (-34, 28)]), COLORS["gold"], 6.5, 432, amp=1.2)
    ink(c, ell(-sw * 0.5, 124, 13), ORANGE, 5, 433, amp=0.5)


@prop(170, 60, tip=0.0)
def pencil(c, p, t):
    """lies with its point to the left; tip 1 wiggles as if writing"""
    c.translate(-70, 0)
    c.rotate(-34 * clamp(p["tip"]))
    c.translate(7 * p["tip"] * wave(t, 2.9), 4 * p["tip"] * wave(t, 5.8))
    ink(c, [(0, 0), (26, -11), (26, 11)], (246, 210, 178), 4.5, 440, amp=0.4, shade=0)
    ink(c, box(26, -11, 96, 22, 2), AMBER, 5, 441, amp=0.7)
    ink(c, box(120, -11, 22, 22, 6), ORANGE, 4.5, 442, amp=0.4)
    c.drawPath(poly([(0, 0), (9, -4), (9, 4)]), brush(rgb(INK)))


@prop(200, 200, stands=False, solid=False)
def magnifier(c, p, t):
    c.translate(-26, -26)
    a = math.radians(40)
    tube(c, [(math.cos(a) * 62, math.sin(a) * 62), (math.cos(a) * 132, math.sin(a) * 132)], 16, WOOD2, 450, 5)
    c.drawCircle(0, 0, 60, brush(rgb((214, 234, 234), 0.35)))
    ink(c, ell(0, 0, 62), None, 9, 451, amp=1, col=INK)
    line(c, ell(0, 0, 40, 40, math.pi * 1.1, math.pi * 1.5), 5, 452, False, CREAM)


@prop(100, 100, value=5)
def dice(c, p, t):
    n = int(round(p["value"]))
    n = (n - 1) % 6 + 1
    ink(c, box(-44, -44, 88, 88, 16), CREAM, 6, 460, amp=1)
    at = {1: [(0, 0)], 2: [(-1, -1), (1, 1)], 3: [(-1, -1), (0, 0), (1, 1)], 4: [(-1, -1), (1, -1), (-1, 1), (1, 1)],
          5: [(-1, -1), (1, -1), (0, 0), (-1, 1), (1, 1)], 6: [(-1, -1), (1, -1), (-1, 0), (1, 0), (-1, 1), (1, 1)]}[n]
    for x, y in at:
        c.drawCircle(x * 21, y * 22, 8.5, brush(rgb(COLORS["red"] if n == 1 else INK)))


@prop(130, 130, fill="deep", steam=1.0)
def mug(c, p, t):
    c.translate(-8, 62)
    ink(c, ell(44, -38, 22, 22), None, 8, 465, amp=0.6)
    ink(c, box(-40, -78, 80, 78, 12), color(p["fill"]), 6, 466, amp=0.9)
    if p["steam"] > 0:
        for i in (-1, 0, 1):
            line(c, curve([(i * 22 + wave(t, 0.5, i + j * 0.7) * 7, -94 - j * 18) for j in range(5)], False), 5, 467 + i, a=0.45 * p["steam"])


@prop(110, 140, open=0.0)
def lock(c, p, t):
    k = p["open"]
    line(c, ell(26 * k, 0 - 20 * k, 32, 42, math.pi, TAU), 13, 470, col=INK)
    ink(c, box(-50, -10, 100, 78, 14), COLORS["gold"], 6.5, 471, amp=0.8)
    c.drawCircle(0, 24, 10, brush(rgb(INK)))
    line(c, [(0, 24), (0, 46)], 7, 472, col=INK)


@prop(180, 330, text="", content=None, on=1.0)
def phone(c, p, t):
    ink(c, box(-90, -165, 180, 330, 26), (72, 84, 92), 6.5, 475, amp=1.4)
    ink(c, box(-76, -146, 152, 290, 14), mix((52, 62, 68), (250, 246, 234), p["on"]), 4.5, 476, amp=0.8, shade=0)
    if p["on"] > 0.5:
        inside(c, p, t, 138, 260)


@prop(230, 290, grow=1.0, flower=0.0)
def plant(c, p, t):
    """grow 0-1 from bare soil to three leaves, flower 0-1"""
    from .figures import leaf
    g, sw = p["grow"], wave(t, 0.3) * 4
    top = 60 - 150 * g
    if g > 0.03:
        line(c, curve([(0, 74), (sw * 0.4, (74 + top) / 2), (sw, top)], False), 8, 480, col=COLORS["moss"])
        for i, (y, a, s) in enumerate(((0.35, -30, 66), (0.55, 208, 62), (1.0, -62, 58))):
            k = clamp(g * 1.6 - y * 0.6)
            if k > 0:
                leaf(c, sw * y, lerp(74, top, y), s * k, a + sw, seed=481 + i)
    f = p["flower"]
    if f > 0.02:
        for i in range(6):
            a = math.radians(i * 60 + t * 4)
            ink(c, ell(sw + math.cos(a) * 26 * f, top - 14 + math.sin(a) * 26 * f, 19 * f), COLORS["pink"], 4.5, 485 + i, amp=0.7, shade=0)
        ink(c, ell(sw, top - 14, 15 * f), AMBER, 4.5, 492, amp=0.4, shade=0)
    ink(c, [(-72, 66), (72, 66), (54, 145), (-54, 145)], ORANGE, 6.5, 493, amp=1.4)
    ink(c, box(-82, 50, 164, 30, 6), (200, 100, 60), 6, 494, amp=1)


@prop(440, 300, stands=False, text="", content=None, tail=1)
def cloud(c, p, t):
    """a thought: words or another prop inside"""
    n = 16
    pts = [(math.cos(a) * (202 + (18 if i % 2 else -14)), math.sin(a) * (122 + (16 if i % 2 else -12))) for i, a in enumerate(np.linspace(0, TAU, n, endpoint=False))]
    if p["tail"]:
        for x, y, r in ((-110, 168, 20), (-146, 206, 12)):
            ink(c, ell(x * p["tail"], y, r), (255, 253, 246), 4.5, 500 + r, amp=0.6, shade=0)
    ink(c, curve(pts), (255, 253, 246), 5.5, 503, amp=1.5, shade=0.04)
    inside(c, p, t, 300, 180)


@prop(420, 330, tilt=0.0, left="", right="")
def scales(c, p, t):
    """a balance; tilt -1 left is heavier, 1 right is heavier"""
    a = 13 * p["tilt"]
    ink(c, box(-70, 140, 140, 24, 8), WOOD2, 6, 510, amp=1)
    ink(c, box(-9, -110, 18, 254, 4), WOOD, 6, 511, amp=1)
    P = turn(np.array([(-180, -110), (180, -110)]), a, 0, -110)
    line(c, P, 12, 512, col=INK)
    for (x, y), s, q in zip(P, (p["left"], p["right"]), (0, 1)):
        for d in (-52, 52):
            line(c, [(x, y), (x + d, y + 100)], 4, 513 + q, col=bare())
        ink(c, ell(x, y + 100, 74, 34, 0, math.pi), AMBER, 6, 515 + q, amp=0.9)
        if s:
            with group(c, x, y + 66):
                words(c, s, 150, 48, bare(), "sans")
    c.drawCircle(0, -110, 13, brush(rgb(ORANGE)))


@prop(460, 360, values=(1, 2, 3), labels=(), key=-1, k=1.0)
def bars(c, p, t):
    """a small chart. values, labels under the bars, key = the one that is coloured, k 0-1 lets them grow. Only use numbers you can source"""
    v = list(p["values"])
    top, w = max(max(v), 1e-6), 420 / len(v)
    line(c, [(-220, 130), (220, 130)], 7, 520)
    for i, x in enumerate(v):
        h = 270 * x / top * clamp(p["k"] * 1.4 - i * 0.12)
        x0 = -210 + i * w
        if h > 4:
            ink(c, box(x0 + w * 0.14, 128 - h, w * 0.72, h, 6), ORANGE if i == int(p["key"]) else (176, 198, 202), 6, 521 + i, amp=1.2)
        if i < len(p["labels"]):
            with group(c, x0 + w / 2, 160):
                words(c, p["labels"][i], w * 0.96, 38, bare(), "sans")


# ---------- marks
@prop(240, 120, stands=False, solid=False, text="過關", fill="red")
def stamp(c, p, t):
    """comes down like a rubber stamp"""
    k = smooth(p["u"], 0, 0.18)
    if k > 0.01:
        w = width(p["text"], 76, "sans") + 48
        with group(c, 0, 0, -9, 1 + (1 - k) * 1.1, clamp(k * 1.6)):
            ink(c, box(-w / 2, -54, w, 104, 12), None, 8, 530, col=color(p["fill"]), amp=1.6)
            text(c, p["text"], 0, 26, 76, color(p["fill"]), "sans")


@prop(100, 100, stands=False, solid=False, dx=300, dy=0, draw=1.0, belly=0.12, dash=0, fill="gold", width=9)
def arrow(c, p, t):
    """from (x, up) to dx to the right and dy up. draw 0-1 lets it grow"""
    k, col, x1, y1 = p["draw"], color(p["fill"]), p["dx"], -p["dy"]
    if p["fill"] == "gold" and bare() == INK:
        col = ORANGE                                             # gold is too pale on paper
    if k <= 0.02:
        return
    P = bend(0, 0, x1, y1, p["belly"])
    P = P[:max(4, int(len(P) * clamp(k)))]
    if p["dash"]:
        Q, _ = resample(P, 7, False)
        for i in range(0, len(Q) - 3, 7):
            line(c, Q[i:i + 4], p["width"], 540 + i, col=col)
    else:
        line(c, P, p["width"], 540, col=col)
    if k > 0.9:
        d = P[-1] - P[-4]
        a = math.atan2(d[1], d[0])
        line(c, [(x1 - 28 * math.cos(a - 0.55), y1 - 28 * math.sin(a - 0.55)), (x1, y1), (x1 - 28 * math.cos(a + 0.55), y1 - 28 * math.sin(a + 0.55))], p["width"], 541, col=col, amp=0.6)


@prop(120, 100, stands=False, solid=False, draw=1.0, fill="moss")
def check(c, p, t):
    if p["draw"] > 0.02:
        line(c, drawn(np.array([(-46, 0), (-14, 36), (54, -42)]), p["draw"]), 20, 550, col=(140, 206, 140) if bare() == CREAM and p["fill"] == "moss" else color(p["fill"]))


@prop(110, 110, stands=False, solid=False, draw=1.0, fill="red")
def cross(c, p, t):
    for i, s in enumerate((1, -1)):
        k = clamp(p["draw"] * 2 - i)
        if k > 0.03:
            line(c, drawn(np.array([(-40, -40 * s), (40, 40 * s)]), k), 20, 555 + i, col=color(p["fill"]))


@prop(260, 140, stands=False, solid=False, draw=1.0, fill="red", width=260, height=130)
def ring(c, p, t):
    """a hand-drawn circle around something"""
    if p["draw"] > 0.02:
        line(c, ell(0, 0, p["width"] / 2, p["height"] / 2, -2.2, -2.2 + TAU * 1.06 * clamp(p["draw"])), 8, 560, col=color(p["fill"]))


@prop(300, 300, stands=False, solid=False, r=150, fill="amber", n=10)
def burst(c, p, t):
    """short strokes around something that has just happened"""
    a = 1 - smooth(p["u"], 0.55, 0.4)
    k = clamp(p["u"] / 0.22)
    if a > 0:
        for g in np.linspace(0, TAU, int(p["n"]), endpoint=False):
            x, y = math.cos(g), math.sin(g)
            line(c, [(x * p["r"] * lerp(0.7, 1, k), y * p["r"] * lerp(0.7, 1, k)), (x * p["r"] * lerp(0.75, 1.32, k), y * p["r"] * lerp(0.75, 1.32, k))], 7, 565 + int(g * 10), col=color(p["fill"]), a=a)


@prop(300, 300, stands=False, solid=False, r=260, a=0.6)
def shine(c, p, t):
    """a pool of warm light; put it behind something"""
    glow(c, 0, 0, p["r"], p["a"])


@prop(120, 120, stands=False, solid=False)
def zzz(c, p, t):
    for i in range(3):
        text(c, "z", -40 + i * 34 + wave(t, 0.3, i) * 5, 40 - i * 42 - ((t * 18) % 36) * 0.4, 40 + i * 12, bare(), "sans", a=0.35 + 0.5 * bump((t * 0.5 + i * 0.2) % 1, 0, 1))


def nib(name, p):
    """where the pen is right now on a card, paper or book that is being written: (x, y) from its centre"""
    rows, k = rows_of(p.get("text", "")), clamp(p.get("write", 1.0))
    if name == "card":
        z = fit(rows, 264, 58, "kai", 130)
        left, top, step, centred = 0, 12 - (len(rows) - 1) / 2 * z * 1.24, z * 1.24, True
    elif name == "book":
        z = fit(rows, 208, 40)
        left, top, step, centred = -84, (-100 if p.get("title") else -188) + 46, min(66, 270 / max(1, len(rows))), False
    else:
        head = fit([p["title"]], 226, 46) + 16 if p.get("title") else 0
        z = fit(rows, 220, 40)
        k = clamp((k - 0.33) / 0.67) if p.get("title") else k
        left, top, step, centred = -110, -143 + head + z * 0.8, z * 1.3, False
    if not rows:
        return -100 + 200 * k, 0
    i = min(len(rows) - 1, int(k * len(rows)))
    w = width(rows[i], z, "kai")
    return left + (-w / 2 if centred else 0) + w * clamp(k * len(rows) - i), top + i * step
