"""Two kinds of actors, drawn by hand every frame: a small creature and a person. Feet are at (0, 0), y grows downwards."""
import math

import numpy as np
import skia

from .pen import (COLORS, CREAM, INK, SKIN, TAU, bare, bend, box, brush, bump, clamp, color, curve, ell, group, ink, line, mix, poly, rgb, turn,
                  tube, wave)

EYES = ("dot", "wide", "happy", "sleep", "flat", "dizzy")
MOUTHS = ("smile", "big", "o", "flat", "sad", "wavy", "none")
SHAPES = ("egg", "round", "drop", "box")
TOPS = ("sprout", "antenna", "leaf", "bulb", "ears", "none")
HAIR = ("fluffy", "short", "bob", "long", "bun", "cap", "none")

# where the hands go: (left, right) for a creature about 270 high; a person's hands are worked out from the same table
POSES = {
    "stand": ((-116, -92), (116, -92)),
    "wave": ((-116, -92), (124, -232)),
    "cheer": ((-124, -240), (124, -240)),
    "point-right": ((-110, -90), (176, -160)),
    "point-left": ((-176, -160), (110, -90)),
    "point-up": ((-112, -92), (92, -300)),
    "hold": ((-112, -92), (126, -150)),
    "offer": ((40, -120), (150, -140)),
    "carry": ((-84, -318), (84, -318)),
    "hug": ((-52, -92), (52, -92)),
    "think": ((-60, -84), (52, -148)),
    "hips": ((-120, -84), (120, -84)),
    "type": ((-70, -70), (70, -70)),
    "write": ((-112, -92), (116, -112)),
    "shrug": ((-150, -150), (150, -150)),
    "cover": ((-34, -188), (34, -188)),
    "ears": ((-104, -204), (104, -204)),
}
PERSON = {                                                       # a person is taller and thinner, so some hands need their own place
    "stand": ((-104, -172), (104, -172)), "wave": ((-104, -172), (118, -392)), "cheer": ((-118, -420), (118, -420)),
    "point-right": ((-104, -172), (190, -312)), "point-left": ((-190, -312), (104, -172)), "point-up": ((-104, -172), (120, -478)),
    "hold": ((-104, -172), (118, -262)), "offer": ((30, -236), (146, -256)), "carry": ((-112, -500), (112, -500)),
    "hug": ((-40, -228), (40, -228)), "think": ((-52, -206), (46, -334)), "hips": ((-108, -196), (108, -196)),
    "type": ((-62, -186), (62, -186)), "write": ((-104, -172), (112, -206)), "shrug": ((-150, -300), (150, -300)), "cover": ((-34, -422), (34, -422)),
    "ears": ((-92, -426), (92, -426)),
}


def hands(kind, pose, t, loud=0.0, seat=0.0):
    """positions of both hands; a pose may also be written as [[x, up], [x, up]], measured from the feet, or from the table when seated"""
    if isinstance(pose, (list, tuple)):
        l, r = ((p[0], -p[1] - seat) for p in pose)
    else:
        l, r = (POSES if kind == "creature" else PERSON)[pose]
        if pose == "wave":
            r = (r[0] + 14 * wave(t, 1.9), r[1] + 6 * wave(t, 3.8))
        elif pose == "cheer":
            l, r = (l[0], l[1] + 9 * wave(t, 1.7)), (r[0], r[1] + 9 * wave(t, 1.7, 1.4))
        elif pose == "write":
            r = (r[0] + 13 * wave(t, 2.9), r[1] + 7 * wave(t, 5.8))
        elif pose == "type":
            l, r = (l[0], l[1] - 9 * max(0, wave(t, 3.3))), (r[0], r[1] - 9 * max(0, wave(t, 3.3, math.pi)))
        elif pose == "stand":
            b = 3 * wave(t, 0.42)
            l, r = (l[0], l[1] + b), (r[0], r[1] - b)
    lift = 16 * loud if pose in ("stand", "hold", "offer", "shrug") else 0
    return (float(l[0]), float(l[1] - lift * 0.4)), (float(r[0]), float(r[1] - lift))


def blink(t, seed):
    """0-1: how far the eyes are open"""
    return 1 - 0.92 * bump((t + seed * 1.3) % 3.6, 0, 0.16)


