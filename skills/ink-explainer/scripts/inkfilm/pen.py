"""The hand: ink lines that tremble a little, colour that misses the line by a hair, paper and night backgrounds.
Shapes are arrays of points; the wobble is added while drawing. Everything runs on the CPU with skia."""
import contextlib
import math
import random

import numpy as np
import skia

W, H, TAU = 1080, 1920, math.tau
INK, CREAM, PAPER, NIGHT = (38, 50, 56), (255, 250, 239), (244, 235, 219), (24, 41, 50)
SKIN = (246, 210, 178)
COLORS = {
    "ink": INK, "cream": CREAM, "paper": (236, 226, 204), "white": (255, 255, 255), "amber": (242, 190, 104), "gold": (248, 205, 128), "orange": (217, 116, 72),
    "red": (196, 80, 62), "pink": (244, 170, 140), "green": (143, 166, 136), "moss": (98, 122, 96), "blue": (160, 192, 200), "deep": (74, 112, 124),
    "navy": (72, 92, 112), "grey": (150, 160, 158), "wood": (190, 148, 104), "brown": (158, 116, 78), "sky": (190, 216, 214), "dusk": (44, 62, 96),
}
NOW = [0.0]                                                      # the current second, for the trembling
NIGHTFALL = [False]                                              # is the scene being painted a night scene?


def color(v, default=CREAM):
    """a name from COLORS, "#rrggbb" or an (r, g, b) tuple"""
    if v is None:
        return default
    if isinstance(v, str):
        if v.startswith("#"):
            return tuple(int(v[i:i + 2], 16) for i in (1, 3, 5))
        if v not in COLORS:
            raise ValueError(f"no colour called {v!r}; there are: {', '.join(COLORS)}, or use \"#rrggbb\"")
        return COLORS[v]
    return tuple(v)


# ---------- time
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def lerp(a, b, k):
    return a + (b - a) * k


def mix(a, b, k):
    return tuple(lerp(x, y, k) for x, y in zip(a, b))


def smooth(t, a, d=0.5):
    k = clamp((t - a) / d)
    return k * k * (3 - 2 * k)


def out(t, a, d=0.5, p=3):
    return 1 - (1 - clamp((t - a) / d)) ** p


def into(t, a, d=0.5, p=2):
    return clamp((t - a) / d) ** p


def spring(t, a, f=1.7, z=0.42):
    x = t - a
    if x <= 0:
        return 0.0
    w, q = TAU * f, math.sqrt(1 - z * z)
    return 1 - math.exp(-z * w * x) * (math.cos(w * q * x) + z / q * math.sin(w * q * x))


def bump(t, a, d):
    k = (t - a) / d
    return math.sin(math.pi * k) if 0 < k < 1 else 0.0


def wave(t, f=1.0, s=0.0):
    return math.sin(t * f * TAU + s)


# ---------- paint
def rgb(c, a=1.0):
    return skia.Color(int(clamp(c[0], 0, 255)), int(clamp(c[1], 0, 255)), int(clamp(c[2], 0, 255)), int(255 * clamp(a)))


def brush(col=0xFFFFFFFF, blur=0, line=0, shader=None, add=False):
    p = skia.Paint(AntiAlias=True, Color=col)
    if blur > 0:
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    if line:
        p.setStyle(skia.Paint.kStroke_Style)
        p.setStrokeWidth(line)
        p.setStrokeJoin(skia.Paint.kRound_Join)
        p.setStrokeCap(skia.Paint.kRound_Cap)
    if shader:
        p.setShader(shader)
    if add:
        p.setBlendMode(skia.BlendMode.kPlus)
    return p


def radial(x, y, r, cols, pos=None):
    return skia.GradientShader.MakeRadial(skia.Point(x, y), r, cols, pos)


def linear(x0, y0, x1, y1, cols, pos=None):
    return skia.GradientShader.MakeLinear([skia.Point(x0, y0), skia.Point(x1, y1)], cols, pos)


@contextlib.contextmanager
def group(c, x=0, y=0, rot=0, s=1.0, a=1.0, sx=1.0):
    """draw everything inside moved, turned, scaled or faded"""
    c.save()
    c.translate(x, y)
    if rot:
        c.rotate(rot)
    c.scale(s * sx, s)
    if a < 0.995:
        c.saveLayerAlpha(None, int(255 * clamp(a)))
    try:
        yield
    finally:
        if a < 0.995:
            c.restore()
        c.restore()


# ---------- shapes, as points
def ell(x, y, rx, ry=None, a0=0.0, a1=TAU):
    """an ellipse, or a part of one (radians, 0 = right, clockwise)"""
    ry = ry or rx
    n = max(14, int((rx + ry) * abs(a1 - a0) / TAU * 0.38))
    a = np.linspace(a0, a1, n, endpoint=a1 - a0 < TAU - 1e-6)
    return np.c_[x + rx * np.cos(a), y + ry * np.sin(a)]


def box(x, y, w, h, r=10):
    r, q = min(r, w / 2, h / 2), []
    for cx, cy, a in ((x + w - r, y + r, -math.pi / 2), (x + w - r, y + h - r, 0), (x + r, y + h - r, math.pi / 2), (x + r, y + r, math.pi)):
        for k in np.linspace(0, math.pi / 2, 4):
            q.append((cx + r * math.cos(a + k), cy + r * math.sin(a + k)))
    return np.array(q)


def curve(pts, close=True, n=9):
    """a soft line through every point"""
    P, o, k = np.array(pts, float), [], np.linspace(0, 1, n, endpoint=False)[:, None]
    m = len(P)
    for i in range(m if close else m - 1):
        if close:
            a, b, c, d = P[(i - 1) % m], P[i], P[(i + 1) % m], P[(i + 2) % m]
        else:
            a, b, c, d = P[max(0, i - 1)], P[i], P[i + 1], P[min(m - 1, i + 2)]
        o.append(0.5 * (2 * b + (c - a) * k + (2 * a - 5 * b + 4 * c - d) * k ** 2 + (-a + 3 * b - 3 * c + d) * k ** 3))
    if not close:
        o.append(P[-1:])
    return np.vstack(o)


def bend(x0, y0, x1, y1, k):
    """an arm or arrow: from one point to another with a belly of k times its length"""
    mx, my, dx, dy = (x0 + x1) / 2, (y0 + y1) / 2, x1 - x0, y1 - y0
    return curve([(x0, y0), (mx - dy * k, my + dx * k), (x1, y1)], False)


def turn(P, deg, cx=0, cy=0):
    a = math.radians(deg)
    return (np.array(P, float) - (cx, cy)) @ np.array([[math.cos(a), math.sin(a)], [-math.sin(a), math.cos(a)]]) + (cx, cy)


def resample(P, step, closed):
    Q = np.vstack([P, P[:1]]) if closed else np.asarray(P, float)
    d = np.hypot(*np.diff(Q, axis=0).T)
    Q, d = Q[np.r_[True, d > 1e-6]], d[d > 1e-6]
    s = np.r_[0, np.cumsum(d)]
    if len(s) < 2:
        return np.asarray(P, float), 1.0
    n = max(6 if closed else 3, int(s[-1] / step))
    u = np.linspace(0, s[-1], n, endpoint=not closed)
    return np.c_[np.interp(u, s, Q[:, 0]), np.interp(u, s, Q[:, 1])], s[-1]


def normals(P, closed):
    d = np.roll(P, -1, 0) - np.roll(P, 1, 0) if closed else np.gradient(P, axis=0)
    n = np.hypot(d[:, 0], d[:, 1]) + 1e-9
    return np.c_[d[:, 1] / n, -d[:, 0] / n]


def tremble(n, length, seed, scale=60.0):
    """smooth noise along a line that meets itself at the ends"""
    r, u, o, m = random.Random(seed), np.arange(n) / n, np.zeros(n), max(1, int(length / scale))
    for k, a in ((m, 0.55), (m * 2 + 1, 0.3), (m * 3 + 2, 0.18)):
        o += a * np.sin(TAU * (k * u + r.random()))
    return o


def boil(seed):
    """the line is redrawn five times a second, from three drawings in turn: alive, but never nervous"""
    return seed * 31 + int(NOW[0] * 5 + seed * 0.37) % 3


def wobble(P, seed, amp, closed=True, step=9.0):
    e = np.asarray(P, float)
    Q, length = resample(e, clamp(np.ptp(e, 0).sum() / 15, 2.6, step), closed)
    n = normals(Q, closed)
    a = tremble(len(Q), length, seed, 70) * amp + tremble(len(Q), length, boil(seed), 90) * amp * 0.38
    return Q + n * a[:, None], n, length


def poly(P, close=True):
    p = skia.Path()
    p.addPoly([skia.Point(float(x), float(y)) for x, y in P], close)
    return p


# ---------- ink
def bare():
    """the colour of a line that lies directly on the background"""
    return CREAM if NIGHTFALL[0] else INK


def ink(c, P, fill=None, w=6.5, seed=1, closed=True, col=INK, amp=2.6, a=1.0, shade=0.10, off=(2.5, 3)):
    """the main stroke: flat colour a little off the line, a soft shadow at the lower right, then an uneven ink line. Returns the path"""
    Q, n, length = wobble(P, seed, amp, closed)
    path = poly(Q)
    if fill is not None and closed:
        c.save()
        c.translate(*off)
        c.drawPath(path, brush(rgb(fill, a)))
        c.restore()
        if shade:
            b = path.getBounds()
            k = clamp(min(b.width(), b.height()) * 0.10, 4, 22)
            s = skia.Path(path)
            s.offset(-k, -k * 1.1)
            s.setFillType(skia.PathFillType.kInverseWinding)
            c.save()
            c.clipPath(path, skia.ClipOp.kIntersect, True)
            c.drawPath(s, brush(rgb((40, 30, 40), shade * a)))
            c.restore()
    if w:
        _stroke(c, Q, n, length, w, seed, closed, col, a)
    return path


def _stroke(c, Q, n, length, w, seed, closed, col, a):
    v = 1 + 0.30 * tremble(len(Q), length, seed + 77, 110) + 0.10 * tremble(len(Q), length, boil(seed + 5), 60)
    h = (w / 2 * v)[:, None]
    if closed:
        p = poly(Q + n * h)
        p.addPath(poly((Q - n * h)[::-1]))
        p.setFillType(skia.PathFillType.kEvenOdd)
        c.drawPath(p, brush(rgb(col, a)))
    else:
        c.drawPath(poly(np.vstack([Q + n * h, (Q - n * h)[::-1]])), brush(rgb(col, a)))
        for i in (0, -1):
            c.drawCircle(float(Q[i][0]), float(Q[i][1]), float(h[i][0]), brush(rgb(col, a)))


def line(c, P, w=6, seed=1, closed=False, col=None, a=1.0, amp=2.0):
    """one stroke of the pen. Without a colour it is dark on paper and cream at night"""
    Q, n, length = wobble(P, seed, amp, closed)
    _stroke(c, Q, n, length, w, seed, closed, bare() if col is None else col, a)


def tube(c, P, w, fill, seed=1, border=6, col=INK):
    """arms, legs, cables: a soft pipe with an outline"""
    Q, n, length = wobble(P, seed, 1.4, False)
    _stroke(c, Q, n, length, w + border * 2, seed, False, col, 1)
    _stroke(c, Q, n, length, w, seed, False, fill, 1)


def scribble(c, x, y, w, seed=1, col=INK, a=0.5, width=5):
    """a line of writing nobody has to read"""
    if w > 6:
        line(c, curve([(x + w * i / 6, y + random.Random(seed * 7 + i).uniform(-2.5, 2.5)) for i in range(7)], False), width, seed, False, col, a)


def drawn(P, k, step=5):
    """the first k (0-1) of a line, so it can be drawn before the viewer's eyes"""
    Q, _ = resample(np.asarray(P, float), step, False)
    return Q[:max(3, int(len(Q) * clamp(k)))]


def glow(c, x, y, r, a=1.0, col=(255, 208, 130)):
    """warm light; on paper it is laid over like colour, at night it adds up"""
    if a > 0.01:
        c.drawCircle(x, y, r, brush(shader=radial(x, y, r, [rgb(col, 0.62 * a), rgb(col, 0.22 * a), rgb(col, 0)], [0, 0.42, 1]), add=NIGHTFALL[0]))


# ---------- paper and night
def _tiles():
    n = 512
    f = np.fft.fftfreq(n)
    r = np.hypot(*np.meshgrid(f, f))
    sp = np.fft.fft2(np.random.default_rng(3).standard_normal((n, n)))
    b = np.real(np.fft.ifft2(sp * np.exp(-(r / 0.22) ** 2))) + 1.5 * np.real(np.fft.ifft2(sp * np.exp(-(r / 0.03) ** 2)))
    b = (b - b.mean()) / b.std()

    def tile(v, col, amp):
        a = np.zeros((n, n, 4), np.uint8)
        a[..., 0], a[..., 1], a[..., 2] = col
        a[..., 3] = np.clip(v * amp, 0, 255)
        return skia.Image.fromarray(a.copy(), colorType=skia.kRGBA_8888_ColorType)
    return tile(np.clip(b, 0, 3), (84, 60, 40), 11), tile(np.clip(-b, 0, 3), (255, 255, 255), 13)


GRAIN = _tiles()


def grain(c, a=1.0):
    for im in GRAIN:
        p = skia.Paint()
        p.setAlphaf(a)
        p.setShader(im.makeShader(skia.TileMode.kRepeat, skia.TileMode.kRepeat, skia.SamplingOptions()))
        c.drawPaint(p)


def background(c, t, night):
    if night:
        c.drawPaint(brush(shader=linear(0, 0, 0, H, [rgb((30, 52, 62)), rgb((22, 40, 50)), rgb((15, 28, 37))], [0, 0.55, 1])))
        c.drawPaint(brush(shader=radial(760, 420, 760, [rgb((66, 98, 104), 0.42), rgb((66, 98, 104), 0)])))
        return
    c.drawColor(rgb(PAPER))
    x = wave(t, 0.03) * 60
    for bx, by, r, col, a in ((820 + x, 360, 620, (243, 206, 164), 0.55), (160 - x, 1500, 640, (190, 205, 190), 0.55),
                              (300, 820 + x, 560, (255, 247, 232), 0.7), (900, 1250, 480, (250, 222, 180), 0.25)):
        c.drawPaint(brush(shader=radial(bx, by, r, [rgb(col, a), rgb(col, 0)])))


def vignette(c, a=0.42):
    c.drawPaint(brush(shader=radial(W / 2, H * 0.44, 1220, [rgb((0, 0, 0), 0), rgb((0, 0, 0), 0), rgb((4, 8, 14), a)], [0, 0.55, 1])))
