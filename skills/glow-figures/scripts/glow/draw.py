"""Painting tools: easing, brushes, the glowing mesh skin, the stage with its light, reflection, bloom and grain.
World coordinates: x = 0 is the middle of the stage, y = 0 is the floor, up is negative."""
import math
import random

import numpy as np
import skia

from .film import H, W

TAU = math.tau
ORANGE, RED, PINK, WARM = (255, 164, 58), (255, 92, 66), (255, 58, 138), (255, 252, 246)
INK = (20, 12, 10)


# ---------- time
def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def lerp(a, b, k):
    return a + (b - a) * k


def smooth(t, a=0.0, d=1.0):
    """0 -> 1 between a and a + d, slow at both ends"""
    k = clamp((t - a) / max(d, 1e-6))
    return k * k * (3 - 2 * k)


def out(t, a=0.0, d=1.0, p=3):
    """0 -> 1, fast start, soft landing"""
    return 1 - (1 - clamp((t - a) / max(d, 1e-6))) ** p


def into(t, a=0.0, d=1.0, p=3):
    """0 -> 1, slow start, fast end"""
    return clamp((t - a) / max(d, 1e-6)) ** p


def spring(t, a=0.0, f=2.6, z=0.42):
    """0 -> 1 with a little overshoot"""
    x = t - a
    if x <= 0:
        return 0.0
    w, q = TAU * f, math.sqrt(1 - z * z)
    return 1 - math.exp(-z * w * x) * (math.cos(w * q * x) + z / q * math.sin(w * q * x))


def bump(t, a, d):
    """0 -> 1 -> 0"""
    k = (t - a) / d
    return math.sin(math.pi * k) if 0 < k < 1 else 0.0


# ---------- brushes
def rgb(c, a=1.0):
    return skia.Color(*(int(clamp(v, 0, 255)) for v in c[:3]), int(255 * clamp(a)))


def white(v=1.0, a=1.0):
    return rgb((255 * v, 252 * v, 246 * v), a)


def brush(color=0xFFFFFFFF, blur=0, line=0, plus=False, shader=None):
    p = skia.Paint(AntiAlias=True, Color=color)
    if blur > 0:
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    if line:
        p.setStyle(skia.Paint.kStroke_Style)
        p.setStrokeWidth(line)
        p.setStrokeJoin(skia.Paint.kRound_Join)
        p.setStrokeCap(skia.Paint.kRound_Cap)
    if plus:
        p.setBlendMode(skia.BlendMode.kPlus)
    if shader:
        p.setShader(shader)
    return p


def linear(x0, y0, x1, y1, colors, at=None):
    return skia.GradientShader.MakeLinear([skia.Point(x0, y0), skia.Point(x1, y1)], colors, at)


def radial(x, y, r, colors, at=None):
    return skia.GradientShader.MakeRadial(skia.Point(x, y), r, colors, at)


def hot(x0, x1, y0=0, y1=0, a=1.0):
    """the one accent of the style: orange to pink"""
    return linear(x0, y0, x1, y1, [rgb(ORANGE, a), rgb(RED, a), rgb(PINK, a)], [0, 0.5, 1])


# ---------- shapes
def rounded(x, y, w, h, r):
    p = skia.Path()
    p.addRRect(skia.RRect.MakeRectXY(skia.Rect.MakeXYWH(x, y, w, h), r, r))
    return p


def oval(x, y, r, ry=None):
    p = skia.Path()
    p.addOval(skia.Rect.MakeLTRB(x - r, y - (ry or r), x + r, y + (ry or r)))
    return p


def poly(*pts, close=True):
    p = skia.Path()
    p.moveTo(*pts[0])
    for q in pts[1:]:
        p.lineTo(*q)
    if close:
        p.close()
    return p


def curve(start, *steps, close=False):
    """curve((x, y), (cx, cy, x, y), (c1x, c1y, c2x, c2y, x, y), (x, y) ...): lines, quads and cubics by length"""
    p = skia.Path()
    p.moveTo(*start)
    for s in steps:
        {2: p.lineTo, 4: p.quadTo, 6: p.cubicTo}[len(s)](*s)
    if close:
        p.close()
    return p


def tube(path, w):
    """a line turned into a thick shape that can be filled"""
    r = skia.Path()
    a = brush(line=w)
    if hasattr(skia, "FillPathWithPaint"):
        r = skia.FillPathWithPaint(path, a)
    else:
        a.getFillPath(path, r)
    return skia.Simplify(r) or r


def union(*paths):
    b = paths[0]
    for p in paths[1:]:
        b = skia.Op(b, p, skia.PathOp.kUnion_PathOp) or b
    return b


def _mesh(n=6):
    a = np.zeros((n * 4, n * 4, 4), np.uint8)
    y, x = np.mgrid[0:n * 4, 0:n * 4] / 4.0
    d = np.minimum(np.minimum(x % n, n - x % n), np.minimum(y % n, n - y % n))
    a[..., 3] = (np.clip(1.25 - d, 0, 1) * 255).astype(np.uint8)
    im = skia.Image.fromarray(a, colorType=skia.kRGBA_8888_ColorType)
    s = skia.Surface.MakeRasterN32Premul(n * 8, n * 8)
    c = s.getCanvas()
    c.clear(0)
    for i in range(8):
        for j in range(8):
            c.drawImageRect(im, skia.Rect.MakeXYWH(i * n, j * n, n, n), skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear))
    return s.makeImageSnapshot()


MESH = _mesh()


def skin(c, path, lum, anchor=(0, 0), mesh=0.5, rim=22, tint=WARM, cut=True):
    """the material of everything: soft grey body, fine mesh, light that gathers at the edge. lum 0 dark .. 1 glowing white.
    anchor: screen point the mesh is pinned to, so it travels with the object"""
    b, light = path.getBounds(), clamp(lum, 0, 1.3)
    tone = lambda v: rgb(tuple(k * v for k in tint))
    if cut:                                                      # a dark seam, so overlapping parts stay readable
        c.drawPath(path, brush(rgb((0, 0, 0), 0.55), blur=11))
    c.drawPath(path, brush(shader=linear(0, b.top(), 0, b.bottom(), [tone(0.13 + 0.83 * light), tone(0.09 + 0.60 * light)])))
    c.save()
    c.clipPath(path, skia.ClipOp.kIntersect, True)
    c.save()
    c.setMatrix(skia.Matrix())
    p = brush(rgb((0, 0, 0), mesh))
    p.setShader(MESH.makeShader(skia.TileMode.kRepeat, skia.TileMode.kRepeat, skia.SamplingOptions(), skia.Matrix.Translate(round(anchor[0]), round(anchor[1]))))
    c.drawPaint(p)
    c.restore()
    c.drawPath(path, brush(rgb(tint, 0.20 + 0.75 * light), blur=rim * 0.42, line=rim))
    c.restore()
    c.drawPath(path, brush(rgb(tint, 0.22 + 0.7 * light), line=2.2))


def halo(c, path, lum, tint=WARM):
    """light the object throws around itself"""
    k = clamp(lum, 0, 1.4)
    c.drawPath(path, brush(rgb(tint, 0.20 * k * k), blur=62))
    c.drawPath(path, brush(rgb(tint, 0.50 * k ** 1.5), blur=17))


def here(c):
    """screen position of the canvas origin: the usual anchor for skin()"""
    q = c.getTotalMatrix().mapXY(0, 0)
    return q.x(), q.y()


class group:
    """with group(c, x, y, rot, scale): draw around (0, 0)"""

    def __init__(self, c, x=0, y=0, rot=0, scale=1, alpha=1):
        self.c = c
        c.save()
        c.translate(x, y)
        c.rotate(rot)
        c.scale(*(scale if isinstance(scale, tuple) else (scale, scale)))
        self.layer = alpha < 0.995
        if self.layer:
            c.saveLayer(None, skia.Paint(Alphaf=clamp(alpha)))

    def __enter__(self):
        return self.c

    def __exit__(self, *_):
        if self.layer:
            self.c.restore()
        self.c.restore()


# ---------- light
def beam(c, x, y, angle, length=1300, spread=15, a=1.0, t=0.0):
    """a cone of light with dust in it, in the canvas' coordinates"""
    if a <= 0.003:
        return
    k = math.tan(math.radians(spread))
    cone = lambda m: poly((0, -14 * m), (length, -length * k * m), (length * 1.04, 0), (length, length * k * m), (0, 14 * m))
    tones = lambda q: [rgb((255, 240, 214), q), rgb((255, 226, 188), q * 0.45), rgb((255, 205, 160), 0)]
    with group(c, x, y, angle):
        c.drawPath(cone(1.12), brush(shader=radial(0, 0, length, tones(0.30 * a), [0, 0.55, 1]), blur=26, plus=True))
        c.drawPath(cone(0.74), brush(shader=radial(0, 0, length, tones(0.34 * a), [0, 0.6, 1]), blur=15, plus=True))
        r = random.Random(5)
        for i in range(34):
            q = (r.random() + t * 0.012 * r.uniform(0.4, 1.6)) % 1
            d = q * length * 0.95
            w = (r.uniform(-1, 1) + 0.12 * math.sin(t * r.uniform(0.4, 1.3) + i)) * d * k * 0.85
            z = r.uniform(1.2, 4.2)
            c.drawCircle(d, w, z, brush(rgb((255, 238, 214), a * r.uniform(0.15, 0.7) * (1 - q) ** 0.6), blur=z * 0.35, plus=True))


