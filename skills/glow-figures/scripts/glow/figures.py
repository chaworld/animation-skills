"""The cast. Two bodies: "blob" (one soft shape that floats, for a thing, an idea, a machine) and "person" (head, body, legs).
Both are drawn around their feet; a state is a plain dict filled by motion.py."""
import math

import skia

from .draw import (ORANGE, PINK, RED, TAU, WARM, brush, bump, clamp, curve, group, halo, here, hot, lerp, linear, oval, poly, radial, rgb, rounded,
                   skin, tube, union, white)

SHAPES = ("gumdrop", "egg", "block", "ghost")
TOPS = ("antenna", "leaf", "ears", "tuft", "flame", "none")
HAIR = ("tuft", "short", "bob", "bun", "long", "curly", "cap", "none")
EYES = ("dot", "happy", "closed", "sad", "ok", "x", "squeeze", "wide", "flat")

# hand positions seen from the feet: (left hand, right hand, how far the elbows bend). "@" words move with time, see hands().
POSES = {
    #             blob                                  person
    "stand":   (((-128, -96), (128, -96), 26),       ((-104, -92), (104, -92), 20)),
    "cheer":   (((-168, -330), (168, -330), 26),     ((-150, -350), (150, -350), 20)),
    "wave":    (((-128, -96), (176, -330), 26),      ((-104, -92), (150, -366), 20)),
    "point-right": (((-128, -96), (214, -236), 14),  ((-104, -92), (196, -236), 12)),
    "point-left":  (((-214, -236), (128, -96), 14),  ((-196, -236), (104, -92), 12)),
    "point-up":    (((-128, -96), (150, -372), 20),  ((-104, -92), (128, -392), 16)),
    "reach-right": (((-128, -96), (230, -330), 16),  ((-104, -92), (196, -372), 30)),
    "reach-left":  (((-230, -330), (128, -96), 16),  ((-196, -372), (104, -92), 30)),
    "think":   (((-128, -96), (66, -150), 40),       ((-104, -92), (46, -206), 46)),
    "hug":     (((-34, -110), (34, -110), 40),       ((-26, -128), (26, -128), 34)),
    "face":    (((-86, -190), (86, -190), 48),       ((-70, -262), (70, -262), 60)),
    "hips":    (((-96, -120), (96, -120), 64),       ((-74, -118), (74, -118), 58)),
    "shrug":   (((-190, -196), (190, -196), 40),     ((-160, -204), (160, -204), 40)),
    "offer":   (((-60, -120), (206, -190), 26),      ((-40, -140), (186, -204), 22)),
    "carry":   (((-84, -150), (84, -150), 40),       ((-70, -160), (70, -160), 40)),
    "type":    (((-60, -120), (60, -120), 40),       ((-46, -150), (46, -150), 40)),
    "hold":    (((-128, -96), (150, -170), 26),      ((-104, -92), (136, -190), 24)),
    "aim":     (((-128, -96), (168, -236), 20),      ((-104, -92), (150, -258), 20)),
    "aim-left": (((-168, -236), (128, -96), 20),     ((-150, -258), (104, -92), 20)),
}


def hands(kind, pose, t, loud=0.0):
    """where the hands are in this pose, with the small movement that keeps it alive"""
    if isinstance(pose, (list, tuple)):                          # own numbers: [[x, up], [x, up]]
        (lx, ly), (rx, ry) = pose
        return (lx, -ly), (rx, -ry), 24
    left, right, bend = POSES[pose][0 if kind == "blob" else 1]
    w = math.sin(t * 16)
    if pose == "cheer":
        left, right = (left[0], left[1] + w * 15), (right[0], right[1] - w * 15)
    elif pose == "wave":
        right = (right[0] + math.sin(t * 13) * 24, right[1] + abs(math.sin(t * 13)) * 10)
    elif pose == "type":
        left, right = (left[0], left[1] + math.sin(t * 31) * 9), (right[0], right[1] - math.sin(t * 31) * 9)
    elif pose == "hug":
        left, right = (left[0] + math.sin(t * 6) * 4, left[1]), (right[0] + math.sin(t * 6 + 1) * 4, right[1])
    elif pose in ("point-right", "point-up", "offer", "aim", "hold"):
        right = (right[0], right[1] + math.sin(t * 2.6) * 5 - loud * 10)
    elif pose in ("point-left", "aim-left"):
        left = (left[0], left[1] + math.sin(t * 2.6) * 5 - loud * 10)
    return left, right, bend


