"""Objects. A prop is a function that draws around its own centre:

    @prop(w=240, h=240, fill=0.0)            # its size, and its values with defaults
    def jar(c, p, t): ...                    # c canvas, p values at this moment, t seconds of the film

Every number can be changed over time from film.json. p also holds "u" (seconds since it appeared), "lum" and "at" (mesh anchor)."""
import math
import random

import skia

from .draw import (INK, ORANGE, PINK, RED, WARM, brush, clamp, curve, group, halo, hot, lerp, linear, out, oval, poly, radial, rgb, rounded,
                   skin, union, white)
from .words import tag, text, width

PROPS = {}
EXTRA = "zZ一二三四五六日月年0123456789:%"


def prop(w=300, h=300, stands=True, solid=True, **defaults):
    """stands: rests on the floor unless "up" says otherwise; otherwise it hangs or floats and "up" is needed.
    solid=False: words may lie over it without a warning (rain, sparks)"""
    def add(fn):
        PROPS[fn.__name__] = {"fn": fn, "w": w, "h": h, "stands": stands, "solid": solid, "defaults": {"lum": 0.4, **defaults}}
        return fn
    return add


def lamp_on(color, k):
    """an accent colour between off (dark) and on"""
    return tuple(lerp(v * 0.30, v, clamp(k)) for v in color)


def check(c, x, y, r, k=1.0, key=True, a=1.0, thick=0.30):
    """a tick that is drawn from 0 to k"""
    if k <= 0:
        return
    pts = [(x - r * 0.62, y + r * 0.02), (x - r * 0.16, y + r * 0.46), (x + r * 0.70, y - r * 0.52)]
    k1, k2 = clamp(k / 0.35), clamp((k - 0.35) / 0.65)
    line = [pts[0], (lerp(pts[0][0], pts[1][0], k1), lerp(pts[0][1], pts[1][1], k1))]
    if k2 > 0:
        line.append((lerp(pts[1][0], pts[2][0], k2), lerp(pts[1][1], pts[2][1], k2)))
    p = poly(*line, close=False)
    c.drawPath(p, brush(rgb(RED, 0.6 * a) if key else white(1, 0.5 * a), blur=r * 0.16, line=r * thick))
    c.drawPath(p, brush(white(1, a), line=r * thick, shader=hot(x - r * 0.6, x + r * 0.7, y, y, a) if key else None))


def cross(c, x, y, r, k=1.0, a=1.0):
    for i, s in enumerate((1, -1)):
        u = clamp(k * 2 - i)
        if u > 0:
            p = poly((x - r * 0.5, y - r * 0.5 * s), (x - r * 0.5 + r * u, y - r * 0.5 * s + r * s * u), close=False)
            c.drawPath(p, brush(rgb(RED, 0.6 * a), blur=r * 0.16, line=r * 0.28))
            c.drawPath(p, brush(line=r * 0.26, shader=hot(x - r * 0.5, x + r * 0.5, y, y, a)))


def pane(c, p, x, y, w, h, r=16, glow=0.0):
    """a dark window to put something bright into; warm light inside when glow > 0"""
    b = rounded(x, y, w, h, r)
    c.drawPath(b, brush(rgb((8, 6, 6))))
    if glow > 0:
        c.drawPath(b, brush(shader=radial(x + w / 2, y + h * 0.4, max(w, h) * 0.8, [rgb((255, 240, 216), 0.05 + 0.42 * glow), rgb((255, 214, 170), 0.02 + 0.12 * glow)])))
    c.save()
    c.clipPath(b, skia.ClipOp.kIntersect, True)
    c.drawPath(b, brush(rgb((0, 0, 0), 0.75), blur=14, line=22))
    c.restore()
    return b