def draw_eyes(c, x, y, dx, kind, t, look, opened, col=INK):
    ox, oy = look[0] * 7, look[1] * 6
    for q in (-1, 1):
        ex, ey = x + q * dx + ox, y + oy
        if kind == "dot":
            c.drawOval(skia.Rect.MakeLTRB(ex - 9, ey - 13 * opened, ex + 9, ey + 13 * opened), brush(rgb(col)))
            if opened > 0.5:
                c.drawCircle(ex + 3, ey - 5, 3.2, brush(rgb(CREAM)))
        elif kind == "wide":
            c.drawCircle(ex, ey, 19, brush(rgb(CREAM)))
            c.drawCircle(ex, ey, 19, brush(rgb(col), line=4.5))
            c.drawCircle(ex + look[0] * 5, ey + look[1] * 5, 7.5, brush(rgb(col)))
        elif kind == "happy":
            line(c, ell(ex, ey + 5, 12, 12, math.pi * 1.08, math.pi * 1.92), 6, 3 + q, False, col)
        elif kind == "sleep":
            line(c, ell(ex, ey - 4, 12, 9, 0.15 * math.pi, 0.85 * math.pi), 5.5, 3 + q, False, col)
        elif kind == "flat":
            line(c, [(ex - 12, ey), (ex + 12, ey)], 6, 3 + q, False, col)
        elif kind == "dizzy":
            a = np.linspace(0, TAU * 2.2, 30)
            line(c, np.c_[ex + a * 1.35 * np.cos(a + t * 5 * q), ey + a * 1.35 * np.sin(a + t * 5 * q)], 4, 3 + q, False, col)


def draw_mouth(c, x, y, kind, loud=0.0, col=INK, seed=2):
    if loud > 0.12:                                              # speaking
        ink(c, ell(x, y, 12 + 3 * loud, 5 + 13 * loud), (170, 72, 62), 5, seed, amp=0.4, shade=0, off=(0, 0))
    elif kind == "smile":
        line(c, ell(x, y - 7, 13, 11, 0.12 * math.pi, 0.88 * math.pi), 5, seed, False, col)
    elif kind == "big":
        ink(c, ell(x, y - 4, 17, 20, 0, math.pi), (170, 72, 62), 5, seed, amp=0.5, shade=0, off=(0, 0))
    elif kind == "o":
        ink(c, ell(x, y, 8, 10), (150, 66, 58), 4.5, seed, amp=0.4, shade=0, off=(0, 0))
    elif kind == "flat":
        line(c, [(x - 12, y), (x + 12, y + 1)], 5, seed, False, col)
    elif kind == "sad":
        line(c, ell(x, y + 10, 13, 10, 1.15 * math.pi, 1.85 * math.pi), 5, seed, False, col)
    elif kind == "wavy":
        line(c, curve([(x - 18, y), (x - 9, y - 6), (x, y + 3), (x + 9, y - 6), (x + 18, y)], False), 5, seed, False, col)


def leaf(c, x, y, size, ang, fill=COLORS["green"], seed=1):
    P = curve([(0, 0), (size * 0.35, -size * 0.26), (size * 0.8, -size * 0.20), (size, 0), (size * 0.7, size * 0.18), (size * 0.3, size * 0.16)])
    ink(c, turn(P, ang) + (x, y), fill, 4.5, seed, amp=0.8, shade=0.08)


BODY = {
    "egg": [(0, -268), (62, -248), (98, -170), (106, -92), (84, -46), (0, -34), (-84, -46), (-106, -92), (-98, -170), (-62, -248)],
    "round": [(0, -262), (72, -242), (112, -176), (114, -112), (80, -50), (0, -34), (-80, -50), (-114, -112), (-112, -176), (-72, -242)],
    "drop": [(0, -290), (34, -246), (84, -168), (108, -98), (82, -48), (0, -34), (-82, -48), (-108, -98), (-84, -168), (-34, -246)],
    "box": [(-84, -262), (0, -266), (84, -262), (100, -240), (104, -140), (100, -58), (84, -38), (0, -34), (-84, -38), (-100, -58), (-104, -140), (-100, -240)],
}