def noodle(sx, sy, hx, hy, w, bend, thumb):
    """soft arm from shoulder to hand; bend pushes the elbow outwards"""
    if hy < sy - 20:
        bend = -bend * 1.15
    dx, dy = hx - sx, hy - sy
    n = math.hypot(dx, dy) or 1
    cx, cy = (sx + hx) / 2 - dy / n * bend, (sy + hy) / 2 + dx / n * bend
    vx, vy = hx - cx, hy - cy
    m = math.hypot(vx, vy) or 1
    vx, vy = vx / m, vy / m
    return union(tube(curve((sx, sy), (cx, cy, hx, hy)), w), oval(hx + vx * 4, hy + vy * 4, w * 0.56),
                 oval(hx - vy * thumb * w * 0.52 + vx * 2, hy + vx * thumb * w * 0.52 + vy * 2, w * 0.24))


def arm(c, path, sx, sy, lum, anchor, mesh, rim, tint):
    """the shoulder end fades into the body instead of ending in a round stump"""
    c.saveLayer(path.getBounds().makeOutset(60, 60), None)
    skin(c, path, lum, anchor, mesh, rim, tint)
    q = brush(shader=radial(sx, sy, 58, [rgb((0, 0, 0), 0), rgb((0, 0, 0), 0.25), rgb((0, 0, 0), 1)], [0, 0.35, 1]))
    q.setBlendMode(skia.BlendMode.kDstIn)
    c.drawPaint(q)
    c.restore()


def eye(c, kind, side, x, y, w, h, col, opened=1.0):
    if kind == "ok":
        c.drawPath(poly((x - w, y + h * 0.02), (x - w * 0.15, y + h * 0.42), (x + w * 1.35, y - h * 0.48), close=False), brush(col, line=w * 0.62))
    elif kind == "happy":
        c.drawPath(curve((x - w * 0.85, y + h * 0.18), (x, y - h * 0.62, x + w * 0.85, y + h * 0.18)), brush(col, line=w * 0.52))
    elif kind == "closed":
        c.drawPath(curve((x - w * 0.8, y + h * 0.05), (x, y + h * 0.42, x + w * 0.8, y + h * 0.05)), brush(col, line=w * 0.5))
    elif kind == "sad":
        c.drawPath(rounded(x - w / 2, y - h * 0.36 * opened, w, h * 0.72 * opened, w / 2), brush(col))
        c.drawPath(poly((x - w * 1.0, y - h * (0.44 if side < 0 else 0.70)), (x + w * 1.0, y - h * (0.70 if side < 0 else 0.44)), close=False), brush(col, line=w * 0.34))
    elif kind == "x":
        for s in (-1, 1):
            c.drawPath(poly((x - w * 0.8, y - h * 0.3 * s), (x + w * 0.8, y + h * 0.3 * s), close=False), brush(col, line=w * 0.5))
    elif kind == "squeeze":
        s = -side
        c.drawPath(poly((x - s * w * 0.7, y - h * 0.34), (x + s * w * 0.6, y), (x - s * w * 0.7, y + h * 0.34), close=False), brush(col, line=w * 0.5))
    elif kind == "flat":
        c.drawPath(poly((x - w * 0.8, y), (x + w * 0.8, y), close=False), brush(col, line=w * 0.5))
    else:
        k = 1.25 if kind == "wide" else 1
        hh = max(h * 0.10, h * opened) * k
        c.drawPath(rounded(x - w * k / 2, y - hh / 2, w * k, hh, min(w * k, hh) / 2), brush(col))


def blink(t, seed=0.0):
    return 1 - 0.95 * bump((t + seed * 1.7) % 3.1, 0, 0.17)


# ---------- blob
def blob_body(shape):
    if shape == "egg":
        return oval(0, -166, 128, 166)
    if shape == "block":
        return rounded(-128, -318, 256, 318, 54)
    if shape == "ghost":
        return curve((-122, -10), (-132, -160, -124, -338, 0, -338), (124, -338, 132, -160, 122, -10), (104, 22, 82, -4), (62, -26, 40, -4),
                     (20, 18, 0, -4), (-20, -26, -40, -4), (-62, 18, -82, -4), (-104, -26, -122, -10), close=True)
    return curve((-118, -26), (-140, -150, -128, -338, 0, -338), (128, -338, 140, -150, 118, -26), (112, 8, -112, 8, -118, -26), close=True)