# ---------- hanging and standing furniture
@prop(420, 420, stands=False, label="", open=0.0, light=0.0, check=0.0, cross=0.0, wires=1, text="", content=None, lum=0.22)
def box(c, p, t):
    """a hanging cabinet with two doors: open it (0-1) to show words or another prop inside; a tick or cross can sit on the doors"""
    if p["wires"]:
        for q in (-150, 150):
            c.drawLine(q, -205, q, -2600, brush(white(0.34), line=4))
    b = rounded(-210, -210, 420, 420, 34)
    if p["light"] > 0:
        c.drawPath(b, brush(rgb((255, 226, 190), 0.45 * p["light"]), blur=60))
    skin(c, b, p["lum"] + 0.15 * p["light"], p["at"], 0.5, 18, cut=False)
    inner = pane(c, p, -180, -180, 360, 360, glow=p["light"] if p["open"] > 0 else 0)
    c.save()
    c.clipPath(inner, skia.ClipOp.kIntersect, True)
    if p["open"] > 0:
        inside(c, p, t, 300, 300)
    for q in (-1, 1):
        with group(c, q * p["open"] * 181, 0):
            d = rounded(-180 if q < 0 else 0, -180, 180, 360, 4)
            skin(c, d, 0.24, p["at"], 0.5, 10, cut=False)
            c.save()
            c.clipPath(d)
            check(c, 0, 0, 128, p["check"])
            cross(c, 0, 0, 200, p["cross"])
            c.restore()
            c.drawPath(rounded(-26 if q < 0 else 14, -34 if p["check"] + p["cross"] <= 0 else 128, 12, 40, 6), brush(white(0.62)))
    c.restore()
    if p["label"]:
        tag(c, p["label"], 0, -262, 56, lum=0.7 + 0.3 * clamp(p["lum"] * 2))


def inside(c, p, t, w, h):
    """what a box, screen or phone shows: "text" and/or "content": {"t": "clock", ...}"""
    q = p.get("content")
    if q:
        k = min(w / q["_w"], h / q["_h"]) * 0.92
        with group(c, 0, -20 if p.get("text") else 0, 0, k * (0.82 if p.get("text") else 1)):
            q["_draw"](c, t, p["u"])
    if p.get("text"):
        rows = str(p["text"]).split("|")
        z = min(76, *(76 * (w - 20) / max(1, width(r, 76)) for r in rows))
        for i, r in enumerate(rows):
            text(c, r, 0, (h * 0.40 if q else 0) + z * 0.36 + (i - (len(rows) - 1) / 2) * z * 1.25, z)


@prop(520, 420, text="", content=None, light=1.0, lum=0.35)
def screen(c, p, t):
    """a monitor on its foot"""
    skin(c, union(rounded(-34, 120, 68, 74, 6), rounded(-110, 184, 220, 26, 12)), p["lum"] * 0.8, p["at"], 0.4, 10, cut=False)
    b = rounded(-260, -210, 520, 340, 28)
    if p["light"] > 0:
        c.drawPath(b, brush(rgb((255, 236, 210), 0.35 * p["light"]), blur=50))
    skin(c, b, p["lum"], p["at"], 0.5, 16, cut=False)
    w = pane(c, p, -236, -186, 472, 292, 14, p["light"])
    c.save()
    c.clipPath(w, skia.ClipOp.kIntersect, True)
    c.translate(0, -40)
    inside(c, p, t, 440, 250)
    c.restore()


@prop(230, 420, stands=False, text="", content=None, light=1.0, badge=0, buzz=0.0, lum=0.4)
def phone(c, p, t):
    """buzz (0-1) makes it shake, badge is the red number of unread messages"""
    with group(c, math.sin(t * 90) * 5 * p["buzz"], 0, math.sin(t * 70) * 2.5 * p["buzz"]):
        b = rounded(-115, -210, 230, 420, 40)
        if p["light"] > 0:
            c.drawPath(b, brush(rgb((255, 236, 210), 0.45 * p["light"]), blur=44))
        skin(c, b, p["lum"], p["at"], 0.45, 12, cut=False)
        w = pane(c, p, -99, -194, 198, 388, 28, p["light"])
        c.drawPath(w, brush(rgb((255, 242, 222), 0.34 * p["light"])))      # small in a hand it still has to read as a lit screen
        c.save()
        c.clipPath(w, skia.ClipOp.kIntersect, True)
        inside(c, p, t, 186, 330)
        if not p["text"] and not p.get("content"):               # nothing to show: a few messages
            for i, (x, w) in enumerate(((-84, 110), (-30, 114), (-84, 84), (-6, 90))):
                c.drawPath(rounded(x, -150 + i * 72, w, 46, 20), brush(white(0.9 if x < -50 else 0.45, 0.8 * p["light"])))
        c.restore()
        if p["badge"] >= 0.5:
            with group(c, 104, -198):
                c.drawCircle(0, 0, 44, brush(rgb(RED, 0.6), blur=18))
                c.drawCircle(0, 0, 42, brush(shader=hot(-42, 42)))
                n = str(round(p["badge"]))
                text(c, n, 0, 19, 54 if len(n) < 3 else 40, rgb(INK))