def crown(c, cast, st, sw):
    """what grows on a creature's head"""
    kind, t, lag = cast.get("top", "sprout"), st["t"], st["lag"] * 12
    top = {"egg": -262, "round": -256, "drop": -284, "box": -262}[cast.get("shape", "egg")]
    if kind in ("sprout", "leaf"):
        g = st["grow"]
        h = 26 + 44 * g
        sx, sy = sw * 0.8 + lag, top - h
        line(c, curve([(0, top + 8), (sw * 0.3 + lag * 0.4, top - h * 0.5), (sx, sy)], False), 7, 41, False, COLORS["moss"])
        leaf(c, sx, sy + 4, 24 + 40 * g, -28 + sw + lag, seed=42)
        if kind == "sprout":
            leaf(c, sx, sy + 4, 22 + 34 * g, 208 + sw + lag, (166, 186, 140), 43)
        f = st["flower"]
        if f > 0.02:
            for i in range(5):
                a = math.radians(i * 72 + t * 4)
                ink(c, ell(sx + math.cos(a) * 17 * f, sy - 14 + math.sin(a) * 17 * f, 13 * f), COLORS["pink"], 4, 60 + i, amp=0.6, shade=0)
            ink(c, ell(sx, sy - 14, 10 * f), COLORS["amber"], 4, 66, amp=0.4, shade=0)
    elif kind in ("antenna", "bulb"):
        sx, sy = sw + lag * 1.3, top - 52
        line(c, curve([(0, top + 8), (sw * 0.3, top - 26), (sx, sy)], False), 7, 41, False, bare())
        ink(c, ell(sx, sy - 8, 19 if kind == "bulb" else 14, 22 if kind == "bulb" else 14), mix((190, 190, 180), COLORS["amber"], st["grow"]) if kind == "bulb" else COLORS["orange"], 5, 42, amp=0.6)
    elif kind == "ears":
        for q in (-1, 1):
            ink(c, curve([(q * 34, top + 18), (q * 44 + lag, top - 58), (q * 72 + lag, top - 70), (q * 82, top + 40)]), color(cast.get("color"), CREAM), 6, 41 + q, amp=1)


def creature(c, cast, st):
    """an egg-shaped body with a sprout, a badge and thin arms; about 270 high without the sprout"""
    t, sq, body, shape = st["t"], st["sq"], color(cast.get("color"), CREAM), cast.get("shape", "egg")
    feet = color(cast.get("feet"), COLORS["orange"])
    b, sw = wave(t, 0.42, st["seed"]) * 3, wave(t, 0.33, st["seed"]) * 5
    c.save()
    c.translate(st["x"], -st["up"])
    c.rotate(st["lean"])
    c.scale(st["scale"] / math.sqrt(sq), st["scale"] * sq)
    if not cast.get("legs", True) or st["seated"]:
        pass
    else:
        for q in (-1, 1):
            ph = st["walk"] * TAU + (q > 0) * math.pi
            f, fy = math.sin(ph) * st["stride"], -max(0, math.cos(ph)) * 14 * st["stride"]
            fx = q * 34 + f * 20
            tube(c, [(q * 34, -52), (fx, -14 + fy)], 9, body, 20 + q, 5)
            ink(c, ell(fx + 4, -9 + fy, 21, 11), feet, 5, 22 + q, amp=0.8, shade=0.08)
    c.translate(0, b)
    st["item"](c, "behind")
    crown(c, cast, st, sw)
    ink(c, curve(BODY[shape], n=6 if shape == "box" else 9), body, 7, 44, amp=2.2, shade=0.09)
    look = st["look"]
    ex, ey = look[0] * 16, -188 + look[1] * 10
    draw_eyes(c, ex, ey, 30, st["eyes"], t, look, st["open"])
    if cast.get("blush", True):
        for q in (-1, 1):
            c.drawOval(skia.Rect.MakeXYWH(ex + q * 54 - 15, ey + 18, 30, 17), brush(rgb((236, 150, 124), 0.45), blur=3))
    draw_mouth(c, ex + look[0] * 4, ey + 32, st["mouth"], st["loud"])
    if st["badge"]:
        badge(c, st["badge"], st["flip"])
    st["item"](c, "under")
    for h, q in zip(st["hands"], (-1, 1)):
        tube(c, bend(q * 84, -138, h[0], h[1], q * (0.20 if h[1] > -150 else 0.12 if abs(h[0]) > 60 else -0.22)), 15, body, 31 + q, 5)
        ink(c, ell(h[0], h[1], 15, 14), body, 5, 33 + q, amp=0.7, shade=0.06)
    st["item"](c, "over")
    c.restore()


