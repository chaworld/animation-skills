"""People for the 3D shots. A person is a body (proportions) plus a look (hair, clothes, colours); a pose is a dict of points and angles in the person's own
space: metres, the feet at 0, forward is -y, their left hand is at +x. Everything soft is melted together again for every frame, so no joint ever shows."""
import math

import numpy as np

from .blender import FACE, mat
from .shapes import Body, T, V, eul, frame, ik, lathe, lerp, norm, rot, smooth
from .strokes import INK, line, poly, rgb

BODIES = {
    "woman": dict(leg=(0.385, 0.385), arm=(0.25, 0.235), shoulder=0.150, hip=0.085, chest=(0.140, 0.092, 0.16), waist=(0.118, 0.082, 0.13), hips=(0.142, 0.100, 0.105),
                  torso=0.44, sleeve=(0.052, 0.050, 0.050), thigh=(0.080, 0.062, 0.056), head=1.14, hand=1.0, foot=1.0, neck=(0.060, 0.044, 0.036), eye=(0.0165, 0.0150, 0.0345), brow=0.8),
    "man": dict(leg=(0.43, 0.42), arm=(0.285, 0.265), shoulder=0.185, hip=0.092, chest=(0.168, 0.108, 0.18), waist=(0.142, 0.098, 0.15), hips=(0.150, 0.108, 0.11),
                torso=0.50, sleeve=(0.060, 0.056, 0.054), thigh=(0.088, 0.068, 0.061), head=1.15, hand=1.16, foot=1.15, neck=(0.072, 0.054, 0.045), eye=(0.0150, 0.0125, 0.0345), brow=1.3),
    "giant": dict(leg=(0.46, 0.45), arm=(0.33, 0.30), shoulder=0.265, hip=0.13, chest=(0.285, 0.20, 0.25), waist=(0.305, 0.265, 0.235), hips=(0.255, 0.205, 0.16),
                  torso=0.60, sleeve=(0.098, 0.092, 0.09), thigh=(0.135, 0.10, 0.095), head=1.18, hand=1.42, foot=1.38, neck=(0.11, 0.085, 0.085), eye=(0.0115, 0.0115, 0.034), brow=1.9, dots=True),
    "elder": dict(leg=(0.27, 0.27), arm=(0.19, 0.18), shoulder=0.125, hip=0.085, chest=(0.125, 0.09, 0.125), waist=(0.125, 0.10, 0.11), hips=(0.14, 0.115, 0.10),
                  torso=0.32, sleeve=(0.052, 0.050, 0.050), thigh=(0.080, 0.062, 0.056), head=1.14, hand=0.88, foot=0.86, neck=(0.060, 0.044, 0.036), eye=(0.013, 0.012, 0.034), brow=0.8, strands=False),
    "child": dict(leg=(0.24, 0.24), arm=(0.165, 0.155), shoulder=0.105, hip=0.064, chest=(0.105, 0.080, 0.115), waist=(0.102, 0.080, 0.10), hips=(0.108, 0.086, 0.085),
                  torso=0.29, sleeve=(0.042, 0.040, 0.039), thigh=(0.061, 0.049, 0.044), head=1.08, hand=0.76, foot=0.78, neck=(0.046, 0.034, 0.029), eye=(0.0180, 0.0170, 0.0350), brow=0.7),
}
LOOK = dict(skin="#eec7a6", hair="bun", hair_colour="#3b2c29", shine="#6b534a", top="#f0e6d2", sleeves="long", over=None, pants="#5f665b", shorts=False, skirt=None,
            apron=None, glasses=False, freckles=False, beard=False, hat=None, strands=True, socks=None, shoes="#5a463c")
HAIR = ("bun", "ponytail", "bob", "long", "short", "none")
MOUTHS = ("flat", "smile", "wobbly", "o", "talk")
RED = "#7a3b36"


def cast(body="woman", **look):
    """who somebody is: cast("man", hair="short", top="#6f9391", glasses=True). Words: see LOOK; body: woman man giant elder child"""
    wrong = [k for k in look if k not in LOOK and k not in BODIES["woman"]]
    if body not in BODIES or wrong:
        raise SystemExit(f"cast({body!r}): I know the bodies {', '.join(BODIES)} and the words {', '.join(LOOK)}" + (f", not {', '.join(wrong)}" if wrong else ""))
    s = {**LOOK, "dots": False, **BODIES[body], **look}
    if s["hair"] not in HAIR:
        raise SystemExit(f"hair {s['hair']!r}: I know {', '.join(HAIR)}")
    return s


def grip(fingers, palm):
    """how a hand is held: where the fingers point and where the palm looks, as directions in the person's own space"""
    z, p = norm(fingers), norm(palm)
    x = norm(np.cross(-p, z))
    return np.stack([x, np.cross(z, x), z], 1)


