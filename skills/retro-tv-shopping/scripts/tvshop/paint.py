"""Draw one frame with Skia. A shot is a background plus a list of layers; each layer type is one function here."""
import json
import math
import os
import random

import numpy as np
import skia

from .film import TICKER_Y, H, W
from .fonts import FONTS

INK, SUN, RED, GREEN, PAPER = "#10201a", "#ffd23a", "#e8302a", "#12a56c", "#fffdf2"
CONFETTI = ["#ffd23a", "#12a56c", "#ffffff", "#ff5a3c", "#c9ffe6", "#e8302a", "#ff9420"]
NAMED = {
    "white": "#ffffff", "black": "#000000", "ink": INK, "yellow": SUN, "red": RED, "green": GREEN, "paper": PAPER,
    "blue": "#26407a", "gray": "#dfe9e4", "pink": "#ff7cc0", "orange": "#ff9420", "mint": "#7dffb8",
}
GOLD = [("#fffbd0", 0.08), ("#ffe24a", 0.38), ("#f5b400", 0.56), ("#ffd23a", 0.78), ("#fff3a0", 1)]

# a, b: the two ray colours. core: light in the middle. edge: vignette. floor: top and bottom colour, line: its edge
LOOKS = {
    "green": dict(a="#17b87a", b="#0c8a5a", core="#fffbe0", edge="#0028198c", floor=("#0f7f54", "#073b28"), speed=0.9),
    "red": dict(a="#e8412a", b="#c9261c", core="#ffe9b0", edge="#3c000099", floor=("#8a1a14", "#4a0a08"), speed=0.8),
    "gold": dict(a="#ffd23a", b="#ffb81e", core="#fffbe0", edge="#6e32006b", floor=("#e88a1a", "#8a4208"), line="#ffffff", speed=1),
    "orange": dict(a="#ffb02e", b="#ff8a1e", core="#fffbe0", edge="#50140080", floor=("#c85a14", "#6a2406"), line="#ffffff", speed=1.2),
    "blue": dict(a="#2c4796", b="#20367a", core="#cfe4ff", edge="#00062899", floor=("#22305e", "#0c1430"), speed=0.6),
    "sky": dict(a="#5fc6ea", b="#46aede", core="#f4fdff", edge="#00285080", floor=("#3aa060", "#14502c"), line="#d8f5c0", speed=0.3),
    "purple": dict(a="#7a5af5", b="#5a3bd8", core="#fffbe0", edge="#0a0a328c", floor=("#5a3fb8", "#2a1a66"), speed=0.7),
    "pink": dict(a="#ffa8d2", b="#ff86bd", core="#ffffff", edge="#50003c66", floor=("#d84a90", "#7a1c4c"), line="#ffffff", speed=0.7),
    "teal": dict(a="#46b8b0", b="#339c96", core="#f0fffb", edge="#00282e8c", floor=("#1f7a76", "#0a3a3a"), speed=0.4),
    "cream": dict(a="#d8c49a", b="#cbb485", core="#fff8e4", edge="#3c240a8c", floor=("#a87a3e", "#523410"), speed=0.15, dots=False),
    "gray": dict(a="#7f9a94", b="#6b857f", core="#dfe9e4", edge="#001410a6", floor=("#5a726c", "#24332f"), line="#8aa39d", speed=0.15, dots=False),
    "night": dict(a="#2a3f86", b="#203270", core="#ffe9b0", edge="#00042899", floor=("#1c2a5c", "#0a1230"), speed=0.25, dots=False),
    "mono": dict(kind="mono"), "curtain": dict(kind="curtain"), "title": dict(kind="title", floor=("#0a5c3e", "#03241a")),
}


# ---------- small maths ----------
def clamp(x, a=0.0, b=1.0):
    return a if x < a else b if x > b else x


def ramp(f, a, b, x, y, ease=lambda u: u):
    return x + (y - x) * ease(clamp((f - a) / max(1e-6, b - a)))


def out3(u):
    return 1 - (1 - u) ** 3


def inout(u):
    return 4 * u ** 3 if u < 0.5 else 1 - (2 - 2 * u) ** 3 / 2


def back(u, s=1.8):
    u -= 1
    return 1 + (s + 1) * u ** 3 + s * u * u


def tri(x):
    p = x % 2
    return p if p < 1 else 2 - p


def rnd(*key):
    return random.Random("|".join(map(str, key))).random()


# ---------- colour and paint ----------
def col(c, alpha=1.0):
    c = NAMED.get(c, c).lstrip("#")
    if len(c) == 3:
        c = "".join(x * 2 for x in c)
    a = int(c[6:8], 16) if len(c) == 8 else 255
    return skia.Color(int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16), round(a * clamp(alpha)))


def fill(c, alpha=1.0, **k):
    return skia.Paint(AntiAlias=True, Color=col(c, alpha), **k)


def pen(c, w, alpha=1.0, **k):
    return skia.Paint(AntiAlias=True, Color=col(c, alpha), Style=skia.Paint.kStroke_Style, StrokeWidth=w,
                      StrokeCap=k.pop("cap", skia.Paint.kRound_Cap), StrokeJoin=skia.Paint.kRound_Join, **k)


def linear(y0, y1, stops, x0=0, x1=0):
    return skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeLinear(
        [skia.Point(x0, y0), skia.Point(x1, y1)], [col(c) for c, _ in stops], [p for _, p in stops]))


def radial(x, y, r, stops, squash=1.0, **k):
    m = skia.Matrix()
    m.setTranslate(-x, -y)
    m.postScale(1, squash)
    m.postTranslate(x, y)
    return skia.Paint(AntiAlias=True, Shader=skia.GradientShader.MakeRadial(
        skia.Point(x, y), r, [col(*c) if isinstance(c, tuple) else col(c) for c, _ in stops], [p for _, p in stops],
        localMatrix=m), **k)


class group:
    """with group(canvas, x, y, rot=.., scale=..): draw around 0,0. Opacity and filters make it an off-screen layer;
    `box` (left, top, right, bottom of what is drawn) keeps that layer small, which makes it several times faster."""

    def __init__(self, c, x=0, y=0, rot=0, scale=1, alpha=1, filt=None, blend=None, sy=None, box=None):
        self.c, self.t, self.box = c, (x, y, rot, scale, scale if sy is None else sy), box
        self.paint = None
        if alpha < 0.999 or filt or blend:
            self.paint = skia.Paint(Alphaf=clamp(alpha))
            if filt:
                self.paint.setImageFilter(filt)
            if blend:
                self.paint.setBlendMode(blend)

    def __enter__(self):
        self.n = self.c.save()
        x, y, r, sx, sy = self.t
        self.c.translate(x, y)
        if r:
            self.c.rotate(r)
        if sx != 1 or sy != 1:
            self.c.scale(sx or 1e-5, sy or 1e-5)
        if self.paint:
            self.c.saveLayer(skia.Rect.MakeLTRB(*self.box) if self.box else None, self.paint)
        return self.c

    def __exit__(self, *a):
        self.c.restoreToCount(self.n)


def shadow(dy, blur, c="#000000", alpha=0.42):
    return skia.ImageFilters.DropShadow(0, dy, blur / 2, blur / 2, col(c, alpha))