@prop(270, 270, stands=False, hour=9.0, lum=0.5)
def clock(c, p, t):
    """hour 0-24 with fractions; change it over time and the hands run"""
    skin(c, oval(0, 0, 135), p["lum"], p["at"], 0.5, 20)
    c.drawPath(oval(0, 0, 108), brush(rgb((10, 8, 8), 0.86)))
    for i in range(12):
        a = math.radians(i * 30)
        r = 88 if i % 3 else 84
        c.drawCircle(math.sin(a) * r, -math.cos(a) * r, 4 if i % 3 else 7, brush(white(0.85)))
    for turn, n, w, col in ((p["hour"] / 12, 50, 13, white(1)), (p["hour"], 78, 8, None)):
        a = turn * 2 * math.pi
        x, y = math.sin(a) * n, -math.cos(a) * n
        c.drawPath(poly((0, 0), (x, y), close=False), brush(col or white(1), line=w, shader=None if col else hot(-80, 80, -80, 80)))
    c.drawCircle(0, 0, 9, brush(white(1)))


@prop(560, 200, stands=False, value=0.0, digits=0, before="", after="", label="", key=0)
def counter(c, p, t):
    """a big number that runs: change "value" over time. key 1 = accent colour"""
    s = f"{p['before']}{p['value']:,.{int(p['digits'])}f}{p['after']}"
    z = min(190, 190 * 900 / max(1, width(s, 190)))
    sh = hot(-width(s, z) / 2, width(s, z) / 2) if p["key"] >= 0.5 else None
    text(c, s, 0, z * 0.36, z, shader=sh, blur=24, a=0.45)
    text(c, s, 0, z * 0.36, z, shader=sh)
    if p["label"]:
        text(c, p["label"], 0, -z * 0.62, 54, white(0.75))


@prop(600, 560, stands=False, rows=(), done=0.0, title="", bad=(), lum=0.3)
def todo(c, p, t):
    """a list on a hanging board; "done" 2.5 = two rows ticked, the third half drawn. Rows in "bad" (1, 2, ...) get a cross"""
    n = len(p["rows"])
    hh = 70 + 104 * n + (84 if p["title"] else 0)
    skin(c, rounded(-300, -hh / 2, 600, hh, 34), p["lum"], p["at"], 0.55, 18, cut=False)
    y = -hh / 2 + 88
    if p["title"]:
        text(c, p["title"], -250, y, 54, white(0.8), align=0)
        y += 92
    for i, r in enumerate(p["rows"]):
        c.drawPath(rounded(-256, y - 50, 62, 62, 14), brush(white(0.75), line=6))
        k = clamp(p["done"] - i)
        if i + 1 in p["bad"]:
            cross(c, -225, y - 19, 54, k)
        else:
            check(c, -221, y - 23, 44, k)
        z = min(60, 60 * 430 / max(1, width(r, 60)))
        text(c, r, -168, y + 2, z, white(1 if k <= 0 else 0.7), align=0)
        y += 104