def _cone():
    y, x = np.mgrid[0:H // 4, 0:W // 4].astype(np.float32) * 4
    dy = y + 260
    v = np.exp(-((x - W / 2) / (130 + dy * 0.20)) ** 2 * 1.5) * np.exp(-dy / 900) * 92
    v *= np.clip((H - 20 - y) / 700, 0, 1) * np.clip((W / 2 - abs(x - W / 2)) / 260, 0, 1)      # fades out before the picture ends
    a = np.zeros((H // 4, W // 4, 4), np.uint8)
    a[..., :3] = 255
    a[..., 3] = np.clip(v, 0, 255)
    return skia.Image.fromarray(a.copy(), colorType=skia.kRGBA_8888_ColorType)


class Cam:
    """x: world x in the middle of the picture, floor: screen height of the floor, zoom"""

    def __init__(self, x=0.0, floor=1500.0, zoom=1.0):
        self.x, self.floor, self.zoom = x, floor, zoom

    def matrix(self):
        m = skia.Matrix()
        m.setTranslate(W / 2 - self.x * self.zoom, self.floor)
        m.preScale(self.zoom, self.zoom)
        return m

    def screen(self, x, y):
        return W / 2 + (x - self.x) * self.zoom, self.floor + y * self.zoom


class Stage:
    """one picture: background light -> actors on their own layer -> reflection in the floor -> bloom -> grain"""

    def __init__(self):
        big = lambda: skia.Surface.MakeRasterN32Premul(W, H)
        self.page, self.layer, self.small = big(), big(), skia.Surface.MakeRasterN32Premul(W // 4, H // 4)
        self.cone = _cone()
        r = np.random.default_rng(3)
        self.grain = [np.clip(r.normal(0, 1, (H + 64, W + 64)) + r.normal(0, 0.9, ((H + 64) // 2, (W + 64) // 2)).repeat(2, 0).repeat(2, 1), -4, 4).astype(np.float32)
                      for _ in range(5)]
        y, x = np.mgrid[0:H, 0:W].astype(np.float32)
        fall = 1 - 0.42 * np.clip((x / W - 0.5) ** 2 * 2.2 + (y / H - 0.52) ** 2 * 1.5, 0, 1)
        fall[::6, :] *= 0.945
        fall[:, ::6] *= 0.96
        self.fall = fall[..., None]

    def begin(self, t, cam, spot=540.0, light=1.0, alarm=0.0, alarm_x=540.0, floor=1.0):
        """spot: screen x of the ceiling light; alarm: dark red glow behind everything. Returns the canvas for the actors"""
        c = self.page.getCanvas()
        c.resetMatrix()
        c.clear(0xFF050505)
        self.cam, self.floor, self.pools = cam, floor, []
        c.drawImageRect(self.cone, skia.Rect.MakeXYWH(spot - W / 2, -60, W, H), skia.SamplingOptions(skia.FilterMode.kLinear), brush(white(1, light)))
        if alarm > 0:
            c.drawRect(skia.Rect.MakeWH(W, H), brush(shader=radial(alarm_x, min(cam.floor, 1500) - 330, 1050, [
                rgb((150, 48, 24), 0.62 * alarm), rgb((96, 28, 16), 0.34 * alarm), rgb((30, 8, 6), 0)], [0, 0.45, 1]), plus=True))
        r = random.Random(11)
        for i in range(30):                                      # dust, slower the further away it is
            near, big = r.uniform(0.3, 1.3), i % 9 == 0
            x = (r.random() * W + t * r.uniform(-9, 9) - cam.x * cam.zoom * 0.12 * near) % (W + 80) - 40
            y = (r.random() * H - t * r.uniform(2, 13)) % H
            z = r.uniform(1, 4.5) * near * (2.4 if big else 1)
            c.drawCircle(x, y, z, brush(white(1, r.uniform(0.05, 0.22) * (0.35 + 0.65 * light) * (0.45 if big else 1)), blur=z * (0.8 if big else 0.4)))
        a = self.layer.getCanvas()
        a.resetMatrix()
        a.clear(0)
        a.setMatrix(cam.matrix())
        return a

    def pool(self, x, lum, w=230):
        """light a figure leaves on the floor under it"""
        self.pools.append((x, lum, w))

    def flatten(self):
        """put the actors and their reflection on the page; returns the page canvas (screen coordinates) for words"""
        c, im, fy, z = self.page.getCanvas(), self.layer.makeImageSnapshot(), self.cam.floor, self.cam.zoom
        if fy < H - 20 and self.floor > 0:
            c.drawPath(oval(W / 2, fy + 6, W * 0.62, 10), brush(white(1, 0.10 * self.floor), blur=14))
            for x, lum, w in self.pools:
                c.drawPath(oval(self.cam.screen(x, 0)[0], fy + 8, w * z, 17 * z), brush(white(1, 0.34 * lum * self.floor), blur=18 * z))
            c.save()
            c.clipRect(skia.Rect.MakeXYWH(0, fy, W, H - fy))
            c.saveLayer(None, skia.Paint())
            m = skia.Matrix()
            m.setScale(1, -0.92, 0, fy + 2)
            c.concat(m)
            p = brush(white(1, 0.34 * self.floor))
            p.setImageFilter(skia.ImageFilters.Blur(5, 9))
            c.drawImage(im, 0, 0, skia.SamplingOptions(), p)
            c.resetMatrix()
            q = brush(shader=linear(0, fy, 0, fy + min(H - fy, 420 * z), [white(1, 1), white(1, 0.25), white(1, 0)], [0, 0.45, 1]))
            q.setBlendMode(skia.BlendMode.kDstIn)
            c.drawPaint(q)
            c.restore()
            c.restore()
        c.drawImage(im, 0, 0)
        return c

    def iris(self, x, y, r):
        """everything outside the circle goes black"""
        c = self.page.getCanvas()
        p = skia.Path()
        p.setFillType(skia.PathFillType.kEvenOdd)
        p.addRect(skia.Rect.MakeWH(W, H))
        if r > 1:
            p.addCircle(x, y, r)
        c.drawPath(p, brush(0xFF000000))

    def bloom(self, k=0.30):
        c, im, b = self.page.getCanvas(), self.page.makeImageSnapshot(), self.small.getCanvas()
        c.resetMatrix()
        p = skia.Paint()
        p.setImageFilter(skia.ImageFilters.Blur(7, 7, skia.TileMode.kClamp))
        p.setColorFilter(skia.ColorFilters.Matrix([1.25, 0, 0, 0, -.22, 0, 1.25, 0, 0, -.22, 0, 0, 1.25, 0, -.22, 0, 0, 0, 1, 0]))
        b.clear(0xFF000000)
        b.drawImageRect(im, skia.Rect.MakeWH(W / 4, H / 4), skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kNearest), p)
        c.drawImageRect(self.small.makeImageSnapshot(), skia.Rect.MakeWH(W, H), skia.SamplingOptions(skia.FilterMode.kLinear), brush(white(1, k), plus=True))
        return self.page.toarray(colorType=skia.kRGBA_8888_ColorType)[..., :3]

    def develop(self, a, n):
        """vignette, screen lines and film grain on the averaged float picture; n: frame number"""
        r = random.Random(n * 7919)
        g, i, j = self.grain[r.randrange(5)], r.randrange(64), r.randrange(64)
        a = a * self.fall
        k = np.clip(a.mean(-1, keepdims=True) / 255, 0, 1)
        return np.clip(a + g[i:i + H, j:j + W][..., None] * (3.1 + 5.5 * np.sqrt(k) * (1 - 0.55 * k)) + 2.2, 0, 255).astype(np.uint8)