def blob_top(c, cast, a, lum, anchor):
    top, lag, head = cast.get("top", "antenna"), a["lag"], -318 if cast.get("shape") == "block" else -334
    if top == "antenna":
        glow = clamp(a["power"] * (0.8 + 0.6 * a["loud"]), 0, 1.4)
        x, y = lag * 46, head - 84 + abs(lag) * 9
        c.drawPath(curve((0, head + 6), (lag * 6, head - 38, x, y)), brush(white(0.25 + 0.7 * lum), line=9))
        c.drawCircle(x, y, 34, brush(rgb(RED, 0.55 * glow), blur=26))
        c.drawCircle(x, y, 21, brush(shader=linear(x - 20, y - 20, x + 20, y + 20, [
            rgb(tuple(lerp(60, k, clamp(glow)) for k in ORANGE)), rgb(tuple(lerp(45, k, clamp(glow)) for k in PINK))])))
        c.drawCircle(x - 6, y - 7, 5.5, brush(white(1, 0.75 * clamp(glow))))
    elif top == "leaf":                                          # droops when lum is low
        droop = clamp(1 - lum) * 38
        with group(c, 0, head + 6, lag * 16):
            c.drawPath(curve((0, 0), (2, -30, 0, -48)), brush(white(0.3 + 0.6 * lum), line=9))
            for s in (-1, 1):
                with group(c, 0, -44, s * (34 + droop)):
                    skin(c, curve((0, 0), (-34, -34, -18, -84, 0, -104), (18, -84, 34, -34, 0, 0), close=True), lum * 0.95, anchor, 0.35, 12)
                    c.drawPath(poly((0, -10), (0, -78), close=False), brush(rgb((0, 0, 0), 0.35), line=3))
    elif top == "ears":
        for s in (-1, 1):
            with group(c, s * 70, head + 44, s * 14 + lag * 6):
                skin(c, curve((-40, 10), (-34, -60, 0, -84), (34, -60, 40, 10), close=True), lum, anchor, 0.45, 18)
    elif top == "tuft":
        for i, s in enumerate((-1, 0, 1)):
            with group(c, s * 16, head + 8, s * 24 + lag * (18 + 6 * i)):
                skin(c, curve((-13, 0), (-10, -44, 4, -70), (14, -40, 13, 0), close=True), lum, anchor, 0.35, 9)
    elif top == "flame":
        k = clamp(a["power"], 0, 1.4) * (1 + 0.10 * math.sin(a["t"] * 17) + 0.07 * math.sin(a["t"] * 29))
        if k > 0.02:
            p = curve((0, 12), (-48, 2, -40, -58, lag * 20, -112), (18, -70, 50, -40, 0, 12), close=True)
            with group(c, 0, head + 4, 0, (0.6 + 0.4 * k, k)):
                c.drawPath(p, brush(rgb(RED, 0.8), blur=28))
                c.drawPath(p, brush(shader=linear(0, -110, 0, 10, [rgb(ORANGE), rgb(RED), rgb(PINK)])))


def blob(c, cast, a):
    lum, sq, tint = a["lum"], a["sq"], WARM
    with group(c, a["x"], -a["up"] - 24 + math.sin(a["t"] * 2.3) * 6, a["lean"], (a["scale"] / math.sqrt(sq), a["scale"] * sq)):
        at = here(c)
        body = blob_body(cast.get("shape", "gumdrop"))
        (lx, ly), (rx, ry), bend = a["hands"]
        la, ra = noodle(-98, -176, lx, ly, 42, bend, 1), noodle(98, -176, rx, ry, 42, -bend, -1)
        halo(c, union(body, la, ra), lum, tint)
        blob_top(c, cast, a, lum, at)
        skin(c, body, lum, at, 0.52, 30, tint, cut=False)
        if a["face"] > 0:
            c.save()
            c.clipPath(body, skia.ClipOp.kIntersect, True)
            c.drawCircle(0, -214, 190, brush(shader=radial(20, -220, 190, [rgb((255, 244, 222), 0.95 * a["face"]), rgb((255, 214, 170), 0.5 * a["face"]), rgb((255, 190, 140), 0)])))
            c.restore()
        fx, fy = a["look"][0] * 34, -214 + a["look"][1] * 20
        dark = rgb((22, 10, 8)) if lum > 0.4 else rgb((8, 7, 7))
        for q in (-1, 1):
            eye(c, a["eyes"], q, fx + q * 44 * (1 - abs(a["look"][0]) * 0.12), fy, 27, 58, dark, a["open"])
        if a["loud"] > 0.05 and cast.get("mouth"):
            c.drawPath(oval(fx, fy + 56, 15, 4 + 15 * a["loud"]), brush(dark))
        if cast.get("label"):
            from .words import text
            text(c, cast["label"], 0, -92, 58 if len(cast["label"]) < 3 else 44, dark, face="round")
        a["item"](c, "under")
        for p, x, y in ((la, -98, -176), (ra, 98, -176)):
            arm(c, p, x, y, lum * 1.02, at, 0.30, 17, tint)
        a["item"](c, "over")


# ---------- person
def hair(kind, x, y, lag, t):
    """added to the outline of the head (so it is part of the same soft shape)"""
    sway = lag * 16 + math.sin(t * 2.7) * 3
    if kind == "tuft":
        return [curve((x - 30, y - 82), (x - 20, y - 128, x + 18 + sway, y - 140, x + 44 + sway * 1.6, y - 120 + abs(sway) * 0.3),
                      (x + 22 + sway, y - 118, x + 12, y - 104, x + 16, y - 84), close=True),
                curve((x - 4, y - 86), (x + 14, y - 116, x + 44, y - 118 + sway * 0.4, x + 66, y - 96 + sway * 0.4),
                      (x + 46, y - 98, x + 38, y - 88, x + 36, y - 76), close=True)]
    if kind == "bun":
        return [oval(x + sway * 0.6, y - 112, 38, 34)]
    if kind == "curly":
        return [oval(x + 74 * math.cos(math.radians(d)) + sway * 0.4, y - 26 + 80 * math.sin(math.radians(d)), 34) for d in range(-170, -5, 27)]
    if kind == "bob":
        return [curve((x - 104, y + 62), (x - 128, y - 40, x - 84, y - 118, x, y - 116), (x + 84, y - 118, x + 128, y - 40, x + 104, y + 62),
                      (x + 88, y + 82, x + 74, y + 58), (x, y - 20), (x - 74, y + 58), (x - 88, y + 82, x - 104, y + 62), close=True)]
    if kind == "long":
        return [curve((x - 98, y + 138), (x - 136, y - 40, x - 84, y - 118, x, y - 116), (x + 84, y - 118, x + 136, y - 40, x + 98 + sway, y + 138),
                      (x + 72, y + 146, x + 66, y + 80), (x, y - 20), (x - 66, y + 80), (x - 72, y + 146, x - 98, y + 138), close=True)]
    return []


def fringe(c, kind, x, y, lum, anchor):
    """hair drawn over the face, a little darker than the skin"""
    if kind in ("bob", "long", "bun", "short"):
        p = curve((x - 92, y - 18), (x - 84, y - 100, x, y - 98), (x + 84, y - 100, x + 92, y - 18), (x + 60, y - 34, x + 34, y - 60),
                  (x - 20, y - 30, x - 92, y - 18), close=True)
        skin(c, p, lum * 0.55, anchor, 0.5, 10)
    elif kind == "cap":
        skin(c, curve((x - 96, y - 24), (x - 92, y - 112, x, y - 110), (x + 92, y - 112, x + 96, y - 24), close=True), lum * 0.6, anchor, 0.5, 12)
        skin(c, rounded(x - 10, y - 38, 138, 22, 11), lum * 0.75, anchor, 0.4, 8)