def badge(c, s, flip):
    from .words import text, width
    size = min(32, 32 * 190 / max(1, width(s, 32, "sans")))
    wd = max(92, width(s, size, "sans") + 22)
    with group(c, 0, -96, sx=max(0.04, abs(flip))):
        ink(c, box(-10, -38, 20, 18, 4), COLORS["gold"], 4, 70, amp=0.4, shade=0)
        ink(c, box(-wd / 2, -26, wd, 50, 8), (255, 255, 255), 4.8, 72, amp=0.9, shade=0)
        c.drawRect(skia.Rect.MakeXYWH(-wd / 2 + 4, -22, wd - 8, 8), brush(rgb(COLORS["deep"])))
        text(c, s, 0, 16, size, INK, "sans")


def person(c, cast, st):
    """round head, soft jumper; about 540 high. Seated figures (behind a desk) end at the hem of the jumper"""
    t, look = st["t"], st["look"]
    shirt, skin, hair, legs = color(cast.get("shirt"), (226, 170, 84)), color(cast.get("skin"), SKIN), color(cast.get("hair_color"), (62, 54, 62)), not st["seated"]
    b = wave(t, 0.30, st["seed"]) * 2.5
    c.save()
    c.translate(st["x"], -st["up"])
    c.rotate(st["lean"])
    c.scale(st["scale"] / math.sqrt(st["sq"]), st["scale"] * st["sq"])
    if legs:
        for q in (-1, 1):
            ph = st["walk"] * TAU + (q > 0) * math.pi
            f, lift = math.sin(ph) * 28 * st["stride"], -max(0, math.cos(ph)) * 12 * st["stride"]
            tube(c, [(q * 32, -140), (q * 33 + f * 0.5, -64 + lift * 0.4), (q * 34 + f, -16 + lift)], 27, color(cast.get("trousers"), COLORS["navy"]), 120 + q, 5)
            shoe = np.array([(-24 + q * 6, -18), (q * 4, -27), (24 + q * 8, -14), (26 + q * 8, 0), (-24 + q * 6, 0)]) + (q * 34 + f, lift)
            ink(c, curve(shoe), color(cast.get("shoes"), (120, 74, 58)), 5, 122 + q, amp=0.6)
    c.translate(0, -128 + b)
    st["item"](c, "behind")
    style, lag = cast.get("hair", "fluffy"), st["lag"] * 10
    if style == "long":
        ink(c, curve([(-92, -330), (-104, -230), (-92 + lag, -120), (-40 + lag, -112), (40 + lag, -112), (92 + lag, -120), (104, -230), (92, -330)]), hair, 6, 151, amp=1.6, shade=0)
    ink(c, curve([(-54, -212), (-82, -172), (-86, -60), (-82, 6), (0, 12), (82, 6), (86, -60), (82, -172), (54, -212), (0, -222)]), shirt, 6.5, 140, amp=2)
    for i in range(3):
        line(c, [(-44 + i * 44, -6), (-44 + i * 44, -22)], 4, 150 + i, False, mix(shirt, INK, 0.35))
    ink(c, box(-36, -232, 72, 30, 13), mix(shirt, INK, 0.10), 5.5, 141, amp=1)
    if st["badge"]:
        with group(c, 0, -14, 0, 0.9):
            badge(c, st["badge"], st["flip"])
    c.save()
    c.translate(look[0] * 5, -226 + 10 * st["droop"])
    c.rotate(5 * st["droop"] + lag * 0.15)
    head(c, cast, st, style, hair, skin, lag)
    c.restore()
    st["item"](c, "under")
    for (hx, hy), q in zip(st["hands"], (-1, 1)):
        hy += 128
        tube(c, bend(q * 66, -168, hx, hy, q * (0.18 if hy > -160 else 0.12 if abs(hx) > 60 else -0.20)), 30, shirt, 131 + q, 5.5)
        ink(c, ell(hx, hy, 19, 18), skin, 5, 133 + q, amp=0.8, shade=0.05)
    c.translate(0, 128)
    st["item"](c, "over")
    c.restore()