# ---------- type ----------
class Type:
    def __init__(self, folder):
        self.face = {k: skia.Typeface.MakeFromFile(os.path.join(folder, f)) for k, (_, f) in FONTS.items()}
        self.has, self.w = {}, {}

    def pick(self, ch, role):
        """Latin comes from the round font, Han from the heavy one, whatever is missing from a font that has it"""
        order = [role] if role != "sans" else (["round", "han"] if ord(ch) < 0x250 else ["han"])
        for r in order + ["han", "round", "serif", "digital"]:
            if (r, ch) not in self.has:
                self.has[r, ch] = self.face[r].unicharToGlyph(ord(ch)) != 0
            if self.has[r, ch]:
                return r
        return "han"

    def runs(self, s, role):
        o = []
        for ch in s:
            r = self.pick(ch, role)
            if o and o[-1][1] == r:
                o[-1][0] += ch
            else:
                o.append([ch, r])
        return o

    def font(self, r, size):
        f = skia.Font(self.face[r], size)
        f.setSubpixel(True)
        f.setEdging(skia.Font.Edging.kAntiAlias)
        return f

    def width(self, s, size, role="sans"):
        k = (s, role)
        if k not in self.w:
            self.w[k] = sum(self.font(r, 100).measureText(t) for t, r in self.runs(s, role)) / 100
        return self.w[k] * size

    def draw(self, c, s, x, y, size, paint, role="sans", align=0.5):
        """y is the middle of the letters, align 0 left, .5 centre, 1 right"""
        x -= self.width(s, size, role) * align
        for t, r in self.runs(s, role):
            f = self.font(r, size)
            c.drawString(t, x, y + size * 0.345, f, paint)
            x += f.measureText(t)


def outlined(t, c, s, x, y, size, color="white", stroke="#141310", sw=0.18, role="sans", align=0.5):
    """flat TV caption: thick dark outline with a small drop, then the face"""
    t.draw(c, s, x, y + size * 0.035, size, pen(stroke, size * sw), role, align)
    face = linear(y - size * 0.5, y + size * 0.5, GOLD) if color == "gold" else fill(color)
    t.draw(c, s, x, y, size, face, role, align)


