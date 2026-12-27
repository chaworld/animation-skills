"""Doodle drawing helpers: low-res (360x640 logical), aliased, thick-outline, flat-fill.

Import in a per-film draw script:
    from doodle_lib import *
    set_outdir("project/public/img")
    im, d = canvas(); hint(...)

Every asset is a full 360x640 RGBA layer, positioned in world coordinates,
so the Remotion side can stack layers without per-asset offsets and the
checker can read each layer's real bounding box from its alpha.
"""
import math, os, random, sys
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from paths import font as _font

W, H = 360, 640
FONT = _font()
OUTDIR = "."
K = (0, 0, 0, 255); WH = (255, 255, 255, 255)
YEL = (255, 201, 40, 255); BLU = (52, 120, 220, 255); RED = (226, 48, 40, 255)
GRY = (150, 150, 150, 255); LG = (215, 215, 215, 255); ORG = (245, 120, 30, 255)
NAVY = (40, 52, 100, 255); BRN = (140, 90, 45, 255); GRN = (70, 170, 90, 255)
PINK = (240, 150, 180, 255); PAPER = (255, 250, 232, 255); SKIN = (255, 228, 200, 255)
LW = 3

def set_outdir(p):
    global OUTDIR
    OUTDIR = p; os.makedirs(p, exist_ok=True)

def save(im, name):
    im.save(os.path.join(OUTDIR, f"{name}.png"))

def canvas(bg=None):
    """New full-frame layer. bg=None -> transparent. Text drawn without anti-aliasing."""
    im = Image.new("RGBA", (W, H), bg if bg else (0, 0, 0, 0))
    d = ImageDraw.Draw(im); d.fontmode = "1"
    return im, d

# ---------- hand-drawn primitives (deterministic jitter, so frames never 'boil') ----------
def jit(pts, seed, amp=0.7, step=8, closed=False):
    r = random.Random(seed); out = []
    P = pts + [pts[0]] if closed else pts
    for (x1, y1), (x2, y2) in zip(P, P[1:]):
        n = max(1, int(math.hypot(x2 - x1, y2 - y1) / step))
        for i in range(n):
            t = i / n; out.append((x1 + (x2 - x1) * t + r.uniform(-amp, amp), y1 + (y2 - y1) * t + r.uniform(-amp, amp)))
    out.append(P[-1])
    if closed: out[-1] = out[0]
    return out

def line(d, pts, w=LW, c=K, seed=1, amp=0.7):
    p = jit(pts, seed, amp)
    d.line(p, fill=c, width=w, joint="curve")
    if w > 1:
        for x, y in (p[0], p[-1]): d.ellipse([x - w / 2 + .5, y - w / 2 + .5, x + w / 2 - .5, y + w / 2 - .5], fill=c)

def poly(d, pts, fill, w=LW, seed=2, amp=0.6):
    p = jit(pts, seed, amp, closed=True)
    if fill: d.polygon(p, fill=fill)
    if w: d.line(p, fill=K, width=w, joint="curve")

def ell_pts(cx, cy, rx, ry, n=40, a0=0, a1=360):
    return [(cx + rx * math.cos(math.radians(a)), cy + ry * math.sin(math.radians(a))) for a in [a0 + (a1 - a0) * i / n for i in range(n + 1)]]

def ell(d, cx, cy, rx, ry, fill, w=LW, seed=3):
    p = jit(ell_pts(cx, cy, rx, ry)[:-1], seed, 0.5, step=6, closed=True)
    if fill: d.polygon(p, fill=fill)
    if w: d.line(p, fill=K, width=w, joint="curve")

def rect(d, x0, y0, x1, y1, fill, w=LW, seed=4):
    poly(d, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], fill, w, seed)

def paper(d, x0, y0, x1, y1, seed=600, fill=PAPER):
    poly(d, [(x0, y0), (x1, y0 + 2), (x1 - 2, y1), (x0 + 2, y1 - 2)], fill, seed=seed)

def text(d, xy, s, size, fill=K, anchor="mm", stroke=0, sc=K):
    f = ImageFont.truetype(FONT, size)
    d.text(xy, s, font=f, fill=fill, anchor=anchor, stroke_width=stroke, stroke_fill=sc)