def head(c, cast, st, style, hair, skin, lag):
    t, look = st["t"], st["look"]
    if style == "bun":
        ink(c, ell(0, -206, 40, 34), hair, 6, 152, amp=1.4, shade=0)
    if style in ("fluffy", "bob", "long", "bun"):
        big = {"fluffy": 104, "bob": 98, "long": 98, "bun": 95}[style]
        rough = 7 if style == "fluffy" else 2
        back = [(math.cos(a) * (big + (rough if i % 2 else -3)), math.sin(a) * (big - 4 + (rough if i % 2 else -3)) - 94) for i, a in enumerate(np.linspace(math.pi * 0.86, math.pi * 2.14, 15))]
        low = [(100, -20), (70, 2), (0, -14), (-70, 2), (-100, -20)] if style == "bob" else [(76, -34), (0, -14), (-76, -34)]
        ink(c, curve([*back, *low]), hair, 6.5, 142, amp=1.6, shade=0)
    if style == "fluffy":
        line(c, curve([(8, -188), (20 + lag * 0.5, -216), (46 + lag, -222 + wave(t, 0.5) * 4)], False), 9, 146, False, hair)
    for q in (-1, 1):
        ink(c, ell(q * 84, -72, 15, 19), skin, 5.5, 143 + q, amp=0.7, shade=0.04)
    ink(c, curve([(0, -156), (54, -146), (82, -104), (80, -56), (48, -16), (0, -4), (-48, -16), (-80, -56), (-82, -104), (-54, -146)]), skin, 6.5, 145, amp=1.4, shade=0.06)
    if style in ("fluffy", "bob", "long", "bun"):
        ink(c, curve([(-86, -92), (-74, -140), (-30, -168), (30, -168), (74, -140), (86, -92), (62, -112), (40, -126), (18, -108), (-8, -128), (-34, -106), (-58, -120)]),
            hair, 4, 147, amp=1.2, shade=0, off=(0, 0))
    elif style == "short":
        ink(c, curve([(-86, -86), (-84, -136), (-44, -172), (10, -178), (62, -160), (88, -116), (86, -86), (70, -116), (20, -132), (-40, -126), (-70, -112)]), hair, 5, 147, amp=1.2, shade=0, off=(0, 0))
    elif style == "cap":
        cloth = color(cast.get("cap_color"), COLORS["deep"])
        ink(c, curve([(-88, -104), (-78, -156), (-30, -184), (30, -184), (78, -156), (88, -104), (0, -118)]), cloth, 6, 147, amp=1.2)
        ink(c, curve([(-20, -116), (60, -124), (128, -104), (120, -92), (50, -98)]), mix(cloth, INK, 0.2), 5.5, 148, amp=0.8, shade=0)
    ex, ey = look[0] * 16, -68 + look[1] * 9
    draw_eyes(c, ex, ey, 33, st["eyes"], t, look, st["open"])
    up, tilt = st["brow"]
    for q in (-1, 1):
        line(c, [(ex + q * 33 - 15, ey - 31 - up * 8 + q * tilt * -7), (ex + q * 33 + 15, ey - 31 - up * 8 + q * tilt * 7)] if q < 0 else
             [(ex + 33 - 15, ey - 31 - up * 8 + tilt * 7), (ex + 33 + 15, ey - 31 - up * 8 - tilt * 7)], 6.5, 148 + q, False, hair if style != "none" else INK, amp=0.6)
        c.drawOval(skia.Rect.MakeXYWH(ex + q * 54 - 15, ey + 18, 30, 17), brush(rgb((232, 132, 106), 0.42), blur=3))
        if cast.get("freckles"):
            for i in range(3):
                c.drawCircle(ex + q * (46 + i * 8), ey + 20 + (i % 2) * 7, 2.4, brush(rgb((176, 112, 82), 0.8)))
        if st["tired"] > 0.05:
            line(c, ell(ex + q * 33, ey + 13, 16, 11, 0.1 * math.pi, 0.9 * math.pi), 4, 149 + q, False, mix(skin, INK, 0.45), clamp(st["tired"]))
        if cast.get("glasses"):
            line(c, ell(ex + q * 33, ey + 1, 26, 25), 4.5, 153 + q, True, INK)
    if cast.get("glasses"):
        line(c, [(ex - 7, ey - 2), (ex + 7, ey - 2)], 4.5, 155, False, INK)
    draw_mouth(c, ex + look[0] * 3, ey + 33, st["mouth"], st["loud"])


def height(kind):
    """how high the top of the head is, for bubbles"""
    return 330 if kind == "creature" else 548


def sweat(c, x, y, s, a):
    c.save()
    c.translate(x, y)
    c.scale(s, s)
    c.drawPath(poly(curve([(0, -20), (12, 4), (0, 16), (-12, 4)])), brush(rgb((120, 176, 196), a)))
    c.drawPath(poly(curve([(0, -20), (12, 4), (0, 16), (-12, 4)])), brush(rgb(INK, a), line=4))
    c.restore()