# ---------- the painter ----------
class Painter:
    def __init__(self, film, scale=1.0):
        """scale < 1 paints a small picture, for checks that only need positions"""
        self.scale = scale
        self.film, self.type = film, Type(os.path.join(film.build, "fonts"))
        self.images, self.meta = {}, {}
        root = os.path.join(film.build, "sprites")
        for sid in os.listdir(root) if os.path.isdir(root) else []:
            p = os.path.join(root, sid, "meta.json")
            if os.path.exists(p):
                self.meta[sid] = json.load(open(p))
        self.custom = film_module(film.dir, "shots.py")
        self.surface = skia.Surface(round(W * scale), round(H * scale))
        self.boxes = None                                    # the layout check fills this with (layer, rect)
        self.flare_img, self.bokeh_img = make_flare(), make_bokeh()

    # ----- sprites
    def sprite(self, sid, i):
        k = (sid, i)
        im = self.images.pop(k, None)
        if im is None:
            im = skia.Image.open(os.path.join(self.film.build, "sprites", sid, f"{i:02d}.webp"))
            if len(self.images) > 220:
                self.images.pop(next(iter(self.images)))
        self.images[k] = im
        return im

    def put(self, c, sid, i, w, paint=None):
        """sprite centred on 0,0 and w wide; returns the frame's meta and its scale"""
        m = self.meta[sid]
        i = int(clamp(round(i), 0, len(m) - 1))
        sw, sh = m[i]["size"]
        k = w / sw
        c.drawImageRect(self.sprite(sid, i), skia.Rect.MakeXYWH(-w / 2, -sh * k / 2, w, sh * k),
                        skia.SamplingOptions(skia.FilterMode.kLinear, skia.MipmapMode.kLinear), paint)
        return m[i], k

    def flare(self, c, x, y, s, r=0, alpha=1.0):
        if s < 2:
            return
        with group(c, x, y, r):
            c.drawImageRect(self.flare_img, skia.Rect.MakeXYWH(-s / 2, -s / 2, s, s), skia.SamplingOptions(skia.FilterMode.kLinear),
                            skia.Paint(BlendMode=skia.BlendMode.kScreen, Alphaf=clamp(alpha)))

    def mark(self, y, x0, y0, x1, y1):
        if self.boxes is not None:
            self.boxes.append((y, (x0, y0, x1, y1)))

    # ----- one frame
    def frame(self, f):
        film, c = self.film, self.surface.getCanvas()
        c.resetMatrix()
        c.clear(skia.ColorBLACK)
        c.scale(self.scale, self.scale)
        s = next(s for s in film.shots if s["_from"] <= f < s["_from"] + s["_dur"])
        t = f - s["_from"]
        if self.boxes is not None:
            self.boxes.clear()
        off = t - s["_off"] if "_off" in s else -1
        if off >= 16:
            return self.surface
        if off >= 0:                                         # the television is switched off
            c.save()
            c.translate(W / 2, H / 2)
            c.scale(ramp(off, 2, 6, 1, 0.02), ramp(off, 0, 3, 1, 0.006))
            c.translate(-W / 2, -H / 2)
            c.clipRect(skia.Rect.MakeWH(W, H))
        self.shot(c, s, t, f)
        if self.ticker_on(s):
            self.ticker(c, f)
        if off >= 0:
            c.drawRect(skia.Rect.MakeWH(W, H), fill("white", off * 0.14, BlendMode=skia.BlendMode.kPlus))
            c.restore()
        return self.surface

    def array(self, f):
        return np.asarray(self.frame(f).makeImageSnapshot().toarray(colorType=skia.kRGBA_8888_ColorType))

    def impacts(self, s):
        """frames on which something heavy lands: the camera shakes and the screen flashes a little"""
        o = []
        for y in s["layers"]:
            if y.get("hit", y["t"] in ("headline", "seal", "cross") or (y["t"] == "prop" and y.get("enter") == "drop")):
                o.append(y["_at"] + (0 if y["t"] == "headline" else 5 if y["t"] == "seal" else 2))
        return o

    def shot(self, c, s, t, f):
        mono = s["look"] == "mono"
        sx = sy = 0
        glow = 0 if s.get("cut") == "none" else (0.32 if t == 0 else ramp(t, 0, 6, 0.30, 0))
        for h in self.impacts(s):
            u = t - h
            if 0 <= u < 12 and not mono:
                a = 24 * math.exp(-u / 3)
                sx += math.sin(u * 2.6) * a * 0.7
                sy += math.cos(u * 2.9) * a
                glow = max(glow, 0.22 * math.exp(-u / 1.6))
        z = 1.02 + 0.02 * t / s["_dur"] if mono else 1.03 + s.get("zoom", 0.03) * t / s["_dur"] + 0.22 * math.exp(-t / 2)
        filt = None
        if mono:
            filt = skia.ColorFilters.Matrix([0.25, 0.84, 0.085, 0, -0.09] * 3 + [0, 0, 0, 1, 0])
            c.saveLayer(None, skia.Paint(ColorFilter=filt))
        with group(c, W / 2 + sx, H / 2 + sy, scale=z):
            c.translate(-W / 2, -H / 2)
            look = s["look"]
            for ch in s.get("then", []):
                if t >= ch["_at"]:
                    look = ch["look"]
            self.background(c, look, t, f, s)
            for y in s["layers"]:
                self.layer(c, y, s, t, f)
        if mono:
            c.drawPaint(radial(540, 960, 1300, [("#00000000", 0.42), ("#000000d0", 1)]))
            c.restore()
        if glow > 0.01:
            c.drawColor(col("#fffdf0", glow))
        if s.get("cut_out") == "static" and t >= s["_dur"] - 11:
            self.static(c, t - s["_dur"] + 11)

    def static(self, c, u):
        """somebody changes the channel"""
        c.clear(col("#0a0a0a"))
        for i in range(96):
            x = -random.Random(f"{i}{u}").random() * 40
            r = random.Random(f"s{i}{u}")
            while x < W:
                a, b = 3 + r.random() * 14, 6 + r.random() * 20
                c.drawRect(skia.Rect.MakeXYWH(x, i * 20, a, 20), fill("white", r.random() * 0.8))
                x += a + b
        for i, k in enumerate((SUN, GREEN, "#c9ffe6")):
            c.drawRect(skia.Rect.MakeXYWH(0, (u * 260 + i * 640) % 2200 - 150, W, 120), fill(k, 0.75, BlendMode=skia.BlendMode.kScreen))

    # ----- backgrounds
    def background(self, c, look, t, f, s):
        k = {**LOOKS["green"], **(LOOKS[look] if isinstance(look, str) else look)}
        kind, fy = k.get("kind", "rays"), s.get("floor", 1330)
        if kind == "mono":
            c.drawPaint(linear(0, H, [("#26262a", 0), ("#5c5c62", 0.7), ("#1b1b1d", 0.702), ("#3a3a3d", 1)]))
            c.drawPaint(radial(620, 900, 640, [("#ffffff9e", 0), ("#ffffff00", 1)], 1.25))
            return
        if kind == "curtain":
            c.drawPaint(linear(0, 0, [("#5a060c", 0), ("#a8121c", 0.22), ("#c81a24", 0.5), ("#a8121c", 0.78), ("#5a060c", 1)], 0, W))
            c.drawPaint(linear(0, H, [("#ffdc7847", 0), ("#ffdc7800", 0.4), ("#140000c8", 0.78), ("#140000c8", 1)]))
            for i in range(9):
                x = 60 + i * 120
                c.drawRect(skia.Rect.MakeXYWH(x, 0, 16, H), fill("#3c0004", 0.28))
            return
        if kind == "title":
            c.drawPaint(radial(540, 800, 1300, [("#0f6b4a", 0), ("#04241a", 1)]))
            streaks(c, t, 540, 780, "#ffe88a", 0.8)
            self.floor(c, 1330, k["floor"], SUN)
            grid(c, 1342, t)
            return
        x, y, n = 540, k.get("y", 980), 14
        c.drawColor(col(k["a"]))
        paint, step = fill(k["b"]), 2 * math.pi / n
        turn = math.radians(t * k["speed"])
        for i in range(n):
            a, b = turn + i * step, turn + (i + 0.5) * step
            p = skia.Path()
            p.moveTo(x, y)
            p.lineTo(x + 2300 * math.cos(a), y + 2300 * math.sin(a))
            p.lineTo(x + 2300 * math.cos(b), y + 2300 * math.sin(b))
            p.close()
            c.drawPath(p, paint)
        beat = math.exp(-(t % self.film.beat) / 5)
        c.drawPaint(radial(x, y, 620 + 90 * beat, [((k["core"], 1), 0), ((k["core"], 0.8), 0.14), ((k["core"], 0), 1)]))
        if k.get("dots", True):
            halftone(c)
        if s.get("bokeh"):
            for i in range(14):
                size = 40 + rnd("s", i) * 130
                bx, by = rnd("x", i) * W, (rnd("y", i) * H - t * (1 + rnd("v", i) * 2.5)) % H
                c.drawImageRect(self.bokeh_img, skia.Rect.MakeXYWH(bx - size / 2, by - size / 2, size, size), skia.SamplingOptions(),
                                skia.Paint(BlendMode=skia.BlendMode.kScreen, Alphaf=0.25 + 0.3 * rnd("o", i)))
        c.drawPaint(radial(540, 960, 1190, [((k["edge"][:7], 0), 0.45), (k["edge"], 1)], 1.35))
        if fy:
            self.floor(c, fy, k["floor"], k.get("line", SUN))

    def floor(self, c, y, colors, line):
        c.drawRect(skia.Rect.MakeLTRB(-60, y, W + 60, H + 60), linear(y, H, [(colors[0], 0), (colors[1], 0.6), (colors[1], 1)]))
        c.drawRect(skia.Rect.MakeXYWH(-60, y, W + 120, 12), fill(line))

    # ----- ticker
    def ticker_on(self, s):
        k = self.film.ticker
        if not k:
            return False
        ids = [x["id"] for x in self.film.shots]
        i = ids.index(s["id"])
        a = ids.index(k["from"]) if k.get("from") in ids else 1 if self.film.shots[0]["look"] == "mono" else 0
        b = ids.index(k["to"]) if k.get("to") in ids else len(ids) - 1
        return a <= i <= b

    def ticker(self, c, f):
        k, y = self.film.ticker, TICKER_Y
        c.drawRect(skia.Rect.MakeXYWH(0, y, W, 104), skia.Paint(Color=col("#000000", 0.35), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 14)))
        c.drawRect(skia.Rect.MakeXYWH(0, y, W, 104), linear(y, y + 104, [("#ffe88a", 0), (SUN, 1)]))
        for yy in (y, y + 95):
            c.drawRect(skia.Rect.MakeXYWH(0, yy, W, 9), fill(INK))
        items = k["items"]
        span = sum(self.type.width(i, 58) + 120 for i in items)
        x = 320 - (f * 5.6) % span
        while x < W:
            for i in items:
                w = self.type.width(i, 58)
                if x + w > 250 and x < W:
                    self.type.draw(c, i, x, y + 52, 58, fill("#141310"), align=0)
                c.drawPath(star(x + w + 60, y + 52, 25, 10), fill(RED))
                x += w + 120
        tag = k.get("tag", "本台提醒")
        w = max(230, self.type.width(tag, 58) + 80)
        p = skia.Path()
        p.addPoly([skia.Point(0, y), skia.Point(w, y), skia.Point(w - 38, y + 104), skia.Point(0, y + 104)], True)
        c.drawPath(p, fill("#0b6b48"))
        self.type.draw(c, tag, 20, y + 52, 58, fill("white" if f % 24 < 13 else "#ffe24a"), align=0)

    # ----- layers
    def layer(self, c, y, s, t, f):
        u = t - y["_at"]                                     # frames since this layer appeared
        gone = None if y["_out"] is None else t - y["_out"]
        if gone is not None and gone > 6:
            return
        getattr(self, "draw_" + y["t"])(c, y, s, t, f, u, gone)

    def pop(self, c, y, u, gone, start=0.0, x=540, top=960):
        """grow in with a little overshoot, shrink away at `out`; `drift` keeps it moving slightly"""
        k = ramp(u, 0, 7, start, 1, back) * (1 if gone is None else ramp(gone, 0, 5, 1, 0))
        return group(c, y.get("x", x), y.get("y", top), y.get("rot", 0), k)

    def draw_headline(self, c, y, s, t, f, u, gone):
        """bevelled metal words that crash into the screen"""
        x, top, w, sid = y.get("x", 540), y.get("y", 420), y.get("w", 980), y["_sprite"]
        K = 9 if y.get("spin") else 7                         # frames of flight before it lands on the cue
        if u < -K:
            return
        far = y.get("from", 4.2)
        size = lambda v: far + (1 - far) * clamp((v + K) / K) ** 2 if v < 0 else None
        fade = 1 if gone is None else ramp(gone, 0, 4, 1, 0)
        grow = 1 if gone is None else ramp(gone, 0, 5, 1, 1.5)
        beat = 0.02 * math.exp(-((t + 1) % self.film.beat) / 4)
        settle = 1 + 0.13 * math.exp(-max(0, u) / 2.2) * math.cos(max(0, u) * 0.9) + beat
        if sid in self.meta:
            m = self.meta[sid]
            n, h = len(m), w * m[0]["size"][1] / m[0]["size"][0]
            i = u + K if u <= 0 else K + 1 + tri(u / 30) * (n - K - 2)
            body = lambda: self.put(c, sid, i, w)
        else:                                                # draft: a flat stand-in until the 3D type is rendered
            n = len(y["text"])
            px = min(w / max(1.2, self.type.width(y["text"], 1)), 300)
            h = px * 1.4
            body = lambda: outlined(self.type, c, y["text"], 0, 0, px, {"gold": "gold", "blue": "#59b4ff", "green": "#5cf07c"}.get(y["style"], NAMED.get(y["style"], "white")), sw=0.2)
        ring, box = y.get("ring", True), (-w * 0.56, -h * 0.6, w * 0.56, h * 0.6)
        if u < 5:
            for g in (3, 2, 1):
                v = u - g * 1.2
                if v >= -K:
                    with group(c, x, top, y.get("rot", 0), size(v) or 1 + 0.05 * g, 0.26 - g * 0.05, box=box):
                        body()
        light = 1.1 * math.exp(-max(0, u) / 2.4)
        filt = shadow(16, 28)
        if light > 0.03:
            k = 1 + light
            filt = skia.ImageFilters.ColorFilter(skia.ColorFilters.Matrix([k, 0, 0, 0, 0, 0, k, 0, 0, 0, 0, 0, k, 0, 0, 0, 0, 0, 1, 0]), filt)
        with group(c, x, top, y.get("rot", 0), (size(u) or settle) * grow, ramp(u, -K, -K + 3, 0, 1) * fade, filt, box=box):
            body()
        if u >= 0 and gone is None:
            if ring:
                draw_ring(c, u, x, top, SUN if y["style"] != "gold" else "white", y.get("ring_size", 1900))
            self.flare(c, ramp(u, 0, 16, x - w * 0.36, x + w * 0.34), top - h * 0.18,
                       w * 0.55 * float(np.interp(u, [0, 3, 16, 20], [0.4, 1, 0.75, 0])), u * 5)
            if u > 26:
                a, b = divmod(u - 26, 22)
                self.flare(c, x + (rnd(sid, a) - 0.5) * w * 0.72, top + (rnd(sid, "y", a) - 0.5) * h * 0.4,
                           w * 0.3 * math.sin(math.pi * min(b, 14) / 14), b * 6)
        if u >= 0:
            if sid in self.meta:
                b, k = m[n - 1]["bbox"], w / m[0]["size"][0]
                self.mark(y, x - w / 2 + b[0] * k, top - h / 2 + b[1] * k, x - w / 2 + b[2] * k, top - h / 2 + b[3] * k)
            else:
                half = min(w * 0.46, px * n * 0.52)
                self.mark(y, x - half, top - h * 0.36, x + half, top + h * 0.36)

    def draw_text(self, c, y, s, t, f, u, gone):
        """flat caption. `count` runs a number, `strike` crosses it out, enter "slam" for the serious opening"""
        if u < 0:
            return
        size, role = y.get("size", 110), y.get("font", "serif" if s["look"] == "mono" else "sans")
        rows = self.words(y, u).split("\n")
        big = max(self.type.width(r, size, role) for r in rows)
        if big > 1010:
            size *= 1010 / big
        w, lh = max(self.type.width(r, size, role) for r in rows), size * 1.16
        align = {"left": 0, "center": 0.5, "right": 1}[y.get("align", "center")]
        x = y.get("x", 540)
        if s["look"] == "mono" or y.get("enter") == "slam":
            g = group(c, x, y.get("y", 300), y.get("rot", 0), 1 + 0.5 * math.exp(-u / 1.6), 1 if gone is None else ramp(gone, 0, 4, 1, 0))
        else:
            g = self.pop(c, y, u, gone, 0, 540, 300)
        with g:
            for i, r in enumerate(rows):
                outlined(self.type, c, r, 0, (i - (len(rows) - 1) / 2) * lh, size, y.get("color", "white"), y.get("stroke", "#141310"),
                         0.13 if role == "serif" else 0.18, role, align)
            if "_strike" in y and t >= y["_strike"]:
                k = ramp(t, y["_strike"], y["_strike"] + 7, 0, 1.04)
                c.rotate(-4)
                for width, color in ((30, "white"), (20, RED)):
                    c.drawLine(-w * align - 14, 0, -w * align - 14 + (w + 28) * k, 0, pen(color, width))
        self.mark(y, x - w * align, y.get("y", 300) - lh * len(rows) / 2, x + w * (1 - align), y.get("y", 300) + lh * len(rows) / 2)

    def words(self, y, u):
        """text, with {n} replaced by a running number when the layer has "count": [from, to, beats]"""
        if "count" not in y:
            return str(y["text"])
        a, b, beats = (*y["count"], 4)[:3]
        v = a + (b - a) * clamp(u / (beats * self.film.beat)) ** y.get("curve", 1)
        n = f"{v:,.{y.get('digits', 0)}f}"
        return str(y.get("text", "{n}")).replace("{n}", n)

    def draw_ribbon(self, c, y, s, t, f, u, gone):
        """red broadcast ribbon that whips in from the side"""
        if u < 0:
            return
        size, side = y.get("size", 82), -1 if y.get("side", "left") == "left" else 1
        text_w = self.type.width(y["text"], size)
        w = y.get("w", max(520, text_w + 150))
        if text_w > w - 60:
            size *= (w - 60) / text_w
        h = size * 1.5
        x0 = y.get("x", -20 if w < 900 and side < 0 else W + 20 - w if w < 900 else (W - w) / 2)
        top = y.get("y", 225)
        dx = ramp(u, 0, 7, side * 1200, 0, lambda q: back(q, 1.1)) + (0 if gone is None else ramp(gone, 0, 5, 0, side * 1300))
        a, b, ink = {"red": ("#f0413a", "#b8121e", "white"), "yellow": ("#ffe88a", "#ffd23a", "white"), "blue": ("#26407a", "#14224a", "white"),
                     "green": ("#17a56f", "#0b6b48", "white"), "purple": ("#8a5ae0", "#5232a8", "white")}[y.get("color", "red")]
        with group(c, x0 + dx, top - h / 2, y.get("rot", 0)):
            r = skia.Rect.MakeWH(w, h)
            c.drawRect(r.makeOffset(0, 14), skia.Paint(Color=col("#000000", 0.42), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 10)))
            c.drawRect(r, linear(0, h, [(a, 0), (b, 1)]))
            c.drawRect(skia.Rect.MakeXYWH(0, 8, w, 10), fill("white", 0.18))
            c.save()
            c.clipRect(r)
            sh = ((u * 2.2) % 90) / 90 * 1.4 * w - 0.2 * w
            c.skew(-0.45, 0)
            c.drawRect(skia.Rect.MakeXYWH(sh, 0, 90, h), linear(0, 0, [("#ffffff00", 0), ("#ffffff8c", 0.5), ("#ffffff00", 1)], sh, sh + 90))
            c.restore()
            for yy in (0, h - 8):
                c.drawRect(skia.Rect.MakeXYWH(0, yy, w, 8), fill(SUN))
            outlined(self.type, c, y["text"], w / 2, h / 2, size, ink)
        self.mark(y, x0 + (w - text_w) / 2, top - h / 2, x0 + (w + text_w) / 2, top + h / 2)

    def draw_strip(self, c, y, s, t, f, u, gone):
        """small plain label for conditions and notes"""
        if u < 0:
            return
        size = y.get("size", 50)
        w = self.type.width(y["text"], size)
        if w > 1000:
            size, w = size * 1000 / w, 1000
        w, h = w + size, size * 1.58
        bg, ink = {"dark": ("#0a1812eb", "white"), "light": (PAPER, INK), "red": ("#b8121e", "white")}[y.get("color", "dark")]
        with self.pop(c, y, u, gone, 0.3, 540, 1385):
            c.drawRoundRect(skia.Rect.MakeXYWH(-w / 2, -h / 2, w, h), 16, 16, fill(bg))
            self.type.draw(c, y["text"], 0, 0, size, fill(ink))
        self.mark(y, y.get("x", 540) - w / 2, y.get("y", 1385) - h / 2, y.get("x", 540) + w / 2, y.get("y", 1385) + h / 2)

    def draw_bubble(self, c, y, s, t, f, u, gone):
        """speech bubble. tail: left | right, up: true puts the tail on top"""
        if u < 0:
            return
        size = y.get("size", 66)
        w, h = self.type.width(y["text"], size) + size * 1.3, size * 1.75
        x, top = y.get("x", 540), y.get("y", 760)
        with self.pop(c, y, u, gone, 0, 540, 760):
            r = skia.Rect.MakeXYWH(-w / 2, -h / 2, w, h)
            c.drawRoundRect(r, 46, 46, fill(y.get("color", "white")))
            c.drawRoundRect(r, 46, 46, pen(INK, 9))
            c.save()
            c.scale(-1 if y.get("tail", "left") == "right" else 1, -1 if y.get("up") else 1)
            c.translate(-w / 2 + 74, h / 2)
            p = skia.Path()
            p.moveTo(4, 0)
            p.lineTo(10, 48)
            p.lineTo(58, 0)
            c.drawRect(skia.Rect.MakeXYWH(6, -8, 50, 14), fill(y.get("color", "white")))
            c.drawPath(p, fill(y.get("color", "white")))
            c.drawPath(p, pen(INK, 9))
            c.restore()
            self.type.draw(c, y["text"], 0, 0, size, fill(INK))
        self.mark(y, x - w / 2, top - h / 2, x + w / 2, top + h / 2)

    def draw_seal(self, c, y, s, t, f, u, gone):
        """rotating gold price star with up to two lines"""
        if u < 0:
            return
        d, x, top = y.get("size", 360), y.get("x", 850), y.get("y", 900)
        a, b = {"red": ("#ff2440", "#b4001c"), "purple": ("#7a4af0", "#3f1ea8"), "blue": ("#2a86f0", "#0c3f9c"), "green": ("#18b26c", "#086040")}[y.get("color", "red")]
        k = ramp(u, 0, 7, 3, 1, back) * (1 if gone is None else ramp(gone, 0, 5, 1, 0))
        with group(c, x, top, y.get("rot", 8), k * d / 220, 1, shadow(26, 20, alpha=0.45), box=(-110, -110, 110, 110)):
            c.save()
            c.rotate(t * 1.4)
            p = star(0, 0, 106, 92, 22)
            c.drawPath(p, linear(-106, 106, [("#fff6b0", 0), ("#ffb81e", 0.45), ("#c86a00", 0.55), ("#ffe27a", 1)], -106, 106))
            c.drawPath(p, pen("#7a3a00", 2.5))
            c.restore()
            c.drawCircle(0, 0, 82, radial(0, 0, 82, [(a, 0), (b, 1)]))
            c.drawCircle(0, 0, 82, pen("#fff3b8", 4))
            c.drawCircle(0, 0, 75, pen("#ffd75a", 2, cap=skia.Paint.kButt_Cap, PathEffect=skia.DashPathEffect.Make([5, 5], 0)))
            word = self.words(y, u)
            size = min(88, 138 / max(0.6, self.type.width(word, 1)))
            sub = y.get("sub")
            outlined(self.type, c, word, 0, -14 if sub else 0, size)
            if sub:
                outlined(self.type, c, sub, 0, 40, min(34, 100 / self.type.width(sub, 1)), SUN)
        self.mark(y, x - d * 0.4, top - d * 0.4, x + d * 0.4, top + d * 0.4)

    def draw_card(self, c, y, s, t, f, u, gone):
        """rows of information. kind: table | receipt | screen | page. Rows appear one after another from `at`, every `step` beats"""
        if u < 0:
            return
        kind, rows, size = y.get("kind", "table"), y["rows"], y.get("size", 62)
        w, step = y.get("w", 940), y.get("step", 0.5) * self.film.beat
        lh, head = size * 1.42, size * 1.5 if y.get("title") else size * 0.4
        note = y.get("note")
        nh = size * 0.95 if note else size * 0.35
        h = head + lh * len(rows) + nh
        x, top = y.get("x", 540), y.get("y", 860)
        role = {"screen": "digital"}.get(kind, "sans")
        bg, ink, bar = {"table": (PAPER, INK, y.get("bar", GREEN)), "receipt": ("#fffdf4", INK, None),
                        "screen": ("#121c22", "#cdeef6", y.get("bar", GREEN)), "page": ("white", INK, None)}[kind]
        with self.pop(c, y, u, gone, 0.4, 540, 860):
            r = skia.Rect.MakeXYWH(-w / 2, -h / 2, w, h)
            c.drawRoundRect(r.makeOffset(0, 22), 30, 30, skia.Paint(Color=col("#00140e", 0.4), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 14)))
            c.save()
            if kind == "receipt":
                p = skia.Path()
                p.moveTo(-w / 2, -h / 2)
                p.lineTo(w / 2, -h / 2)
                n = 20
                for i in range(n + 1):
                    p.lineTo(w / 2 - w * i / n, h / 2 + (18 if i % 2 else 0))
                p.close()
                c.drawPath(p, fill(bg))
                c.clipPath(p, True)
            else:
                c.drawRoundRect(r, 28, 28, fill(bg))
                c.clipRRect(skia.RRect.MakeRectXY(r, 28, 28), True)
            yy = -h / 2
            if y.get("title"):
                if bar:
                    c.drawRect(skia.Rect.MakeXYWH(-w / 2, yy, w, head * 0.86), fill(bar))
                ts = min(size, (w - 60) / self.type.width(y["title"], 1))
                self.type.draw(c, y["title"], 0, yy + head * 0.43, ts, fill("white" if bar else ink))
                if not bar:
                    c.drawLine(-w / 2 + 26, yy + head * 0.92, w / 2 - 26, yy + head * 0.92, pen(ink, 5, PathEffect=skia.DashPathEffect.Make([14, 12], 0) if kind == "receipt" else None))
            yy += head
            for i, row in enumerate(rows):
                if u < 5 + i * step:
                    break
                a, b = (row if isinstance(row, list) else [row, None])
                on = y.get("mark") == i + 1
                if on and u > 5 + (len(rows)) * step:
                    c.drawRect(skia.Rect.MakeXYWH(-w / 2, yy, w, lh), fill(RED, 0.5 if kind == "screen" else 0.16))
                if i and kind == "table":
                    c.drawLine(-w / 2, yy, w / 2, yy, pen("#d8cfae", 5, cap=skia.Paint.kButt_Cap))
                room = w - 90
                need = self.type.width(str(a), size, role) + (self.type.width(str(b), size, role) + 40 if b is not None else 0)
                fs = size * min(1, room / max(1, need))
                self.type.draw(c, str(a), -w / 2 + 45, yy + lh / 2, fs, fill("#ffd76a" if on and kind == "screen" else ink), role, 0)
                if b is not None:
                    self.type.draw(c, str(b), w / 2 - 45, yy + lh / 2, fs, fill(RED if kind != "screen" else "mint"), role, 1)
                yy += lh
            if note:
                self.type.draw(c, note, 0, h / 2 - nh * 0.5, min(size * 0.6, (w - 60) / self.type.width(note, 1)), fill("#5a523e" if kind != "screen" else "#8fb0b8"))
            c.restore()
            if kind != "receipt":
                c.drawRoundRect(r, 28, 28, pen(INK, 10))
        self.mark(y, x - w / 2, top - h / 2, x + w / 2, top + h / 2)

    def draw_prop(self, c, y, s, t, f, u, gone):
        """a 3D object. enter: drop | left | right | up | pop | cut. move: sway | hop | still | run | walk-left | walk-right"""
        if u < (-8 if y.get("enter") == "drop" else 0):
            return
        sid = y["_sprite"]
        if y.get("talk") and self.talking(y, s, t) > 0.3 and y.get("_open") in self.meta:
            sid = y["_open"]
        w, x, top = y.get("w", 720), y.get("x", 540), y.get("y", 1000)
        m = self.meta.get(sid)
        if m is None:                                         # draft: a labelled box in the right place
            r = skia.Rect.MakeXYWH(x - w / 2, top - w / 2, w, w)
            c.drawRoundRect(r, 40, 40, fill("#00000055"))
            c.drawRoundRect(r, 40, 40, pen("white", 6))
            self.type.draw(c, y["name"], x, top, 70, fill("white"))
            return
        n, h = len(m), w * m[0]["size"][1] / m[0]["size"][0]
        b = (f / self.film.beat) * y.get("rate", 1) + y.get("phase", 0)
        move = y.get("move", "hop" if len(m) > 2 and "corners" in m[0] and m[0]["corners"] and len(m) > 4 else "sway")
        play = y.get("play")                                  # beats a "play" prop needs to run through its pictures
        if y["name"] == "podium" or n == 2 and play is None:
            i = int(f / (self.film.beat / 2)) % n
        elif play is not None:
            i = (n - 1) * (tri(u / (play * self.film.beat)) if y.get("loop") else clamp((u - y.get("wait", 0) * self.film.beat) / (play * self.film.beat)))
        else:
            i = (n - 1) / 2 * (1 - math.cos(math.pi * b * 0.5))
        hop = {"hop": 26, "run": 40, "walk-left": 26, "walk-right": 26}.get(move, 0) * y.get("bounce", 1)
        up = abs(math.sin(math.pi * b)) * hop
        squash = math.exp(-((b % 1) * 6)) * 0.045 * min(1, hop / 20)
        dx = {"walk-left": -1, "walk-right": 1}.get(move, 0) * max(0, u if gone is None else u - max(0, gone)) * y.get("pace", 5)
        dy, k, rot = 0, 1, y.get("rot", 0)
        e = y.get("enter", "cut")
        if e == "drop":
            dy = ramp(u, -8, 0, -1500, 0) if u < 0 else -60 * abs(math.sin(u * 0.42)) * math.exp(-u / 7)
        elif e == "up":
            dy = ramp(u, 0, 12, 1200, 0, back)
        elif e in ("left", "right"):
            dx += ramp(u, 0, 12, -1300 if e == "left" else 1300, 0, out3)
        elif e == "pop":
            k = ramp(u, 0, 9, 0.05, 1, back)
        if gone is not None and gone >= 0:
            how = y.get("exit", "pop")
            if how == "pop":
                k *= ramp(gone, 0, 5, 1, 0)
            else:
                dx += ramp(gone, 0, 6, 0, -1400 if how == "left" else 1400)
        shade, foot = y.get("shadow", 0 if y["name"] in ("podium", "plug", "remote") else 0.5), 0
        boxes = [q["bbox"] for q in m if q["bbox"]]
        if boxes:
            foot = (max(q[3] for q in boxes) / m[0]["size"][1] - 0.5) * h
        if shade and e != "drop" or shade and u >= 0:
            sw = w * 0.62
            with group(c, x + dx, top + foot - 0.02 * h, sy=0.18):
                c.drawCircle(0, 0, sw / 2, radial(0, 0, sw / 2, [(("#06120e", shade * (1 - up / 140)), 0), (("#06120e", 0), 1)]))
        dim = y.get("tint")
        filt = None
        if dim == "shadow":
            filt = skia.ImageFilters.ColorFilter(skia.ColorFilters.Matrix([0.2, 0, 0, 0, 0, 0, 0.2, 0, 0, 0, 0, 0, 0.2, 0, 0, 0, 0, 0, 1, 0]))
        elif dim == "gray":
            filt = skia.ImageFilters.ColorFilter(skia.ColorFilters.Matrix([0.25, 0.45, 0.06, 0, 0] * 3 + [0, 0, 0, 1, 0]))
        elif shade:
            filt = shadow(12, 20, "#00141e", 0.28)
        with group(c, x + dx, top + dy - up + foot, rot, k * (1 + squash) * (-1 if y.get("flip") else 1), y.get("alpha", 1), filt, sy=k * (1 - squash),
                   box=(-w / 2, -foot - h / 2, w / 2, -foot + h / 2)):
            c.translate(0, -foot)
            q, scale = self.put(c, sid, i, w)
            if q["corners"] and q["front"]:
                self.window(c, y, s, t, u, [[(a - q["size"][0] / 2) * scale, (b2 - q["size"][1] / 2) * scale] for a, b2 in q["corners"]])
        if boxes:
            bx = [min(q[0] for q in boxes), min(q[1] for q in boxes), max(q[2] for q in boxes), max(q[3] for q in boxes)]
            g = w / m[0]["size"][0]
            self.mark(y, x + dx - w / 2 + bx[0] * g, top + dy - h / 2 + bx[1] * g, x + dx - w / 2 + bx[2] * g, top + dy - h / 2 + bx[3] * g)

    def talking(self, y, s, t):
        """0..1 loudness of the lines this character speaks: "talk": 1 or [1, 3] (line numbers in this shot)"""
        for n in y["talk"] if isinstance(y["talk"], list) else [y["talk"]]:
            l = s["lines"][int(n) - 1]
            if 0 <= t - l["_from"] < l["_dur"]:
                return l["_env"][t - l["_from"]]
        return 0

    def window(self, c, y, s, t, u, quad):
        """draw into a tilted screen: the host's face, or words on a laptop or a meter"""
        dw, dh = (480, 344) if y["name"] == "host" else (800, 500) if y["name"] == "laptop" else (620, 194)
        m = skia.Matrix()
        if not m.setPolyToPoly([skia.Point(0, 0), skia.Point(dw, 0), skia.Point(dw, dh), skia.Point(0, dh)], [skia.Point(*q) for q in quad]):
            return
        c.save()
        c.concat(m)
        if y["name"] == "host":
            c.saveLayer(None, skia.Paint(BlendMode=skia.BlendMode.kScreen))
            face(c, y.get("face", "happy"), t, self.talking(y, s, t) if "talk" in y else 0, self.film.beat, y.get("glow", "#ffc065"))
            c.restore()
        else:
            color = y.get("screen_color", "#7dffb8" if y["name"] == "laptop" else "#ffd23a")
            rows = self.words({"text": "", **y.get("screen", {})} if isinstance(y.get("screen"), dict) else {"text": y.get("screen", "")}, u).split("\n")
            if y["name"] == "laptop":
                c.drawRect(skia.Rect.MakeWH(dw, dh), fill("#04281c" if rows != [""] else "#10131c"))
            for i, r in enumerate(rows):
                size = min(dh * 0.62 / len(rows) * (1.1 if len(rows) > 1 else 1), (dw - 50) / max(0.5, self.type.width(r, 1, "digital")))
                self.type.draw(c, r, dw / 2, dh * (i + 0.5) / len(rows), size, fill(color, MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 9)), "digital")
                self.type.draw(c, r, dw / 2, dh * (i + 0.5) / len(rows), size, fill(color), "digital")
        c.restore()

    def draw_confetti(self, c, y, s, t, f, u, gone):
        if u < 0:
            return
        g, dr, power = 1.25, 0.965, y.get("power", 1)
        for i in range(y.get("n", 100)):
            r = random.Random(f"c{i}{y['_n']}")
            side = 1 if i % 2 else -1
            vx, vy = -side * (8 + r.random() * 26) * power, -(26 + r.random() * 44) * power
            q = (1 - dr ** u) / (1 - dr)
            px = (W + 30 if side > 0 else -30) + vx * q * 0.95
            py = y.get("y", 1250) + vy * q + g * u * u * 0.42
            if py > H + 40:
                continue
            w = 14 + r.random() * 16
            h = w * (0.45 + r.random() * 0.7) * abs(math.cos(u * (0.2 + r.random() * 0.3) + i))
            with group(c, px, py, u * (r.random() * 26 - 13)):
                c.drawRect(skia.Rect.MakeXYWH(-w / 2, -h / 2, w, h), fill(CONFETTI[i % 7]))

    def draw_streaks(self, c, y, s, t, f, u, gone):
        if u >= 0 and gone is None or u >= 0 and gone < 0:
            streaks(c, u, y.get("x", 540), y.get("y", 1000), y.get("color", "#ffe88a"), y.get("speed", 1.2))

    def draw_ring(self, c, y, s, t, f, u, gone):
        draw_ring(c, u, y.get("x", 540), y.get("y", 960), y.get("color", "white"), y.get("size", 1900))

    def draw_flare(self, c, y, s, t, f, u, gone):
        if 0 <= u < 28:
            self.flare(c, y.get("x", 540), y.get("y", 960), y.get("size", 1100) * float(np.interp(u, [0, 5, 27], [1.2, 0.8, 0])), u * 3)

    def draw_cross(self, c, y, s, t, f, u, gone):
        """big red X"""
        x, top, d = y.get("x", 540), y.get("y", 1000), y.get("size", 480) / 2
        for w, color in ((d * 0.32, "white"), (d * 0.22, RED)):
            for a, sx in ((0, 1), (4, -1)):
                k = ramp(u, a, a + 5, 0, 1)
                if k > 0:
                    c.drawLine(x - sx * d, top - d, x - sx * d + 2 * sx * d * k, top - d + 2 * d * k, pen(color, w))

    def draw_circle(self, c, y, s, t, f, u, gone):
        """hand-drawn ring around a mistake"""
        if u < 0:
            return
        w, h = y.get("w", 260), y.get("h", 170)
        with group(c, y.get("x", 540), y.get("y", 800), -10):
            p = skia.Path()
            p.addArc(skia.Rect.MakeXYWH(-w / 2, -h / 2, w, h), -70, 358 * ramp(u, 0, 10, 0, 1))
            c.drawPath(p, pen(y.get("color", RED), 12))

    def draw_particles(self, c, y, s, t, f, u, gone):
        """kind: hearts | notes | sweat | steam | zzz | bang"""
        if u < 0 or gone is not None and gone >= 0:
            return
        x, top, kind = y.get("x", 540), y.get("y", 900), y.get("kind", "hearts")
        n, life = y.get("n", {"hearts": 9, "bang": 1}.get(kind, 3)), {"hearts": 46, "steam": 72, "sweat": 40}.get(kind, 80)
        for i in range(n):
            if kind == "bang":
                with group(c, x, top, 8, ramp(u, 0, 6, 0, 1, back)):
                    outlined(self.type, c, "！", 0, 0, y.get("size", 150), RED, "white", 0.24)
                continue
            q = (u + i * life / n) % life
            if q > u:
                continue
            k = q / life
            a = math.sin(math.pi * k)
            if kind == "steam":
                c.drawRoundRect(skia.Rect.MakeXYWH(x + 24 * i + 16 * math.sin(u * 0.15 + i), top - k * 170, 20, 70), 10, 10,
                                skia.Paint(Color=col("white", 0.6 * a), MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 8)))
            elif kind == "sweat":
                with group(c, x + 50 * i, top + k * 90, 0, 1, a):
                    p = skia.Path()
                    p.moveTo(0, -30)
                    p.cubicTo(26, 4, 18, 24, 0, 24)
                    p.cubicTo(-18, 24, -26, 4, 0, -30)
                    c.drawPath(p, fill("#bfeeff"))
                    c.drawPath(p, pen("white", 5))
            else:
                dx = (rnd(i, "h") - 0.5) * 260 * k if kind == "hearts" else 120 * k + 14 * i
                with group(c, x + dx + 14 * math.sin(q * 0.2 + i), top - 260 * k, 14 * math.sin(q * 0.15 + i), 0.6 + 0.5 * k, a):
                    if kind == "hearts":
                        p = heart()
                        c.drawPath(p, pen("white", 16))
                        c.drawPath(p, fill("#ff4a8a"))
                    elif kind == "zzz":
                        outlined(self.type, c, "Z", 0, 0, 90)
                    else:
                        note(c, i)

    def draw_custom(self, c, y, s, t, f, u, gone):
        fn = getattr(self.custom, y["name"], None) if self.custom else None
        if fn is None:
            raise SystemExit(f"{s['id']}: custom layer {y['name']!r} needs a function of that name in shots.py")
        c.save()
        fn(c, u=u, t=t, f=f, y=y, shot=s, p=self)
        c.restore()