def arrowhead(d, x0, y0, x1, y1, col):
    a = math.atan2(y1 - y0, x1 - x0)
    for da in (0.5, -0.5): d.line([(x1, y1), (x1 - 13 * math.cos(a + da), y1 - 13 * math.sin(a + da))], fill=col, width=3)

# ---------- on-screen text cues (the 'hint' layers the checker protects) ----------
def hint(name, txt, tx, ty, size=18, col=RED, arrow=None, circle=None, anchor="mm", under=False):
    """Hand-written label. arrow=(x0,y0,x1,y1) points at the key item; circle=(cx,cy,rx,ry) rings it."""
    im, d = canvas()
    if circle:
        cx, cy, rx, ry = circle; line(d, ell_pts(cx, cy, rx, ry, 30, -200, 165), w=3, c=col, seed=11, amp=1.0)
    if arrow:
        x0, y0, x1, y1 = arrow; mx, my = (x0 + x1) / 2 + 5, (y0 + y1) / 2 - 5
        line(d, [(x0, y0), (mx, my), (x1, y1)], w=3, c=col, seed=13, amp=0.4); arrowhead(d, mx, my, x1, y1, col)
    text(d, (tx, ty), txt, size, fill=col, anchor=anchor, stroke=3, sc=WH)
    if under:
        f = ImageFont.truetype(FONT, size); wdt = d.textlength(txt, font=f); x0 = tx - wdt / 2
        line(d, [(x0, ty + size * 0.7), (x0 + wdt, ty + size * 0.7 + 2)], w=3, c=col, seed=5)
    save(im, name)

def card(name, big, small, col=RED):
    """Act title card on taped paper, centred around y=260."""
    im, d = canvas()
    poly(d, [(40, 170), (320, 164), (326, 350), (36, 356)], PAPER, seed=2100)
    d.polygon([(150, 160), (210, 158), (212, 176), (148, 178)], fill=(230, 225, 170, 255))
    text(d, (180, 230), big, 40); line(d, [(80, 262), (280, 265)], w=3, c=col, seed=2101)
    text(d, (180, 300), small, 32, fill=col, stroke=2, sc=WH); save(im, name)

def stamp(name, txt, x=180, y=260, rot=-12, size=36, col=RED):
    im, d = canvas(); r = int(size * 1.5)
    d.ellipse([x - r, y - r, x + r, y + r], outline=col, width=5); d.ellipse([x - r + 6, y - r + 6, x + r - 6, y + r - 6], outline=col, width=2)
    text(d, (x, y), txt, size, fill=col); im = im.rotate(rot, center=(x, y)); save(im, name)

def bar(name, label, pct, y=150, col=GRN):
    im, d = canvas(); text(d, (180, y - 18), f"{label} {pct}%", 16, fill=col, stroke=2, sc=WH)
    rect(d, 90, y - 8, 270, y + 12, WH, w=2, seed=2470); d.rectangle([92, y - 6, 92 + 176 * pct / 100, y + 10], fill=col); save(im, name)

def bubble(name, txt, x0=230, y0=150, x1=350, y1=206, col=ORG, size=22):
    im, d = canvas(); tx = x0 + (x1 - x0) * 0.75
    poly(d, [(x0, y0), (x1, y0), (x1, y1), (tx + 10, y1), (tx - 4, y1 + 26), (tx - 10, y1), (x0, y1)], WH, seed=4110)
    text(d, ((x0 + x1) / 2, (y0 + y1) / 2), txt, size, fill=col); save(im, name)

def clock(d, x, y, h, m, r=24):
    ell(d, x, y, r, r, WH, seed=60)
    for i in range(12):
        a = math.radians(i * 30); d.rectangle([x + (r - 5) * math.cos(a) - 1, y + (r - 5) * math.sin(a) - 1, x + (r - 5) * math.cos(a) + 1, y + (r - 5) * math.sin(a) + 1], fill=K)
    am = math.radians(m * 6 - 90); ah = math.radians((h % 12 + m / 60) * 30 - 90)
    line(d, [(x, y), (x + r * .8 * math.cos(am), y + r * .8 * math.sin(am))], w=2, seed=61, amp=.1)
    line(d, [(x, y), (x + r * .5 * math.cos(ah), y + r * .5 * math.sin(ah))], w=3, seed=62, amp=.1)