def person(c, cast, a):
    lum, sq, t, tint, style = a["lum"], a["sq"], a["t"], WARM, cast.get("hair", "tuft")
    with group(c, a["x"], -a["up"], a["lean"], (a["scale"] / math.sqrt(sq), a["scale"] * sq)):
        at, breath, look, legs = here(c), math.sin(t * 1.9) * 2.5, a["look"], []
        w = a["walk"] * TAU
        for q in (-1, 1):
            dx, dy = (math.sin(w) * 34 * -q * a["stride"], -max(0, -q * math.cos(w)) * 20 * a["stride"])
            legs.append(union(tube(poly((q * 34, -100), (q * 36 + dx, -20 + dy), close=False), 40), rounded(q * 36 + dx - 26 + q * 5, -26 + dy, 58, 26, 12)))
        if cast.get("dress"):
            body = curve((-54, -232 + breath), (-84, -200, -96, -110, -104, -66), (0, -50, 104, -66), (96, -110, 84, -200, 54, -232 + breath), close=True)
        else:
            body = curve((-58, -232 + breath), (-92, -226, -88, -150, -84, -86), (-82, -70, -64, -70), (64, -70), (82, -70, 84, -86),
                         (88, -150, 92, -226, 58, -232 + breath), close=True)
        hx, hy = look[0] * 9, -318 + breath + look[1] * 5
        head = union(oval(hx, hy, 97, 92), *hair(style, hx, hy, a["lag"], t))
        (lx, ly), (rx, ry), bend = a["hands"]
        la, ra = noodle(-66, -204, lx, ly, 38, bend, 1), noodle(66, -204, rx, ry, 38, -bend, -1)
        halo(c, union(body, head, la, ra, *legs), lum, tint)
        for g in legs:
            skin(c, g, lum * 0.85, at, 0.5, 14, tint, cut=False)
        behind = style in ("bob", "long")
        if behind:
            skin(c, head, lum * 0.62, at, 0.5, 18, tint)
        skin(c, body, lum * 0.95, at, 0.55, 20, tint)
        if cast.get("label"):
            from .words import text
            text(c, cast["label"], 0, -132, 50, rgb((10, 8, 8), 0.9), face="round")
        skin(c, oval(hx, hy, 90, 88) if behind else head, lum, at, 0.48, 24, tint)
        if a["face"] > 0:                                        # somebody shines a torch at this face
            c.save()
            c.clipPath(head, skia.ClipOp.kIntersect, True)
            c.drawCircle(hx, hy, 150, brush(shader=radial(hx + 20, hy, 150, [
                rgb((255, 244, 222), 0.95 * a["face"]), rgb((255, 214, 170), 0.55 * a["face"]), rgb((255, 190, 140), 0)])))
            c.restore()
        fringe(c, style, hx, hy, lum, at)
        fx, fy, sh, dark, specs = hx + look[0] * 30, hy + 8 + look[1] * 16, 1 - abs(look[0]) * 0.1, rgb((8, 7, 7)), cast.get("glasses", False)
        rim = white(min(1, 0.42 + 0.55 * lum + a["glint"]))
        for q in (-1, 1):
            ex = fx + q * 39 * sh
            if specs:
                c.drawCircle(ex, fy, 31, brush(white(1, 0.05 + 0.06 * lum)))
            eye(c, a["eyes"], q, ex + look[0] * 6, fy + look[1] * 6, 17, 31 if specs else 36, dark, a["open"])
            if specs:
                c.drawCircle(ex, fy, 31, brush(rim, line=6.5))
                if a["glint"] > 0:
                    c.save()
                    c.clipPath(oval(ex, fy, 28), skia.ClipOp.kIntersect, True)
                    c.drawPath(poly((ex - 34, fy + 16), (ex + 6, fy - 34), (ex + 26, fy - 34), (ex - 14, fy + 30)), brush(white(1, 0.7 * a["glint"])))
                    c.restore()
            by = fy - (47 if specs else 36) - a["brow"][0] * 12
            c.drawPath(poly((ex - 15, by + q * a["brow"][1] * 8), (ex + 15, by - q * a["brow"][1] * 8), close=False), brush(rgb((8, 7, 7), 0.9), line=8))
        if specs:
            c.drawPath(poly((fx - 8 * sh, fy - 2), (fx + 8 * sh, fy - 2), close=False), brush(rim, line=6))
        if a["loud"] > 0.05 and cast.get("mouth", True):
            c.drawPath(oval(fx, fy + 48, 13, 4 + 13 * a["loud"]), brush(dark))
        a["item"](c, "under")
        for p, x, y in ((la, -66, -204), (ra, 66, -204)):
            arm(c, p, x, y, lum * 1.05, at, 0.38, 14, tint)
        a["item"](c, "over")


def torch(c, x, y, angle, on):
    """angle 0 points right. Returns nothing; the beam itself is drawn later, over the picture"""
    with group(c, x + 16 * math.cos(math.radians(angle)), y + 16 * math.sin(math.radians(angle)), angle):
        at = here(c)
        skin(c, rounded(-52, -15, 84, 30, 9), 0.34, at, 0.3, 8)
        skin(c, poly((28, -15), (52, -27), (74, -27), (74, 27), (52, 27), (28, 15)), 0.5, at, 0.25, 8)
        c.drawPath(rounded(-22, -19, 20, 8, 4), brush(shader=hot(-22, 0)))
        c.drawPath(rounded(68, -27, 9, 54, 4), brush(rgb((255, 240, 214), 0.25 + 0.75 * on)))
        if on > 0:
            c.drawCircle(76, 0, 40, brush(rgb((255, 236, 205), 0.8 * on), blur=20, plus=True))


def sweat(c, x, y, s, a):
    p = curve((x, y - 26 * s), (x + 20 * s, y, x + 18 * s, y + 20 * s, x, y + 20 * s), (x - 18 * s, y + 20 * s, x - 20 * s, y, x, y - 26 * s), close=True)
    c.drawPath(p, brush(white(1, 0.5 * a), blur=8))
    c.drawPath(p, brush(white(0.95, a)))


def height(cast):
    """top of the head and what is on it, for the layout check"""
    return 425 if cast["kind"] == "person" else {"none": 340, "ears": 385, "tuft": 400}.get(cast.get("top", "antenna"), 440)