def stand(s, **k):
    """at rest, arms down. Change anything: stand(MEI, head=(20, 0, 0), right=(-.1, -.4, 1.2), grip_r=grip((0, 0, 1), (1, 0, 0)))"""
    up = s["leg"][0] + s["leg"][1] + 0.063
    x = s["shoulder"] + 0.06
    p = dict(
        pelvis=V(0, 0, up), lean=0, side=0, twist=0,                       # lean > 0 forward, side > 0 to their left, twist of the shoulders
        head=(0, 0, 0), neck=0,                                            # head: nod (> 0 down), tilt, turn (> 0 to their left), degrees
        left=V(x, -0.03, up - 0.02), right=V(-x, -0.03, up - 0.02), grip_l=None, grip_r=None, curl_l=0.35, curl_r=0.35, thumb=0.5,  # wrists; curl 0 flat, 1 fist
        elbows=(V(0.5, 0.8, -0.3), V(-0.5, 0.8, -0.3)), knees=(V(0.12, -1, 0), V(-0.12, -1, 0)),                                    # the way they point
        foot_l=V(s["hip"], 0, 0), foot_r=V(-s["hip"], 0, 0), toe_l=0, toe_r=0, out_l=8, out_r=-8,                                   # toe > 0: tip down
        shrug=(0, 0), eye=0.55, look=(0, 0), brow=0, sad=0, mouth="flat", open=0.5, blush=0, strand=0)
    wrong = [w for w in k if w not in p]
    if wrong:
        raise SystemExit(f"pose: I do not know {', '.join(wrong)}; I know {', '.join(p)}")
    p.update({a: V(*b) if a in ("left", "right", "foot_l", "foot_r", "pelvis") else b for a, b in k.items()})
    return p


def walk(s, step, stride=0.44, **k):
    """step counts walking cycles (two steps each); move the person forward by stride / 0.6 metres per cycle and the feet do not slide"""
    size = (s["leg"][0] + s["leg"][1]) / 0.77
    stride *= size

    def foot(q, x):
        q %= 1
        if q < 0.6:
            u = q / 0.6
            return V(x, -stride / 2 + stride * u, 0), 0 if u > 0.12 else -14 * (1 - u / 0.12)
        u = (q - 0.6) / 0.4
        e = u * u * (3 - 2 * u)
        return V(x, stride / 2 - stride * e, 0.075 * size * math.sin(math.pi * u)), 28 - 32 * u if u < 0.5 else 12 - 52 * (u - 0.5)

    (l, tl), (r, tr), c, w = foot(step, s["hip"] * 0.88), foot(step + 0.5, -s["hip"] * 0.88), math.cos(2 * math.pi * step), math.sin(2 * math.pi * step)
    p = stand(s, foot_l=l, foot_r=r, toe_l=tl, toe_r=tr, twist=5 * c)
    p["pelvis"] = V(0.012 * w, 0, s["leg"][0] + s["leg"][1] + 0.045 + 0.013 * math.cos(4 * math.pi * step))
    swing = 0.16 * size * c                                      # the arm swings with the opposite leg
    p["left"], p["right"] = p["left"] + V(0, swing, 0.05 * abs(c)), p["right"] + V(0, -swing, 0.05 * abs(c))
    p.update({a: V(*b) if a in ("left", "right") else b for a, b in k.items()})
    return p


def sit(s, height=0.44, **k):
    """on a chair whose seat is `height` above the floor, hands on the knees"""
    thigh, shin = s["leg"]
    y = -thigh * 0.95
    p = stand(s, pelvis=(0, 0, height + s["hips"][2] * 0.75), lean=4, foot_l=(s["hip"] * 1.1, y + 0.03, max(0, height - shin - 0.10)), foot_r=(-s["hip"] * 1.1, y + 0.03, max(0, height - shin - 0.10)))
    for a, x in (("left", 1), ("right", -1)):
        p[a] = V(x * s["hip"] * 1.15, y * 0.72, height + s["thigh"][1] * 2 + 0.035)
    p["grip_l"] = p["grip_r"] = grip((0, -1, -0.15), (0, 0, -1))
    p.update({a: V(*b) if a in ("left", "right", "foot_l", "foot_r", "pelvis") else b for a, b in k.items()})
    return p


def fold(a, b, ra, rb, where, seed, num=2, w=0.42):
    """creases around a limb"""
    rng, out = np.random.default_rng(seed), []
    for u in where:
        for _ in range(num):
            t0, t = rng.uniform(0, 6.28), np.linspace(0, 1, 9)
            th, uu = t0 + rng.uniform(0.6, 1.3) * t, np.clip(u + rng.uniform(-0.05, 0.05) + rng.uniform(-0.14, 0.14) * (t - 0.5), 0, 1)
            r = ra + (rb - ra) * uu + 0.0015
            out.append((a + (frame(b - a, (0.3, 0.9, 0.1)) @ np.stack([r * np.cos(th), r * np.sin(th), uu * np.linalg.norm(b - a)])).T, w))
    return out


def hand(b, w, r, curl, side, s=1.0, thumb=0.5, spread=0.12, back=None):
    f, c, side = lambda *q: w + r @ (V(*q) * s), np.broadcast_to(np.asarray(curl, float), (4,)), -side
    b.cap(w + (back if back is not None else r[:, 2] * -1) * 0.03 * s, f(0, 0, 0.02), 0.021 * s, 0.024 * s, k=0.02 * s).ell(f(0, 0, 0.048), V(0.040, 0.0165, 0.047) * s, r, k=0.02 * s)
    for i, (x, long) in enumerate(((-0.0285, 0.056), (-0.0095, 0.066), (0.0095, 0.070), (0.0285, 0.064))):
        x *= side
        p, d, a = V(x, 0.001, 0.082), V(math.sin(spread * x / 0.03), 0, 1), 0
        for j, q in enumerate((0.44, 0.32, 0.26)):
            a += c[i] * (75 if j == 0 else 88)
            n = p + norm(rot((1, 0, 0), a) @ d) * long * q * 1.05
            b.cap(f(*p), f(*n), (0.0103 - 0.0007 * j) * s, (0.0098 - 0.0009 * j) * s, k=0.005 * s)
            p = n
    p = V(0.030 * side, -0.004, 0.020)
    q = p + norm(V(0.75 * side, -0.35 - thumb * 0.5, 0.75)) * 0.036
    b.cap(f(*p), f(*q), 0.0135 * s, 0.0115 * s, k=0.014 * s)
    b.cap(f(*q), f(*(q + norm(V((0.45 - thumb * 0.8) * side, -0.35 - thumb * 0.4, 0.95)) * 0.031)), 0.0112 * s, 0.0092 * s, k=0.006 * s)


def person(dyn, name, s, p, pos=(0, 0, 0), m=np.eye(3), oid=600, parts="all"):
    """builds one person for this frame; returns the strokes on them and where head and hands are (world space).
    parts: "all", or some of torso legs feet hands head, for shots that see only a piece of somebody"""
    world, marks, big = lambda v: np.asarray(v, float) @ m.T + V(*pos), [], s["head"]
    draw = lambda pts, w=0.5, **k: marks.append(line(world(pts), w, **k))
    fill = lambda pts, c, w=0, tol=0.02: marks.append(poly(world(pts), c, tol, w))
    want, tl, ch, th, rs = lambda q: parts == "all" or q in parts, s["torso"], s["chest"], s["thigh"], s["sleeve"]
    fine, wide = 0.011, s["shoulder"] > 0.22
    pel, nod = p["pelvis"], eul(*p["head"])
    low, up = eul(p["lean"] * 0.45, p["side"] * 0.45, p["twist"] * 0.45), eul(p["lean"], p["side"], p["twist"])
    mid = pel + V(0, 0, 0.10 * tl / 0.44) + low @ V(0, 0, tl * 0.30)
    chest = mid + up @ V(0, 0, tl * 0.26)
    neck = chest + up @ V(0, 0.012, tl * 0.40)
    head = neck + up @ V(0, p["neck"] - 0.010, 0.026 * tl / 0.44) + nod @ V(0, -0.014, 0.080) * big
    sh = [chest + up @ V(x * s["shoulder"], 0, tl * 0.19 + r) for x, r in zip((1, -1), p["shrug"])]
    arm = [ik(a, p[k], *s["arm"], e) for a, k, e in zip(sh, ("left", "right"), p["elbows"])]
    hip = [pel + V(x * s["hip"], 0, -0.03) for x in (1, -1)]
    leg = [ik(a, p[k] + V(0, 0.02, 0.075), *s["leg"], e) for a, k, e in zip(hip, ("foot_l", "foot_r"), p["knees"])]

    def put(part, body, h, colour, n, idx=0):
        v, f = body.mesh(h)
        dyn.put(name + part, world(v), f, mat(colour, idx=idx), True, oid + n)

    def trunk(g, k=0.05):
        g = V(g, g, g)
        return Body(k).ell(pel + V(0, 0, 0.02), V(*s["hips"]) + g, k=k).ell(mid - low @ V(0, 0, 0.03), V(*s["waist"]) + g, low, k=k).ell(chest, V(*ch) + g, up, k=k)

    if want("torso"):
        b = trunk(0).cap(chest + up @ V(0, 0.01, tl * 0.24), neck - up @ V(0, 0, 0.030), s["neck"][0], s["neck"][1], k=0.05)
        if not s["over"]:
            for a, (el, w), x in zip(sh, arm, (1, -1)):
                b.cap(neck + up @ V(x * s["neck"][0], 0.01, -0.09), a, rs[0] * 0.8, rs[0], k=0.08)
                if s["sleeves"] == "long":
                    b.cap(a, el, rs[0], rs[1], k=0.03).cap(el, w, rs[1], rs[2] * 0.86, k=0.022)
                    b.ell(w + norm(w - el) * 0.055 * s["hand"], V(0.040, 0.040, 0.03) * s["hand"], frame(w - el), op=1)
                else:
                    b.cap(a, lerp(a, el, 0.72), rs[0], rs[1] * 1.08, k=0.04)
        put("top", b, fine, s["top"], 1)
        if s["over"]:                                            # an open jacket or cardigan, a little outside the shirt
            c = trunk(0.020, 0.06)
            c.cap(pel + V(s["hips"][0] * 0.35, 0, -0.07), pel + V(-s["hips"][0] * 0.35, 0, -0.07), s["hips"][1] + 0.03, k=0.06)
            c.cap(chest - up @ V(0, 0, 0.03), pel + V(0, 0, 0.02), ch[1] + 0.030, s["hips"][1] + 0.024, k=0.07)
            z = ch[0] / 0.14
            for a, (el, w), x in zip(sh, arm, (1, -1)):
                c.cap(neck + up @ V(x * 0.045 * z, 0.012, -0.055), a, 0.034 * z, rs[0] * 0.95, k=0.07).cap(a, el, rs[0], rs[1], k=0.03).cap(el, w, rs[1], rs[2], k=0.022)
            c.ell(neck + up @ V(0, -0.03, -0.002), V(0.056, 0.075, 0.05) * z, up, op=1)
            c.box(chest + up @ V(0, -0.2 * z, 0.04), V(0.046, 0.222, 0.17) * z, up, 0.01, op=1).box(mid + low @ V(0, -0.2 * z, 0), V(0.052, 0.222, 0.17) * z, low, 0.01, op=1)
            c.box(pel + V(0, -0.2 * z, 0), V(0.052, 0.222, 0.17) * z, rr=0.01, op=1).box(pel + V(0, -0.2 * z, -0.16 * z), V(0.054, 0.26, 0.12) * z, rr=0.01, op=1)
            for el, w in arm:
                c.ell(w + norm(w - el) * 0.055 * s["hand"], V(0.044, 0.044, 0.03) * s["hand"], frame(w - el), op=1)
            put("over", c, fine, s["over"], 2)
        if s["apron"]:
            z = ch[0] / 0.285
            c = trunk(0.030 * max(z, 0.7), 0.12).cap(pel + V(0.12 * z, -0.03, -0.30 * z), pel + V(-0.12 * z, -0.03, -0.30 * z), 0.20 * z, k=0.14)
            c.box(mid + V(0, 0.44, 0), V(1, 0.5, 2), low, 0.01, op=1).box(chest + up @ V(0, 0, 0.30 * z), V(0.6, 0.6, 0.16 * z), up, 0.01, op=1)
            for x in (1, -1):
                c.box(chest + up @ V(0.36 * x * z, 0, 0.10 * z), V(0.20 * z, 0.6, 0.30 * z), up @ eul(0, -12 * x, 0), 0.01, op=1)
            c.box(pel + V(0, 0, -0.62 * z), V(1, 1, 0.25 * z), rr=0.01, op=1).box(pel + V(0, 0.03, -0.4 * z), V(1, 0.07, 0.36 * z), rr=0.01, op=1)
            put("apron", c, fine * 0.9, s["apron"], 6)
            a = trunk(0.014)
            for x in (1, -1):
                draw(a.project([chest + up @ (V(x * (0.155 - 0.03 * t), -0.5 / z, 0.135 + 0.12 * t) * z) for t in np.linspace(0, 1, 6)], up @ V(0, 1, 0)), 2.6 * z, c=s["apron"], tol=0.03, taper=False)
            box = [V(x, -0.7 / z, y) * z for x, y in ((-0.13, 0.03), (-0.12, -0.13), (0.12, -0.13), (0.13, 0.03), (-0.13, 0.03))]
            for q, r in zip(box, box[1:]):
                draw(c.project([pel + lerp(q, r, t) for t in np.linspace(0, 1, 7)], V(0, 1, 0)) - V(0, 0.002, 0), 0.5, tol=0.015, taper=False)
        skin = trunk(0.023 if s["over"] else 0.001)
        for i in range(4 if s["over"] else 6):
            r, x = np.random.default_rng(40 + i), 1 if i % 2 else -1
            z, x0 = r.uniform(-0.13, 0.10), x * (r.uniform(0.72, 0.86) if s["over"] else r.uniform(0.4, 0.8)) * s["waist"][0]
            draw(skin.project([mid + low @ V(x0 - x * 0.07 * t, -0.4, z + 0.045 * t - 0.02 * t * t) for t in np.linspace(0, 1, 8)], low @ V(0, 1, 0)), 0.42, tol=0.012)
        long = s["over"] or s["sleeves"] == "long"
        for j, (a, (el, w)) in enumerate(zip(sh, arm)):
            for q, k in fold(a, el if long else lerp(a, el, 0.72), rs[0], rs[1], (0.35, 0.8), j + 11) + (fold(el, w, rs[1], rs[2], (0.12, 0.3, 0.82, 0.92), j + 21) if long else []):
                draw(q, k, tol=0.012)

    if want("legs"):
        b, bare = Body(0.04).ell(pel, V(*s["hips"]) * 1.01, k=0.05), Body(0.03)
        for a, (kn, an) in zip(hip, leg):
            if s["skirt"]:
                b.cap(a, lerp(a, kn, 0.92), th[0] * 1.15, th[0] * 1.35, k=0.14)
                bare.cap(lerp(a, kn, 0.6), kn, th[1] * 0.86, th[1] * 0.80, k=0.03).cap(kn, lerp(kn, an, 0.96), th[1] * 0.80, th[2] * 0.64, k=0.03)
                continue
            b.cap(a, kn, th[0], th[1], k=0.05).cap(kn, lerp(kn, an, 0.12 if s["shorts"] else 0.93), th[1], th[1] * 1.02 if s["shorts"] else th[2], k=0.03)
            if s["shorts"]:
                bare.cap(kn, lerp(kn, an, 0.96), th[1] * 0.80, th[2] * 0.62, k=0.03)
            for q, k in fold(a, kn, th[0], th[1], (0.75, 0.95), 3) + ([] if s["shorts"] else fold(kn, an, th[1], th[2], (0.08, 0.85, 0.92), 4)):
                draw(q, k, tol=0.012)
        put("pants", b, fine, s["skirt"] or s["pants"], 3)
        if bare.p:
            put("legs", bare, fine * 0.9, s["skin"], 7)

    if want("feet"):
        z = s["foot"]
        for tag, x, (kn, an), toe, turn in (("l", 1, leg[0], p["toe_l"], p["out_l"]), ("r", -1, leg[1], p["toe_r"], p["out_r"])):
            r = eul(toe, 0, turn)
            q = lambda *a, r=r, an=an: an + r @ ((V(*a) - V(0, 0, 0.075)) * V(z, z, 1))
            b = Body(0.02).cap(lerp(kn, an, 0.10 if wide else 0.6), an, 0.066 if wide else 0.036, 0.044 if wide else 0.032, k=0.03)
            b.ell(q(0, 0.022, 0.038), V(0.031, 0.036, 0.034) * z, r, k=0.03).cap(q(0, 0, 0.045), q(0.004 * x, -0.085, 0.026), 0.033 * z, 0.027 * z, k=0.03)
            b.cap(q(-0.018, -0.09, 0.022), q(0.018, -0.09, 0.022), 0.021 * z, k=0.02)
            if s["shoes"]:                                       # a closed shoe: a rounder foot, a sole, laces
                g = 0.012 * z
                c = Body(0.02).ell(q(0, 0.022, 0.040), V(0.034, 0.040, 0.036) * z + g, r, k=0.03).cap(q(0, 0, 0.045), q(0.003 * x, -0.085, 0.032), 0.034 * z + g, 0.031 * z + g, k=0.03)
                c.cap(q(-0.014, -0.10, 0.030), q(0.014, -0.10, 0.030), 0.026 * z + g, k=0.03).box(q(0, 0, -0.049), V(0.2, 0.3, 0.05), r, 0.004, op=1)
                put("shoe" + tag, c, 0.0075, s["shoes"], 8 + (x < 0))
                v, f = T(lathe([(0.5, -0.5), (0.5, 0.5)], 28))
                dyn.put(name + "sole" + tag, world([an + r @ V(a * (0.094 + 0.012 * (y < 0)) * z, (y * 0.272 - 0.034) * z, -0.0755 + e * 0.014) for a, y, e in v]), f, mat("#d8cfb8"), False, oid + 10)
                for y in (-0.030, -0.052, -0.074):
                    draw(c.project([q(a, y, 0.2) for a in np.linspace(-0.022, 0.022, 7)], r @ V(0, 0, -1)) + r @ V(0, 0, 0.002), 0.5, c="#efe6d2", tol=0.012)
                continue
            if s["socks"]:
                b.cap(q(-0.02, -0.10, 0.020), q(0.02, -0.10, 0.020), 0.021 * z, k=0.02)
                c = Body(0.02)
                c.p = [(k, a1, a2, tuple(np.asarray(rr) + 0.004), kk, mm, op) if k == 1 else (k, a1, a2, (rr[0] + 0.004, rr[1] + 0.004, 0), kk, mm, op) for k, a1, a2, rr, kk, mm, op in b.p[1:]]
                c.cap(an, lerp(an, kn, 0.10 if wide else 0.16), 0.050 if wide else 0.038, 0.058 if wide else 0.041, k=0.02)
                put("sock" + tag, c, 0.0065, s["socks"], 8 + (x < 0))
            else:
                for i in range(5):
                    a, rr, y = (0.031 - 0.0145 * i) * x, (0.0135, 0.0095, 0.0092, 0.0088, 0.0082)[i] * z, (-0.120, -0.124, -0.119, -0.110, -0.098)[i]
                    b.cap(q(a, -0.098, 0.018), q(a, y, 0.014), rr, k=0.006)
            put("foot" + tag, b, 0.008 if wide else 0.0065, s["skin"], 4)

    out = dict(head=world(head), head_turn=m @ nod, chest=world(chest), pelvis=world(pel))
    for tag, x, a, (el, w), g, c in (("left", 1, sh[0], arm[0], p["grip_l"], p["curl_l"]), ("right", -1, sh[1], arm[1], p["grip_r"], p["curl_r"])):
        r, z = frame(w - el, (0, x, 0)), s["hand"]
        if g is not None:                                        # a grip, or (grip, 0..1) on the way from the natural hand to it
            g, k = g if isinstance(g, tuple) else (g, 1)
            u, _, vt = np.linalg.svd(r * (1 - k) + g * k)
            r = u @ np.diag((1, 1, np.linalg.det(u @ vt))) @ vt
        out[tag] = world(w + r @ V(0, -0.024, 0.082) * z), m @ r     # the middle of the closed hand, and its directions: [:,2] fingers, -[:,1] palm
        out[tag + "_tip"] = world(w + r @ V(0, -0.012, 0.152) * z)     # between the finger tips
        if want("hands"):
            b = Body(0.02)
            if s["over"] or s["sleeves"] == "long":
                b.cap(lerp(el, w, 0.7), w, 0.026 * z, 0.023 * z, k=0.02)
            else:
                b.cap(lerp(a, el, 0.6), el, rs[1] * 0.84, rs[1] * 0.74, k=0.03).cap(el, w, rs[1] * 0.74, 0.024 * z + (0.012 if wide else 0), k=0.03)
            hand(b, w, r, c, x, z, p["thumb"], back=norm(el - w))
            put(tag, b, 0.0051 * (1.3 if wide else 1), s["skin"], 11 + (x > 0))
    if want("head"):
        n, middle = len(marks), world(head)
        face(s, p, put, draw, fill, head, nod, big, neck, up)
        for i in range(n, len(marks)):                           # eyes and mouth are gone when their side of the head looks away
            marks[i] = (*marks[i][:6], norm(marks[i][1].mean(0) - middle))
        out["mouth"], out["eyes"] = world(head + nod @ V(0, -0.085, -0.052) * big), world(head + nod @ V(0, -0.08, 0.004) * big)
    return marks, out


def face(s, p, put, draw, fill, hd, nod, big, neck, up):
    q, r, d = lambda *a: hd + nod @ (V(*a) * big), lambda *a: V(*a) * big, nod @ V(0, 1, 0)
    dots, a, xs = s["dots"], np.linspace(0, 2 * np.pi, 28), np.linspace(-1, 1, 11)
    b = Body(0.03).ell(q(0, 0.010, 0.030), r(0.080, 0.092, 0.088), nod, k=0.03)
    if dots:
        b.cap(q(-0.03, -0.022, -0.05), q(0.03, -0.022, -0.05), 0.056 * big, k=0.05).ell(q(0, -0.03, -0.035), r(0.07, 0.055, 0.05), nod, k=0.03)
    else:
        b.cap(q(0, -0.014, -0.026), q(0, -0.0365, -0.074), 0.0585 * big, 0.0285 * big, k=0.05).ell(q(0, -0.030, -0.030), r(0.064, 0.052, 0.036), nod, k=0.04)
    flat = Body(0.03)                                            # the face without its nose, to draw eyes and mouth on
    flat.p = list(b.p)
    b.cap(q(0, -0.078, -0.008), q(0, -0.0865, -0.022), 0.006 * big, 0.0078 * big * (1.6 if dots else 1), k=0.016)
    for x in (1, -1):
        b.ell(q(0.080 * x, 0.012, -0.004), r(0.012, 0.021, 0.029), nod @ eul(0, 8 * x, 0), k=0.01)
    put("neck", Body(0.03).cap(hd + nod @ V(0, 0.012, -0.05), neck - up @ V(0, -0.004, 0.04), s["neck"][2], k=0.018), 0.0088, s["skin"], 13)
    put("face", b, 0.006 * big, s["skin"], 14, FACE)
    on = lambda pts: flat.project([q(x, -0.2, z) for x, z in pts], d) - d * 0.0012
    ex, ez, ec = s["eye"]
    e, (lx, ly) = p["eye"], p["look"]
    for x in (1, -1):
        cx, cz = ec * x, 0.004
        lid = lambda u, cz=cz, x=x: cz + ez * (2 * e - 1) + (ez * 0.55 * e + 0.0015) * (1 - u * u) * (1 if e > 0.12 else -1.6) + 0.0012 * u * x
        low = lambda u, cz=cz: cz - ez * 0.92 * (1 - 0.55 * u * u)
        if dots:
            if e > 0.12:
                fill(on([(cx + ex * 0.62 * np.cos(t) + lx * 0.004, min(cz + ez * np.sin(t), lid(0)) + ly * 0.004) for t in a]), INK)
            else:
                draw(on([(cx + u * ex, cz - 0.003 * (1 - u * u)) for u in xs]), 1.0)
        else:
            if e > 0.12:
                fill(on([(cx + u * ex, lid(u)) for u in xs] + [(cx + u * ex, min(low(u), lid(u) - 0.001)) for u in xs[::-1]]), "#f7f0e4")
                ix, iz = cx + lx * 0.0065, cz + ly * 0.005 + 0.0005
                rim = [(ix + 0.0082 * np.cos(t), iz + 0.0112 * np.sin(t)) for t in a]
                fill(on([(i, min(max(j, low((i - cx) / ex)), lid((i - cx) / ex))) for i, j in rim]), INK)
                fill(on([(ix - 0.003 + 0.0022 * np.cos(t), min(iz + 0.004 + 0.0026 * np.sin(t), lid(0) - 0.0005)) for t in a]), "#f7f0e4")
                draw(on([(cx + u * ex * 0.7, low(u * 0.7) - 0.0006) for u in xs]), 0.35)
            draw(on([(cx + u * ex * 1.08 + 0.0012 * x * (u * x > 0), lid(u)) for u in xs]), 1.25)
            if e > 0.2:
                draw(on([(cx + u * ex * 0.8, lid(u * 0.8) + 0.0065) for u in xs]), 0.3)
        bz = 0.032 + p["brow"] * 0.008 + (0.004 if e > 0.75 else 0)
        draw(on([(cx + u * ex * 1.15, bz - 0.004 * u * u - p["sad"] * 0.005 * u * x) for u in xs]), s["brow"])
    if s["freckles"]:
        for x, z in ((-0.045, -0.021), (-0.036, -0.026), (-0.028, -0.020), (0.03, -0.021), (0.038, -0.027), (0.047, -0.021)):
            fill(on([(x + 0.0013 * np.cos(t), z + 0.0013 * np.sin(t)) for t in a[::4]]), "#b87d5c")
    if p["blush"] > 0:
        k = 0.55 * min(1, p["blush"])
        for x in (1, -1):
            fill(on([(x * 0.049 + 0.017 * np.cos(t), -0.024 + 0.009 * np.sin(t)) for t in a]), tuple(np.array(rgb(s["skin"])) * (1 - k) + np.array(rgb("#e07a68")) * k))
            for j in range(3):
                draw(on([(x * 0.049 - 0.008 + 0.007 * j, -0.028), (x * 0.049 - 0.004 + 0.007 * j, -0.020)]), 0.3, c="#b5574a")
    if not dots:
        draw(on([(-0.0035, -0.030), (0.0045, -0.0315)]), 0.45)
    mz, how = -0.050 if dots else -0.054, p["mouth"]
    if how == "flat":
        draw(on([(u * 0.011, mz - 0.001 * u) for u in xs]), 0.6)
    elif how == "smile":
        draw(on([(u * 0.017, mz - 0.0045 * (1 - u * u)) for u in xs]), 0.65)
    elif how == "wobbly":
        draw(on([(u * 0.014, mz + 0.0018 * np.sin(u * 7)) for u in xs]), 0.6)
    elif how == "o":
        fill(on([(0.0065 * np.cos(t), mz + 0.0065 * (0.4 + p["open"]) * np.sin(t)) for t in a]), RED, 0.5)
    elif how == "talk":
        fill(on([(0.013 * np.cos(t), mz - 0.002 + (0.002 + 0.008 * p["open"]) * np.sin(t)) for t in a]), RED, 0.5)
    else:
        raise SystemExit(f"mouth {how!r}: I know {', '.join(MOUTHS)}")
    if s["glasses"]:
        g = lambda x, z: hd + nod @ V(x, -0.104 + 2.7 * x * x, z)
        for x in (1, -1):
            draw([g(x * 0.0365 + 0.029 * np.cos(t), 0.001 + 0.0275 * np.sin(t)) for t in a], 0.5, taper=False, tol=0.03)
            draw([g(x * 0.0655, 0.006), q(x * 0.079, -0.02, 0.008), q(x * 0.083, 0.012, 0.012)], 0.45, taper=False, tol=0.012)
        draw([g(-0.008, 0.004), g(0, 0.0065), g(0.008, 0.004)], 0.5, taper=False, tol=0.03)
    if s["hair"] != "none":
        hair(s, p, put, draw, q, r, nod, 0.006 * big)
    if s["beard"]:
        beard(s, put, draw, q, r, nod, 0.006 * big)
    if s["hat"]:                                                 # a knitted cap
        c = Body(0.02).ell(q(0, 0.018, 0.052), r(0.114, 0.126, 0.106), nod).ell(q(0, 0.022, 0.160), r(0.026, 0.026, 0.024), nod, k=0.01)
        c.box(q(0, 0, -0.040), r(0.2, 0.2, 0.108), nod @ eul(-7, 0, 0), 0.004, op=1)
        put("hat", c, 0.0065 * big, s["hat"], 17)
        for z in (0.068, 0.086):
            draw([c.project([q(0.3 * math.sin(t), -0.3 * math.cos(t), z + 0.03 * (1 - math.cos(t)) * 0.4)], nod @ norm(V(-math.sin(t), math.cos(t), 0)))[0] for t in np.linspace(-1.4, 1.4, 16)], 0.5, tol=0.012)


def hair(s, p, put, draw, q, r, nod, h):
    b, one, kind, st = Body(0.018), r(1, 0, 0)[0], s["hair"], p["strand"]

    def lock(pts, r0, r1=0.0015, k=0.006, n=9):
        c = smooth(pts, n)
        w = np.linspace(r0, r1, len(c))
        for i in range(len(c) - 1):
            b.cap(q(*c[i]), q(*c[i + 1]), w[i], w[i + 1], k=k)

    if kind == "short":
        b.ell(q(0, 0.022, 0.040), r(0.088, 0.092, 0.090), nod).ell(q(0, -0.090, 0.004), r(0.082, 0.080, 0.078), nod, op=1).ell(q(0, -0.02, -0.10), r(0.1, 0.12, 0.085), nod, op=1)
        rng = np.random.default_rng(4)
        for i in range(13):
            a = -1.35 + 2.7 * i / 12
            x, y = math.sin(a) * 0.07, -math.cos(a) * 0.07
            lock([(x * 0.5, y * 0.35 + 0.01, 0.128), (x, y, 0.115 + 0.008 * rng.uniform(-1, 1)), (x * 1.25, y * 1.22, 0.082 + 0.012 * rng.uniform(-1, 1))], 0.017, 0.003)
        for i in range(7):
            x = rng.uniform(-0.06, 0.06)
            lock([(x * 0.8, 0.03, 0.118), (x * 1.1, 0.02, 0.145), (x * 1.5 + 0.01, 0, 0.150 + 0.012 * rng.uniform(-1, 1))], 0.012, 0.002)
        if s["hat"]:
            b.box(q(0, 0, 0.285), r(0.3, 0.3, 0.2), nod @ eul(-7, 0, 0), 0.004, op=1)
        put("hair", b, h, s["hair_colour"], 15)
        return
    b.ell(q(0, 0.018, 0.038), r(0.093, 0.102, 0.096), nod).ell(q(0, -0.085, -0.030), r(0.077, 0.083, 0.083), nod, op=1)
    if kind in ("bun", "ponytail"):
        b.ell(q(0, -0.03, -0.10), r(0.1, 0.10, 0.075), nod, op=1)
    w = 0.004 * st
    if kind == "bun":
        y, z = (0.128, 0.045) if s["strands"] else (0.062, 0.142)      # without loose strands the bun sits on top, where it is seen from the front
        b.ell(q(0, y, z), r(0.060, 0.050, 0.054), nod, k=0.012)
        for a in (0, 2.1, 4.2):
            b.cap(q(0.04 * math.cos(a), y + 0.02, z + 0.04 * math.sin(a)), q(0.04 * math.cos(a + 1.6), y + 0.025, z + 0.036 * math.sin(a + 1.6)), 0.026 * one, 0.022 * one, k=0.007)
    elif kind == "ponytail":
        b.ell(q(0, 0.122, 0.062), r(0.026, 0.024, 0.026), nod, k=0.01)
        for x, z, k in ((0, 0, 1.0), (0.018, 0.004, 0.8), (-0.018, 0.002, 0.8)):
            lock([(x, 0.122, 0.066), (x * 1.6, 0.172, 0.055), (x * 1.8 + w, 0.185 + w, -0.02), (x * 1.4 + 2 * w, 0.165 + 3 * w, -0.12 - z)], 0.030 * k * one, 0.004, 0.02, 14)
    elif kind == "bob":
        b.cap(q(0, 0.045, 0.02), q(0, 0.040, -0.040), 0.088 * one, 0.080 * one, k=0.02).box(q(0, 0, -0.165), r(0.2, 0.2, 0.075), nod, 0.004, op=1)
        for i in range(9):
            a = 0.35 + 2.44 * i / 8                              # the ends turn inwards along the jaw
            x, y = math.cos(a), math.sin(a)
            lock([(x * 0.088, y * 0.082 + 0.030, -0.020), (x * 0.094, y * 0.088 + 0.030, -0.060), (x * 0.082, y * 0.076 + 0.026, -0.094)], 0.023 * one, 0.004, 0.014, 8)
    elif kind == "long":
        b.cap(q(0, 0.050, 0.02), q(0, 0.085, -0.15), 0.086 * one, 0.066 * one, k=0.03)
        for i in range(9):
            a = 0.2 + 2.74 * i / 8
            x, y = math.cos(a), math.sin(a)
            lock([(x * 0.088, y * 0.070 + 0.030, 0.0), (x * 0.096, y * 0.070 + 0.050, -0.10), (x * 0.085 + w, y * 0.050 + 0.070, -0.22 - 0.012 * (i % 3))], 0.024 * one, 0.003, 0.016, 10)
    for x, dx in ((1, 0.004), (-1, -0.002)):                     # parted fringe, two layers on each side
        lock([(dx + 0.012 * x, -0.045, 0.122), (dx + 0.040 * x, -0.080, 0.100), (0.069 * x, -0.079, 0.060), (0.083 * x, -0.060, 0.015), (0.085 * x, -0.046, -0.030), (0.078 * x, -0.048 + w, -0.070)], 0.024, 0.002, 0.022, 18)
        lock([(dx + 0.022 * x, -0.030, 0.122), (dx + 0.060 * x, -0.058, 0.092), (0.085 * x, -0.040, 0.045), (0.091 * x, -0.022, -0.010), (0.091 * x, -0.014, -0.060), (0.080 * x, -0.020 + w, -0.104)], 0.027, 0.002, 0.024, 18)
    if s["strands"]:
        lock([(-0.002, -0.050, 0.122), (-0.016, -0.092, 0.098), (-0.024 - 0.004 * st, -0.112 - 0.012 * st, 0.062 + 0.02 * st), (-0.018 - 0.014 * st, -0.114 - 0.03 * st, 0.028 + 0.045 * st),
              (-0.006 - 0.03 * st, -0.110 - 0.045 * st, 0.004 + 0.07 * st)], 0.010, 0.001, 0.006, 14)
        lock([(0.025, 0.03, 0.130), (0.040, 0.035, 0.150), (0.066, 0.030, 0.158)], 0.0062, 0.0008)
        lock([(-0.03, 0.05, 0.125), (-0.047, 0.055, 0.142), (-0.072, 0.048, 0.142)], 0.0062, 0.0008)
    if s["hat"]:                                                 # nothing pokes through the knitted cap
        b.box(q(0, 0, 0.285), r(0.3, 0.3, 0.2), nod @ eul(-7, 0, 0), 0.004, op=1)
        put("hair", b, h * 0.72, s["hair_colour"], 15)
        return
    put("hair", b, h * 0.72, s["hair_colour"], 15)
    for x in (1, -1):
        for j, (x0, x1) in enumerate(((0.02, 0.075), (0.034, 0.088), (0.012, 0.058))):
            o = []
            for z in smooth([(x0 * x, -0.05 + 0.01 * j, 0.16), ((x0 + x1) * 0.55 * x, -0.13, 0.12), (x1 * x, -0.15, 0.075 + 0.006 * j)], 16):
                d = norm(q(0.02 * x, 0, 0.03) - q(*z))
                o.append(b.project([q(*z)], d)[0] - d * 0.001)
            draw(o[2:-1], 0.42, c=s["shine"], tol=0.012)


def beard(s, put, draw, q, r, nod, h):
    b = Body(0.02).ell(q(0, -0.030, -0.058), r(0.082, 0.066, 0.062), nod).cap(q(-0.075, 0, -0.01), q(-0.06, -0.03, -0.06), 0.02, 0.03).cap(q(0.075, 0, -0.01), q(0.06, -0.03, -0.06), 0.02, 0.03)
    b.ell(q(0, -0.105, -0.002), r(0.066, 0.06, 0.043), nod, op=1).ell(q(0, -0.112, -0.0515), r(0.020, 0.05, 0.008), nod, op=1)
    for i in range(15):
        a = -1.5 + 3 * i / 14
        x, y = math.sin(a) * 0.074, -math.cos(a) * 0.06 - 0.03
        c = smooth([(x * 0.95, y * 0.95, -0.072), (x * 1.02, y * 1.08, -0.100), (x * 0.9, y * 1.1, -0.122 - 0.012 * math.cos(a) - 0.008 * (i % 2))], 9)
        w = np.linspace(0.017, 0.003, len(c))
        for j in range(len(c) - 1):
            b.cap(q(*c[j]), q(*c[j + 1]), w[j], w[j + 1], k=0.006)
    put("beard", b, h, s["hair_colour"], 16)
    for i in range(8):
        x = -0.055 + 0.0157 * i
        draw(b.project([q(x * (1 + 0.1 * t), -0.25, -0.060 - 0.045 * t) for t in np.linspace(0, 1, 6)], nod @ V(0, 1, 0)), 0.4, c=s["shine"], tol=0.012)