def grid(d, c=(214, 232, 250, 255)):
    for gx in range(0, W, 20): d.line([(gx, 0), (gx, H)], fill=c, width=1)
    for gy in range(0, H, 20): d.line([(0, gy), (W, gy)], fill=c, width=1)

def plain(bg=(248, 248, 248, 255)):
    return canvas(bg)

def floor_bg(name, bg=(246, 246, 246, 255), floor=(225, 225, 225, 255), y=500):
    im, d = canvas(bg); d.rectangle([0, y, W, H], fill=floor); line(d, [(0, y), (W, y)], seed=3400); save(im, name)

# ---------- character ----------
def _hair(d, x, y, hair, seed):
    if hair == "bowl":
        hp = ell_pts(x, y, 26, 30, 24, 180, 360) + [(x + 26, y - 6), (x + 16, y - 10), (x + 10, y - 4), (x + 2, y - 11), (x - 6, y - 5), (x - 14, y - 11), (x - 26, y - 6)]
        poly(d, hp, K, w=0, seed=seed)
    elif hair == "spike":
        for k in range(6): poly(d, [(x - 24 + k * 9, y - 16), (x - 19 + k * 9, y - 34 - (k % 2) * 5), (x - 14 + k * 9, y - 16)], K, w=0, seed=seed + k)
    elif hair == "messy":
        hp = ell_pts(x, y, 27, 31, 24, 180, 360) + [(x + 27, y - 4), (x + 20, y - 2), (x + 14, y - 12), (x + 6, y - 1), (x - 4, y - 12), (x - 12, y - 2), (x - 20, y - 10), (x - 27, y - 4)]
        poly(d, hp, (60, 50, 45, 255), w=0, seed=seed)
    elif hair == "pig":
        poly(d, ell_pts(x, y, 26, 30, 24, 180, 360) + [(x + 26, y - 8), (x - 26, y - 8)], K, w=0, seed=seed)
        ell(d, x - 32, y - 6, 8, 12, K, w=0, seed=seed + 5); ell(d, x + 32, y - 6, 8, 12, K, w=0, seed=seed + 6)

def head(d, x, y, hair="bowl", eyes="dot", mouth="flat", brows=None, headband=False, seed=10):
    """eyes: dot|closed|happy  mouth: flat|o|smile|chew|yawn  brows: None|angry"""
    ell(d, x, y, 25, 29, WH, seed=seed)
    _hair(d, x, y, hair, seed + 1)
    if headband:
        poly(d, [(x - 26, y - 14), (x + 26, y - 14), (x + 26, y - 6), (x - 26, y - 6)], WH, w=2, seed=seed + 9); d.rectangle([x - 4, y - 13, x + 4, y - 7], fill=RED)
    if eyes == "dot": d.rectangle([x - 10, y + 1, x - 7, y + 5], fill=K); d.rectangle([x + 7, y + 1, x + 10, y + 5], fill=K)
    elif eyes == "closed": line(d, [(x - 12, y + 4), (x - 5, y + 4)], w=2, seed=3, amp=.2); line(d, [(x + 5, y + 4), (x + 12, y + 4)], w=2, seed=4, amp=.2)
    elif eyes == "happy": line(d, [(x - 12, y + 5), (x - 8, y + 1), (x - 4, y + 5)], w=2, seed=3, amp=.1); line(d, [(x + 4, y + 5), (x + 8, y + 1), (x + 12, y + 5)], w=2, seed=4, amp=.1)
    if brows == "angry": line(d, [(x - 13, y - 6), (x - 5, y - 1)], w=2, seed=7, amp=.2); line(d, [(x + 5, y - 1), (x + 13, y - 6)], w=2, seed=8, amp=.2)
    if mouth == "flat": line(d, [(x - 6, y + 15), (x + 5, y + 15)], w=2, seed=2, amp=.3)
    elif mouth == "o": ell(d, x, y + 16, 3, 4, K, w=0)
    elif mouth == "smile": line(d, [(x - 7, y + 13), (x, y + 17), (x + 7, y + 13)], w=2, seed=6, amp=.1)
    elif mouth == "chew": ell(d, x, y + 15, 6, 3, K, w=0)
    elif mouth == "yawn": ell(d, x, y + 16, 7, 9, K, w=0, seed=19)

def _arm(d, pts, seed):
    line(d, pts, w=LW + 1, seed=seed); x, y = pts[-1]; ell(d, x, y, 6, 6, WH, w=2, seed=seed + 1)

def person(name=None, pose="front", x=180, y=300, shirt=YEL, badge=True, number=None, tilt=0, **face):
    """Stick-ish doodle person. pose: front|sit|stand|hold|armsup|walk|point|fist.
    Head centre (x,y); legs end near y+170. face kwargs go to head().
    Returns the image; saves it when name is given."""
    im, d = canvas(); ny = y + 27
    if pose != "sit":
        poly(d, [(x - 24, ny + 76), (x + 24, ny + 76), (x + 22, ny + 136), (x + 5, ny + 136), (x, ny + 96), (x - 5, ny + 136), (x - 22, ny + 136)], GRY, seed=30)
        poly(d, [(x - 25, ny + 134), (x - 4, ny + 134), (x - 4, ny + 142), (x - 27, ny + 142)], K, w=0); poly(d, [(x + 4, ny + 134), (x + 25, ny + 134), (x + 27, ny + 142), (x + 4, ny + 142)], K, w=0)
    poly(d, [(x - 20, ny), (x + 20, ny), (x + 27, ny + 78), (x - 27, ny + 78)], shirt, seed=20)
    if number: text(d, (x, ny + 38), str(number), 22, fill=WH)
    if badge:
        line(d, [(x - 10, ny + 1), (x, ny + 30), (x + 10, ny + 1)], w=2, c=BLU, seed=23, amp=.2)
        rect(d, x - 7, ny + 30, x + 7, ny + 46, WH, w=2, seed=24); d.rectangle([x - 6, ny + 31, x + 6, ny + 35], fill=BLU)
    hc, hd = canvas(); head(hd, x, y, **face)
    if tilt:
        hc = hc.rotate(tilt, center=(x, y + 28), resample=Image.NEAREST)
        hc = hc.transform(hc.size, Image.AFFINE, (1, 0, 0, 0, 1, -14), resample=Image.NEAREST)
    im.alpha_composite(hc); d = ImageDraw.Draw(im)
    A = {"front": [[(x - 20, ny + 12), (x - 38, ny + 46), (x - 20, ny + 70)], [(x + 20, ny + 12), (x + 38, ny + 46), (x + 20, ny + 70)]],
         "stand": [[(x - 20, ny + 12), (x - 36, ny + 44), (x - 38, ny + 74)], [(x + 20, ny + 12), (x + 36, ny + 44), (x + 38, ny + 74)]],
         "sit": [[(x - 20, ny + 12), (x - 34, ny + 50), (x - 16, ny + 72)], [(x + 20, ny + 12), (x + 34, ny + 50), (x + 18, ny + 72)]],
         "hold": [[(x - 20, ny + 12), (x - 30, ny + 40), (x - 12, ny + 52)], [(x + 20, ny + 12), (x + 30, ny + 40), (x + 12, ny + 52)]],
         "armsup": [[(x - 20, ny + 12), (x - 42, ny - 14), (x - 46, ny - 44)], [(x + 20, ny + 12), (x + 42, ny - 14), (x + 46, ny - 44)]],
         "walk": [[(x - 20, ny + 12), (x - 30, ny + 44), (x - 20, ny + 74)], [(x + 20, ny + 12), (x + 40, ny + 40), (x + 50, ny + 66)]],
         "point": [[(x - 20, ny + 12), (x - 50, ny - 4), (x - 78, ny - 16)], [(x + 20, ny + 12), (x + 36, ny + 44), (x + 38, ny + 74)]],
         "fist": [[(x - 20, ny + 12), (x - 34, ny + 50), (x - 16, ny + 72)], [(x + 20, ny + 12), (x + 42, ny - 12), (x + 46, ny - 48)]]}[pose]
    for k, pts in enumerate(A): _arm(d, pts, 41 + k * 4)
    if name: save(im, name)
    return im

def portrait(src_img, size=84):
    """Crop a person's head for photos / ID cards. Only for a person drawn at the default x=180, y=300."""
    return src_img.crop((130, 250, 230, 350)).resize((size, size), Image.NEAREST)
