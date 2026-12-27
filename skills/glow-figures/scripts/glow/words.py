"""Everything people read: big slanted lines that light up word by word, speech bubbles, tags."""
import difflib
import math
import os
import re

import skia

from .draw import INK, RED, WARM, brush, clamp, group, hot, linear, out, poly, rgb, rounded, smooth, spring, union, white
from .film import W

FACES = {}


def load(folder):
    from .fonts import FONTS
    for k, (_, name) in FONTS.items():
        FACES[k] = skia.Typeface.MakeFromFile(os.path.join(folder, name))


def width(s, size, face="han"):
    f = skia.Font(FACES[face], size)
    return sum(f.getWidths(f.textToGlyphs(s)))


def text(c, s, x, y, size, color=None, face="han", align=0.5, shader=None, blur=0, a=1.0, skew=0.0):
    """align 0 left, .5 centre, 1 right; y is the baseline"""
    f = skia.Font(FACES[face], size)
    f.setSkewX(skew)
    f.setSubpixel(True)
    w = sum(f.getWidths(f.textToGlyphs(s)))
    p = brush(color if color is not None else white(1, a), blur=blur)
    if shader:
        p.setShader(shader)
        p.setAlphaf(a)
    c.drawString(s, x - w * align, y, f, p)
    return w


def when(show, say, on):
    """the second at which each character of the written line lights up, matched to the spoken characters"""
    a, b = [c.lower() for c in show], [c.lower() for c in say]
    at = [None] * len(a)
    for m in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks():
        for k in range(m.size):
            at[m.a + k] = on[min(m.b + k, len(on) - 1)]
    last = None
    for i in range(len(at)):                                     # characters that are not spoken light up with their neighbour
        at[i] = last = at[i] if at[i] is not None else last
    first = next((v for v in at if v is not None), on[0])
    return [first if v is None else v for v in at]


class Line:
    """"大字 [重點]|第二行": spaces separate words, [brackets] take the accent colour, | starts a new row.
    Words wait in dark grey and light up as they are spoken."""

    def __init__(self, show, say, on, start, end, y=440, size=104, big=150):
        self.start, self.end = start, end
        show = show.replace("\n", "|")
        flat = [ch for ch in show if ch not in "[]| \u3000"]
        times = iter(when(flat, [ch for ch in say if ch.isalnum()], on))
        rows = []
        for part in show.split("|"):
            words = []
            for m in re.finditer(r"\[(.+?)\]|([^\s\[\]]+)", part):
                for w in (m[1] or m[2]).split():
                    words.append(([(ch, next(times)) for ch in w], bool(m[1])))
            if words:
                rows.append(words)
        gap = lambda z: z * 0.26
        measure = lambda ws, z: sum(width("".join(ch for ch, _ in w), z) for w, _ in ws) + gap(z) * (len(ws) - 1)
        laid = []
        for ws in rows:
            z = big if all(k for _, k in ws) and (len(rows) > 1 or len(ws) == 1) else size
            if len(rows) == 1 and z == big:
                z = big * 1.25
            if measure(ws, z) > 1000 and len(ws) > 1:            # too wide: break where the two halves are most alike
                k = min(range(1, len(ws)), key=lambda k: max(measure(ws[:k], z), measure(ws[k:], z)))
                laid += [(ws[:k], z), (ws[k:], z)]
            else:
                laid.append((ws, z))
        self.rows, yy = [], y
        for n, (ws, z) in enumerate(laid):
            z = min(z, z * 940 / max(1, measure(ws, z)))
            if n:
                yy += z * 1.16
            x, row = W / 2 - measure(ws, z) / 2, []
            for w, key in ws:
                x0, x1 = x, x + width("".join(ch for ch, _ in w), z)
                for ch, at in w:
                    cw = width(ch, z)
                    row.append((ch, x, cw, at, key, x0, x1))
                    x += cw
                x += gap(z)
            self.rows.append((yy, z, row))
        self.box = (min(r[0][1] for _, _, r in self.rows), y - self.rows[0][1] * 0.88,
                    max(r[-1][1] + r[-1][2] for _, _, r in self.rows), yy + self.rows[-1][1] * 0.16)

    def draw(self, c, t):
        if not self.start - 0.12 <= t <= self.end:
            return False
        k, q = out(t, self.start - 0.12, 0.2), 1 - smooth(t, self.end - 0.16, 0.16)
        if q <= 0.01:
            return False
        rise, blur = (1 - q) * -26, (1 - q) * 10
        for y, z, row in self.rows:
            f = skia.Font(FACES["han"], z)
            f.setSkewX(-0.2)
            f.setSubpixel(True)
            for ch, x, w, at, key, x0, x1 in row:
                lit, flash = smooth(t, at - 0.05, 0.13), math.exp(-max(0, t - at) * 5) * (t > at - 0.05)
                pop, gy = 1 + 0.10 * math.exp(-max(0, t - at) * 11) * (t > at - 0.02) * (1.6 if key else 1), y + rise + (1 - k) * 14
                with group(c, x + w / 2, gy - z * 0.36, 0, pop):
                    dx, dy = -w / 2, z * 0.36
                    if lit < 1:
                        c.drawString(ch, dx, dy, f, brush(white(0.30, k * q * (1 - lit) * 0.8), blur=blur))
                    if lit > 0 and key:
                        g = lambda a: hot(x0 - x - w / 2, x1 - x - w / 2, dy - z * 0.7, dy, a)
                        c.drawString(ch, dx, dy, f, brush(shader=g(q * lit * (0.45 + 0.5 * flash)), blur=z * 0.20))
                        c.drawString(ch, dx, dy, f, brush(shader=g(q * lit), blur=blur))
                        c.drawString(ch, dx, dy, f, brush(white(1, q * flash * 0.6 * lit), blur=blur))
                    elif lit > 0:
                        c.drawString(ch, dx, dy, f, brush(white(1, q * lit * (0.22 + 0.55 * flash)), blur=z * 0.16))
                        c.drawString(ch, dx, dy, f, brush(white(1, q * lit), blur=blur))
        return True


def bubble_box(s, size):
    s = s.replace("\n", "|")
    rows = s.split("|")
    return max(width(r, size, "round") for r in rows) + size * 1.15, size * (0.65 + 1.2 * len(rows))


def bubble(c, s, x, y, t, start, end, size=64, key=False, tail=True):
    """(x, y) is the tip of the tail, in screen coordinates; the body moves sideways to stay on the picture. Returns its box"""
    s = s.replace("\n", "|")
    k, q = spring(t, start, 3.4, 0.42), 1 - smooth(t, end - 0.14, 0.14)
    if k <= 0 or q <= 0 or t < start:
        return None
    w, h = bubble_box(s, size)
    if w > 1000:
        size *= 1000 / w
        w, h = bubble_box(s, size)
    shift = clamp(x, 40 + w / 2, W - 40 - w / 2) - x
    with group(c, x, y, (1 - min(k, 1.2)) * 8, k * (0.85 + 0.15 * q)):
        tip = clamp(0, shift - w / 2 + 60, shift + w / 2 - 60)
        b = union(rounded(-w / 2 + shift, -h - 34, w, h, 30), poly((tip - 24, -40), (tip + 28, -40), (0, 0))) if tail else rounded(-w / 2 + shift, -h - 34, w, h, 30)
        c.drawPath(b, brush(rgb(RED if key else WARM, 0.4 * q), blur=24))
        c.drawPath(b, brush(shader=hot(-w / 2 + shift, w / 2 + shift, -h, 0, q) if key else linear(0, -h - 34, 0, 0, [white(1, q), white(0.86, q)])))
        n = int((t - start) / 0.05) + 1
        for i, row in enumerate(s.split("|")):                   # letters are typed in, 20 a second
            text(c, row[:max(0, n)], shift - width(row, size, "round") / 2, -h - 34 + size * (1.18 + 1.2 * i), size, rgb(INK, q), "round", 0)
            n -= len(row)
    return x + shift - w / 2, y - h - 34, x + shift + w / 2, y


def tag(c, s, x, y, size=50, key=False, a=1.0, lum=1.0, rot=0.0, scale=1.0):
    """small white label with black words"""
    w, h = width(s, size) + size * 0.9, size * 1.5
    with group(c, x, y, rot, scale):
        b = rounded(-w / 2, -h / 2, w, h, 14)
        c.drawPath(b, brush(rgb(RED if key else WARM, 0.30 * a * lum), blur=16))
        c.drawPath(b, brush(shader=hot(-w / 2, w / 2, -h / 2, h / 2, a) if key else linear(0, -h / 2, 0, h / 2, [white(0.97 * lum, a), white(0.84 * lum, a)])))
        text(c, s, 0, size * 0.36, size, rgb((18, 11, 9), a))
    return w, h