# ---------- shapes ----------
def star(x, y, r1, r2, n=5):
    p = skia.Path()
    p.addPoly([skia.Point(x + (r1 if i % 2 == 0 else r2) * math.cos(-math.pi / 2 + i * math.pi / n),
                          y + (r1 if i % 2 == 0 else r2) * math.sin(-math.pi / 2 + i * math.pi / n)) for i in range(2 * n)], True)
    return p


def heart():
    p = skia.Path()
    p.moveTo(0, 42)
    p.cubicTo(-70, -8, -44, -56, -14, -46)
    p.cubicTo(-4, -42, 0, -32, 0, -28)
    p.cubicTo(0, -32, 4, -42, 14, -46)
    p.cubicTo(44, -56, 70, -8, 0, 42)
    p.close()
    return p


def note(c, i):
    for w, color in ((22, "#141310"), (10, "white")):
        c.drawLine(14, -50, 14, 20, pen(color, w))
        c.drawLine(14, -50, 44, -34, pen(color, w))
        c.drawOval(skia.Rect.MakeXYWH(-16, 8, 32, 24), fill(color) if w == 10 else pen(color, 14))


def draw_ring(c, u, x, y, color, size):
    if 0 <= u <= 14:
        c.drawCircle(x, y, ramp(u, 0, 14, 40, size / 2, out3), pen(color, ramp(u, 0, 14, 46, 2), ramp(u, 0, 14, 0.9, 0)))