@prop(620, 440, values=(3, 5, 8), names=(), grow=1.0, key=0, lum=0.55)
def bars(c, p, t):
    """a bar chart whose bars rise with grow 0-1; bar number "key" takes the accent colour"""
    n, top = len(p["values"]), max(p["values"]) or 1
    w = min(130, 560 / n * 0.66)
    for i, v in enumerate(p["values"]):
        x, k = (i - (n - 1) / 2) * 560 / n, out(p["grow"] * (1 + 0.15 * n) - 0.15 * i)
        h = max(8, 330 * v / top * k)
        b = rounded(x - w / 2, 160 - h, w, h, min(18, h / 2))
        if int(p["key"]) == i + 1:
            c.drawPath(b, brush(rgb(RED, 0.7), blur=26))
            c.drawPath(b, brush(shader=hot(x - w / 2, x + w / 2, 160, 160 - h)))
        else:
            skin(c, b, p["lum"], p["at"], 0.5, 12, cut=False)
        if k > 0.5:
            text(c, f"{v:g}", x, 142 - h, 48, white(1, (k - 0.5) * 2))
        if i < len(p["names"]):
            text(c, p["names"][i], x, 212, min(46, 46 * 540 / n / max(1, width(p["names"][i], 46))), white(0.75))


@prop(300, 320, stands=False, big="1", small="", lum=0.55)
def calendar(c, p, t):
    """a page of a tear-off calendar: big word, small word above it"""
    skin(c, rounded(-150, -160, 300, 320, 24), p["lum"], p["at"], 0.35, 14)
    c.drawPath(rounded(-150, -160, 300, 74, 24), brush(shader=hot(-150, 150)))
    if p["small"]:
        text(c, p["small"], 0, -106, 50, rgb(INK))
    s = str(p["big"])
    text(c, s, 0, 92, min(170, 170 * 240 / max(1, width(s, 170))), rgb(INK))


@prop(300, 560, open=0.0, light=1.0, lum=0.32)
def door(c, p, t):
    """opens (0-1) onto warm light. With "leaf" only the moving part is drawn, over a figure that is coming through"""
    k = clamp(p["open"])
    if not p.get("leaf"):
        hole = rounded(-140, -270, 280, 550, 10)
        skin(c, rounded(-164, -294, 328, 574, 16), p["lum"], p["at"], 0.5, 14, cut=False)
        c.drawPath(hole, brush(rgb((8, 6, 6))))
    if k > 0 and not p.get("leaf"):
        c.drawPath(hole, brush(rgb((255, 226, 190), 0.55 * k * p["light"]), blur=60))
        c.drawPath(hole, brush(shader=linear(0, -270, 0, 280, [rgb((255, 246, 228), p["light"]), rgb((255, 206, 160), 0.8 * p["light"])])))
    w = 280 * (1 - 0.80 * k)
    d = poly((-140, -270), (-140 + w, -270 - 26 * k), (-140 + w, 280 + 26 * k), (-140, 280))
    skin(c, d, p["lum"] * 1.1, p["at"], 0.5, 14)
    c.drawCircle(-140 + w * 0.84, 20, 11, brush(shader=hot(-20, 140)))


@prop(620, 260, stands=True, blanket=0.0, lum=0.34)
def bed(c, p, t):
    """blanket 0-1 covers whoever lies in it: give the bed "front": true"""
    skin(c, union(rounded(-310, -120, 40, 250, 14), rounded(282, -20, 34, 150, 14)), p["lum"] * 0.8, p["at"], 0.5, 12, cut=False)
    skin(c, rounded(-280, 10, 570, 84, 22), p["lum"], p["at"], 0.5, 16)
    skin(c, rounded(-262, -44, 150, 66, 30), p["lum"] * 1.7, p["at"], 0.4, 14)
    if p["blanket"] > 0:
        k = p["blanket"]
        b = 88 * k + 3 * math.sin(t * 2.1)
        skin(c, union(rounded(-128, 26 - b, 408, 60 + b, 46), oval(20, 34 - b, 120, 40), oval(170, 40 - b, 100, 34)), min(1, p["lum"] * 1.5), p["at"], 0.5, 16)
        skin(c, rounded(-140, 14 - b, 200, 48, 24), min(1, p["lum"] * 2.1), p["at"], 0.45, 13)


@prop(560, 230, lum=0.3)
def table(c, p, t):
    for q in (-1, 1):
        skin(c, rounded(q * 236 - 16, -80, 32, 195, 8), p["lum"] * 0.8, p["at"], 0.5, 10, cut=False)
    skin(c, rounded(-280, -115, 560, 44, 18), p["lum"], p["at"], 0.5, 14)


# ---------- things
@prop(150, 170, steam=1.0, lum=0.7)
def mug(c, p, t):
    c.drawPath(curve((62, -30), (120, -34, 120, 44, 58, 40)), brush(white(0.25 + 0.6 * p["lum"]), line=17))
    skin(c, curve((-70, -60), (-66, 20, -60, 62, -44, 84), (44, 84), (60, 62, 66, 20, 70, -60), close=True), p["lum"], p["at"], 0.4, 16)
    for i in range(3 if p["steam"] > 0.02 else 0):
        k = (t * 0.45 + i / 3) % 1
        c.drawPath(curve((-26 + i * 26, -76 - k * 70), (-44 + i * 26, -104 - k * 70, -8 + i * 26, -118 - k * 70, -26 + i * 26, -146 - k * 70)),
                   brush(white(1, 0.5 * p["steam"] * math.sin(math.pi * k)), blur=5, line=9))


@prop(300, 400, grow=1.0, wilt=0.0, flower=0.0, lum=0.75)
def plant(c, p, t):
    """grow 0-1 from the soil, wilt 0-1 hangs down and goes dark, flower 0-1 opens"""
    g, w = clamp(p["grow"], 0.02, 1.2), clamp(p["wilt"])
    lum, sway = p["lum"] * (1 - 0.6 * w), math.sin(t * 1.7) * 5 * (1 - w)
    tip = (sway + 74 * w, 70 - 230 * g * (1 - 0.35 * w))
    c.drawPath(curve((0, 80), (sway * 0.4, 70 - 130 * g, *tip)), brush(white(0.2 + 0.6 * lum), line=12))
    for i in range(5):
        k = (i + 1) / 5.4
        s = clamp(g * 1.25 - k * 0.9 + 0.25)
        q = -1 if i % 2 else 1
        x, y = tip[0] * k * k, 80 + (tip[1] - 80) * k
        with group(c, x, y, q * (52 + 74 * w) + sway * 0.7, s * (1.12 - 0.10 * i)):
            skin(c, curve((0, 0), (-32, -34, -26, -88, 0, -124), (26, -88, 32, -34, 0, 0), close=True), lum, p["at"], 0.4, 13)
            c.drawPath(poly((0, -12), (0, -94), close=False), brush(rgb((0, 0, 0), 0.3), line=3))
    if p["flower"] > 0.02:
        with group(c, *tip, 130 * w + sway, p["flower"]):
            for i in range(6):
                with group(c, 0, 0, i * 60):
                    c.drawPath(oval(0, -36, 20, 32), brush(shader=linear(0, -70, 0, 0, [rgb(ORANGE), rgb(PINK)])))
            c.drawCircle(0, 0, 18, brush(white(1)))
            c.drawCircle(0, 0, 60, brush(rgb(RED, 0.4), blur=26))
    skin(c, poly((-86, 78), (86, 78), (66, 200), (-66, 200)), p["lum"] * 0.5, p["at"], 0.5, 14)
    skin(c, rounded(-98, 66, 196, 40, 12), p["lum"] * 0.62, p["at"], 0.45, 10)


@prop(240, 160, stands=False, eyes=0, lum=0.9)
def letter(c, p, t):
    b = rounded(-120, -78, 240, 156, 12)
    halo(c, b, p["lum"] * 0.6)
    c.drawPath(b, brush(shader=linear(0, -78, 0, 78, [white(0.88 * p["lum"]), white(0.68 * p["lum"])])))
    c.drawPath(poly((-112, -68), (0, 14), (112, -68), close=False), brush(white(0.3), line=5))
    c.drawPath(b, brush(white(1), line=3))
    if p["eyes"]:
        for q in (-1, 1):
            c.drawPath(rounded(q * 30 - 8, 30, 16, 30, 8), brush(rgb(INK)))


@prop(300, 210, pages=0.0, lum=0.7)
def book(c, p, t):
    """an open book; change "pages" over time and the leaves turn"""
    for q in (-1, 1):
        skin(c, curve((0, 60), (q * 60, 28, q * 148, 60), (q * 148, -76), (q * 60, -108, 0, -76), close=True), p["lum"], p["at"], 0.4, 12)
        for i in range(4):
            c.drawPath(curve((q * 24, -52 + i * 28), (q * 70, -74 + i * 28, q * 124, -52 + i * 28)), brush(rgb((0, 0, 0), 0.35), line=6))
    k = p["pages"] % 1
    if k > 0.01:
        a = math.cos(math.pi * k)
        h = math.sin(math.pi * k) * 50
        skin(c, curve((0, 60), (a * 70, 40 - h, a * 146, 56 - h), (a * 146, -80 - h), (a * 70, -96 - h, 0, -76), close=True), p["lum"] * 1.1, p["at"], 0.35, 10)


@prop(170, 300, stands=False, on=0.0, wires=1, lum=0.35)
def bulb(c, p, t):
    """a hanging light bulb, on 0-1"""
    on = clamp(p["on"], 0, 1.4)
    if p["wires"]:
        c.drawLine(0, -110, 0, -2600, brush(white(0.4), line=5))
    g = curve((-34, -56), (-40, -10, -86, 6, -86, 62), (-86, 156, 86, 156, 86, 62), (86, 6, 40, -10, 34, -56), close=True)
    if on > 0:
        c.drawCircle(0, 60, 260, brush(shader=radial(0, 60, 260, [rgb((255, 226, 180), 0.55 * on), rgb((255, 180, 120), 0)]), plus=True))
        c.drawPath(g, brush(rgb((255, 220, 170), 0.8 * on), blur=34))
    skin(c, g, p["lum"] + 0.7 * on, p["at"], 0.3, 18)
    c.drawPath(poly((-22, 72), (-10, 34), (0, 66), (10, 34), (22, 72), close=False), brush(shader=hot(-22, 22, a=0.35 + 0.65 * clamp(on)), line=7))
    skin(c, rounded(-38, -112, 76, 62, 10), 0.5, p["at"], 0.4, 8)


@prop(200, 190, on=0.0, lum=0.6)
def siren(c, p, t):
    """a warning light that turns when on"""
    on = clamp(p["on"])
    d = curve((-78, 52), (-84, -96, 84, -96, 78, 52), close=True)
    if on > 0:
        c.drawPath(d, brush(rgb(RED, 0.8 * on), blur=60))
        for q in (0, 180):
            with group(c, 0, -8, math.sin(t * 5.2) * 52 + q - 90):
                c.drawPath(poly((0, -6), (420, -96), (420, 96), (0, 6)), brush(shader=radial(0, 0, 420, [rgb(ORANGE, 0.5 * on), rgb(PINK, 0)]), blur=10, plus=True))
    c.drawPath(d, brush(shader=linear(-70, -70, 70, 60, [rgb(lamp_on(k, on)) for k in (ORANGE, RED, PINK)])))
    c.drawCircle(-34, -26, 13, brush(white(1, 0.35 + 0.4 * on), blur=4))
    c.drawPath(rounded(-96, 50, 192, 36, 10), brush(shader=linear(0, 50, 0, 86, [white(0.75), white(0.42)])))


@prop(200, 180, stands=False, beat=0.0, broken=0.0)
def heart(c, p, t):
    """beat: beats per second. broken 0-1 splits it"""
    k = 1 + 0.10 * abs(math.sin(math.pi * t * p["beat"])) ** 6 if p["beat"] else 1
    h = curve((0, 84), (-150, -14, -94, -112, -30, -84), (-10, -76, 0, -58, 0, -48), (0, -58, 10, -76, 30, -84), (94, -112, 150, -14, 0, 84), close=True)
    crack = [(0, -120), (-16, -40), (14, -6), (-10, 34), (0, 100)]
    for q in (-1, 1):
        with group(c, q * 26 * p["broken"], 8 * p["broken"], q * 12 * p["broken"], k):
            if p["broken"] > 0:
                c.clipPath(poly(*crack, (q * 200, 100), (q * 200, -120)))
            c.drawPath(h, brush(rgb(RED, 0.6), blur=26))
            c.drawPath(h, brush(shader=hot(-90, 90, -80, 60)))
        if p["broken"] <= 0:
            break


@prop(360, 230, stands=False, rain=0.0, lum=0.5)
def cloud(c, p, t):
    if p["rain"] > 0:
        r = random.Random(3)
        for i in range(26):
            x, k = r.uniform(-140, 140), (r.random() + t * r.uniform(1.3, 1.8)) % 1
            c.drawPath(poly((x, 50 + k * 520), (x - 5, 84 + k * 520), close=False), brush(white(1, 0.5 * p["rain"] * (1 - k)), line=5))
    skin(c, union(oval(-90, 26, 86, 66), oval(0, -26, 104, 92), oval(96, 20, 82, 70), rounded(-160, 20, 326, 74, 37)), p["lum"], p["at"], 0.5, 22)


@prop(150, 150, stands=False, text="$", spin=0.0)
def coin(c, p, t):
    w = math.cos(math.pi * 2 * p["spin"])
    with group(c, 0, 0, 0, (max(0.06, abs(w)), 1)):
        c.drawCircle(0, 0, 74, brush(rgb(ORANGE, 0.6), blur=24))
        c.drawCircle(0, 0, 72, brush(shader=hot(-72, 72, -72, 72)))
        c.drawCircle(0, 0, 56, brush(white(1, 0.55), line=6))
        text(c, p["text"], 0, 28, 78, rgb(INK))


# ---------- signs and moments
@prop(400, 90, stands=False, text="", key=0, size=60)
def sign(c, p, t):
    """a white label with black words; key 1 = accent colour"""
    tag(c, p["text"], 0, 0, p["size"], p["key"] >= 0.5)


@prop(200, 200, stands=False, draw=1.0)
def tick(c, p, t):
    check(c, 0, 0, 110, p["draw"])


@prop(200, 200, stands=False, draw=1.0)
def wrong(c, p, t):
    cross(c, 0, 0, 170, p["draw"])


@prop(300, 200, solid=False, stands=False)
def zzz(c, p, t):
    for i in range(3):
        k = (t * 0.55 + i / 3) % 1
        text(c, "z", k * 60 + math.sin(k * 6 + i) * 8, 60 - k * 150, 34 + k * 40, white(1, math.sin(math.pi * k)), "round")


@prop(1400, 1400, solid=False, stands=False, n=60, size=1.0)
def burst(c, p, t):
    """sparks that fly out once, with a ring of light"""
    u, r = p["u"], random.Random(4)
    if u < 1.1:
        k = out(u, 0, 1.1, 2)
        c.drawCircle(0, 0, 60 + 1150 * k * p["size"], brush(rgb((255, 236, 210), 0.5 * (1 - k)), blur=26, line=60 * (1 - k) + 4, plus=True))
    for _ in range(int(p["n"])):
        a, v, life, s = r.uniform(0, math.tau), r.uniform(300, 1100) * p["size"], r.uniform(0.9, 2.0), r.uniform(4, 13)
        d, q = v * (1 - math.exp(-u * 2.2)) * 0.8, 1 - u / life
        if q > 0:
            c.drawCircle(math.cos(a) * d, math.sin(a) * d * 0.8 + 190 * u * u, s, brush(rgb(r.choice((ORANGE, PINK, WARM, WARM)), q), blur=s * 0.3, plus=True))


@prop(1600, 2200, solid=False, stands=False, power=1.0, wind=0.0)
def rain(c, p, t):
    """across the whole stage; place it at x 0, up 700"""
    r = random.Random(8)
    for i in range(int(130 * clamp(p["power"]))):
        x, k, z = r.uniform(-800, 800), (r.random() + t * r.uniform(0.9, 1.5)) % 1, r.uniform(0.5, 1)
        c.drawPath(poly((x + p["wind"] * k * 300, -1100 + k * 1800), (x + p["wind"] * (k * 300 + 12), -1100 + k * 1800 + 60 * z), close=False),
                   brush(white(1, 0.34 * z), line=3.5 * z))