def streaks(c, t, x, y, color, speed):
    for i in range(46):
        r = random.Random(f"k{i}")
        a, o, v = r.random() * math.pi * 2, r.random(), r.random()
        u = (o + t * 0.028 * speed * (0.6 + v)) % 1
        d, n = 60 + u * u * 1300, 10 + u * 130
        c.drawLine(x + math.cos(a) * d, y + math.sin(a) * d, x + math.cos(a) * (d + n), y + math.sin(a) * (d + n),
                   pen(color, 1.5 + u * 4, min(1, u * 3) * 0.85))


def halftone(c):
    if not hasattr(halftone, "pic"):
        s = skia.Surface(W, H)
        k = s.getCanvas()
        for j in range(H // 46 + 1):
            for i in range(W // 46 + 1):
                yy = j * 46 + 23
                a = clamp(1 - yy / (H * 0.36)) + clamp((yy - H * 0.78) / (H * 0.22))
                if a > 0.01:
                    k.drawCircle(i * 46 + 23, yy, 11, fill("white", 0.3 * a))
        halftone.pic = s.makeImageSnapshot()
    c.drawImage(halftone.pic, 0, 0)


def grid(c, y, t):
    """floor lines running towards the camera"""
    vx, vy = 540, y - 60
    for i in range(-14, 15):
        c.drawLine(vx + i * 62, y, vx + i * 62 * 11, y + 620, pen(SUN, 4, 0.35, cap=skia.Paint.kButt_Cap))
    for j in range(9):
        d = (j + (t * 0.07) % 1) / 9
        yy = vy + 60 / max(0.04, 1 - d * 0.94)
        if y <= yy < H + 40:
            c.drawLine(-60, yy, W + 60, yy, pen(SUN, 2 + 5 * d, 0.35, cap=skia.Paint.kButt_Cap))


def face(c, e, t, m, beat, color):
    """the host's face on its 480x344 screen. happy | wink | down | star | heart | stern | think | wow | off"""
    c.clipRRect(skia.RRect.MakeRectXY(skia.Rect.MakeWH(480, 344), 46, 46), True)
    if e != "off":
        c.drawPaint(radial(240, 155, 330, [("#7832288c", 0), ("#280c1833", 1)]))
        c.saveLayer(None, skia.Paint(ImageFilter=skia.ImageFilters.DropShadow(0, 0, 7, 7, col(color))))
        blink = (t + 11) % 58 < 4 and e not in ("wink", "star", "heart")
        for cx, right in ((150, False), (330, True)):
            if blink or (e == "wink" and right):
                p = skia.Path()
                p.moveTo(cx - 38, 128)
                p.quadTo(cx, 96 if e == "wink" else 140, cx + 38, 128)
                c.drawPath(p, pen(color, 15))
            elif e == "star":
                with group(c, cx, 122, t * 1.7):
                    c.drawPath(star(0, 0, 52, 22), fill(color))
            elif e == "heart":
                with group(c, cx, 128, scale=1 + 0.18 * math.exp(-(t % beat) / 4)):
                    c.drawPath(heart(), fill(color))
            else:
                dy = {"down": 16, "think": -16}.get(e, 0)
                dx = math.sin(t * 0.7) * 9 if e == "down" else 10 if e == "think" else 0
                hh = 56 if e == "wow" else 46
                c.drawRoundRect(skia.Rect.MakeXYWH(cx - 25 + dx, 122 - hh + dy, 50, hh * 2), 25, 25, fill(color))
                c.drawCircle(cx + 8 + dx, 104 + dy, 9, fill("#241018"))
                if e == "stern":
                    a, b = (84, 44) if right else (44, 84)
                    c.drawLine(cx - 46, b if right else a, cx + 46, a if right else b, pen(color, 15))
        o, p = min(1, m * 1.25), skia.Path()
        if e == "wow":
            c.drawOval(skia.Rect.MakeXYWH(240 - 24 - 8 * o, 244 - 28 - 14 * o, 48 + 16 * o, 56 + 28 * o), fill(color))
        else:
            if e == "stern":
                p.moveTo(196, 238 - o * 14)
                p.quadTo(240, 226 - o * 26, 284, 238 - o * 14)
                p.quadTo(240, 244 + o * 44, 196, 238 - o * 14)
            else:
                p.moveTo(178, 214)
                p.quadTo(240, 246 + 6 * o, 302, 214)
                p.quadTo(240, 254 + 82 * o, 178, 214)
            c.drawPath(p, fill(color))
            c.drawPath(p, pen(color, 12))
        for cx in (88, 392):
            c.drawCircle(cx, 208, 20, fill("#ff6a5a", 0.75))
        c.restore()
    for i in range(43):
        c.drawRect(skia.Rect.MakeXYWH(0, i * 8, 480, 3), fill("#000000", 0.28))


def make_flare(n=600):
    y, x = np.mgrid[-1:1:n * 1j, -1:1:n * 1j]
    r = np.hypot(x, y) + 1e-6

    def ray(a, w, length):
        u, v = x * np.cos(a) + y * np.sin(a), -x * np.sin(a) + y * np.cos(a)
        k = 1 - np.clip(np.abs(u) / length, 0, 1)
        return np.exp(-np.abs(v) / (w * k + 1e-4)) * k ** 1.5

    light = np.exp(-(r / 0.055) ** 2) * 1.6 + np.exp(-r / 0.10) * 0.55 + ray(0, 0.012, 0.98) * 1.1 + ray(np.pi / 2, 0.012, 0.8)
    light += (ray(np.pi / 4, 0.007, 0.42) + ray(-np.pi / 4, 0.007, 0.42)) * 0.55
    rgb = np.stack([light, light * 0.93, light * 0.74], -1) * np.clip((1 - r) / 0.12, 0, 1)[..., None]
    a = np.clip(rgb.max(-1), 0, 1)
    return skia.Image.fromarray((np.dstack([np.clip(rgb, 0, 1), a]) * 255).astype(np.uint8), colorType=skia.kRGBA_8888_ColorType)


def make_bokeh(n=200):
    y, x = np.mgrid[-1:1:n * 1j, -1:1:n * 1j]
    r = np.hypot(x, y)
    a = np.clip((1 - r / 0.9) * 14, 0, 1) * (0.35 + 0.65 * np.clip(r / 0.9, 0, 1) ** 6) * 0.59
    return skia.Image.fromarray((np.dstack([a, a, a, a]) * 255).astype(np.uint8), colorType=skia.kRGBA_8888_ColorType)


def film_module(folder, name):
    path = os.path.join(folder, name)
    if not os.path.exists(path):
        return None
    import importlib.util
    spec = importlib.util.spec_from_file_location("film_" + name[:-3], path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod
