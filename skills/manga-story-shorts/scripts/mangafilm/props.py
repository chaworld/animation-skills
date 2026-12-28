"""Things for the sets. Those with a `dyn` argument move (give them a name and call them for every frame); the others are built once."""

import math

import numpy as np

from .blender import mat, obj
from .shapes import Body, T, V, bez, cube, frame, grid, lathe, lerp, norm, rot, smooth, tube
from .strokes import line

MARKS = []  # strokes that belong to the set and never move
R0 = lambda s: np.random.default_rng(s)
WOOD, WOOD2, DARK, PAPER, BOX, BOX2 = "#94714f", "#b08d63", "#54453b", "#efe5cf", "#c39d6d", "#a88259"
BOOKC = ["#7f9189", "#a35f4a", "#c9a35c", "#5f7377", "#d9cbad", "#8b7a63", "#6d7f5e", "#b98a72", "#4f5a5c", "#c7b48f"]
RZ = lambda a: rot((0, 0, 1), a)


def bx(c, s, col, a=0, M=None, **k):
    return obj(*T(cube(*s, **k), c, RZ(a) if M is None else M), col)


def books_row(x0, x1, y, z, h, d, rng, M=np.eye(3), o=(0, 0, 0), lean=True, fill=1.0):
    x = x0
    o = V(*o)
    while x < x1 - 0.02:
        w = rng.uniform(0.014, 0.042)
        hh = h * rng.uniform(0.68, 0.97)
        if x + w > x1:
            break
        if rng.random() < fill:
            t = rng.uniform(-1, 1) * 1.5 if rng.random() < 0.85 else -9
            obj(
                *T(
                    cube(w * 0.96, d * rng.uniform(0.75, 0.95), hh),
                    o + M @ V(x + w / 2 + (0.01 if t < -5 else 0), y + rng.uniform(-0.012, 0.012), z + hh / 2),
                    M @ rot((0, 1, 0), t),
                ),
                str(rng.choice(BOOKC)),
            )
        x += w + (0.02 if rng.random() < 0.06 else 0.0008)


def stack(c, n, rng, s=(0.2, 0.15), col=None):
    z = c[2]
    for i in range(n):
        h = rng.uniform(0.012, 0.04)
        bx(
            (c[0] + rng.uniform(-0.015, 0.015), c[1] + rng.uniform(-0.015, 0.015), z + h / 2),
            (s[0] * rng.uniform(0.8, 1), s[1] * rng.uniform(0.8, 1), h * 0.97),
            col or str(rng.choice(BOOKC)),
            rng.uniform(-14, 14),
        )
        z += h
    return z


def papers(c, n, rng, sp=0.15, s=(0.21, 0.29), col=PAPER):
    for i in range(n):
        a = rng.uniform(-60, 60)
        cc = V(*c) + V(rng.uniform(-sp, sp), rng.uniform(-sp, sp), 0.0015 * i + 0.001)
        cu = rng.uniform(0.0, 0.012)
        obj(*T(grid(lambda u, v: ((u - 0.5) * s[0], (v - 0.5) * s[1], cu * (2 * u - 1) ** 2 + cu * 0.8 * v**3), 7, 7), cc, RZ(a)), col, True)
        if rng.random() < 0.7:
            for j in range(4):
                x = rng.uniform(-0.06, 0.0)
                y = -0.09 + 0.045 * j
                MARKS.append(
                    line(
                        cc
                        + (
                            RZ(a)
                            @ np.array(
                                [
                                    [
                                        x + q * 0.08,
                                        y + 0.006 * math.sin(q * 9),
                                        cu * (2 * (x + q * 0.08) / s[0]) ** 2 + 0.002 + cu * 0.8 * (y / s[1] + 0.5) ** 3,
                                    ]
                                    for q in np.linspace(0, 1, 6)
                                ]
                            ).T
                        ).T,
                        0.28,
                        tol=0.012,
                    )
                )


def carton(c, s, a=0, open_=True, rng=None, col=BOX, tape=True):
    rng = rng or R0(1)
    M = RZ(a)
    c = V(*c)
    w, d, h = s
    t = 0.004
    for q, z in (
        ((0, -d / 2, h / 2), (w, t, h)),
        ((0, d / 2, h / 2), (w, t, h)),
        ((-w / 2, 0, h / 2), (t, d, h)),
        ((w / 2, 0, h / 2), (t, d, h)),
        ((0, 0, t), (w, d, t)),
    ):
        obj(*T(cube(*z), c + M @ V(*q), M), col)
    if open_:
        for q, ax, sx, L, W_ in (
            ((0, -d / 2, h), (1, 0, 0), -1, d * 0.48, w),
            ((0, d / 2, h), (1, 0, 0), 1, d * 0.48, w),
            ((-w / 2, 0, h), (0, 1, 0), -1, w * 0.42, d),
            ((w / 2, 0, h), (0, 1, 0), 1, w * 0.42, d),
        ):
            an = rng.uniform(15, 65)
            R = rot(ax, (-an if ax[0] else an) * sx * -1 if ax[0] else an * sx)
            v = (
                np.array([[-W_ / 2, 0, 0], [W_ / 2, 0, 0], [W_ / 2 * 0.97, sx * L, 0], [-W_ / 2 * 0.97, sx * L, 0]])
                if ax[0]
                else np.array([[0, -W_ / 2, 0], [0, W_ / 2, 0], [sx * L, W_ / 2 * 0.97, 0], [sx * L, -W_ / 2 * 0.97, 0]])
            )
            obj(*T((v, np.array([[0, 1, 2, 3]])), c + M @ V(*q), M @ R), col)
    else:
        obj(*T(cube(w * 1.01, d * 1.01, 0.006), c + M @ V(0, 0, h), M), col)
        if tape:
            obj(*T(cube(0.05, d * 1.02, 0.004), c + M @ V(0, 0, h + 0.004), M), "#d8c39a")
            obj(*T(cube(0.05, 0.004, h * 0.35), c + M @ V(0, -d / 2 - 0.003, h * 0.83), M), "#d8c39a")


def shelf(c, w, h, d, rows, seed, a=0, col=WOOD, boxes=0.25):
    """open bookcase; front faces -Y before turning"""
    rng = R0(seed)
    M = RZ(a)
    c = V(*c)
    t = 0.022
    for q, s in (((-w / 2, 0, h / 2), (t, d, h)), ((w / 2, 0, h / 2), (t, d, h)), ((0, d / 2, h / 2), (w, 0.01, h))):
        obj(*T(cube(*s), c + M @ V(*q), M), col if s[1] != 0.01 else DARK)
    H = np.linspace(0.05, h - t / 2, rows + 1)
    for i, z in enumerate(H):
        obj(*T(cube(w, d, t), c + M @ V(0, 0, z), M), col)
    for i in range(rows):
        hh = H[i + 1] - H[i] - t - 0.015
        z = H[i] + t / 2
        x = -w / 2 + t
        while x < w / 2 - t - 0.04:
            r = rng.random()
            L = min(rng.uniform(0.18, 0.38), w / 2 - t - x)
            if r < boxes and L > 0.12:
                b = hh * rng.uniform(0.5, 0.85)
                obj(*T(cube(L * 0.92, d * 0.85, b), c + M @ V(x + L / 2, -0.01, z + b / 2), M), str(rng.choice([BOX, BOX2, "#8b9a86", "#cdbb95"])))
                obj(*T(cube(L * 0.95, d * 0.88, b * 0.22), c + M @ V(x + L / 2, -0.01, z + b * 0.98), M), str(rng.choice([BOX2, "#7b8a7a", "#b9a47d"])))
            elif r < boxes + 0.16:
                zz = z
                while zz < z + hh * 0.7:
                    q = rng.uniform(0.016, 0.04)
                    obj(
                        *T(
                            cube(L * 0.88 * rng.uniform(0.8, 1), d * 0.8, q * 0.96),
                            c + M @ V(x + L / 2, rng.uniform(-0.02, 0.0), zz + q / 2),
                            M @ RZ(rng.uniform(-5, 5)),
                        ),
                        str(rng.choice(BOOKC)),
                    )
                    zz += q
            else:
                books_row(x, x + L, -0.01, z, hh, d * 0.8, rng, M, c)
            x += L + 0.004


def plant(c, s=1.0, seed=0, pot="#b0694c", n=16, kind=0):
    rng = R0(seed)
    c = V(*c)
    obj(*T(lathe([(0.055, 0), (0.075, 0.11), (0.083, 0.112), (0.083, 0.13), (0.07, 0.131)], 18), c, s=s), pot)
    obj(*T(lathe([(0.069, 0.12), (0.001, 0.121)], 14, False), c, s=s), DARK)
    for i in range(n):
        a = rng.uniform(0, 6.28)
        L = rng.uniform(0.13, 0.30) * s
        e = rng.uniform(0.5, 1.35)
        dr = V(math.cos(a) * math.cos(e), math.sin(a) * math.cos(e), math.sin(e))
        b = c + V(0, 0, 0.12 * s)
        tip = b + dr * L - V(0, 0, 0.05 * s * (1.4 - e))
        if kind == 0:  # broad leaves on stems
            P = bez(b, b + V(0, 0, L * 0.5), lerp(b, tip, 0.8) + V(0, 0, 0.03 * s), tip, 7)
            MARKS.append(line(P, 0.5, c="#4c5a3e"))
            F = frame(norm(tip - P[-3] + V(0, 0, -0.02)), (0, 0, 1))
            l = rng.uniform(0.05, 0.085) * s
            u = np.linspace(0, 1, 8)
            W = 0.5 * np.sin(np.pi * u**0.8)
            v = [tip + F @ V(0, 0, l * q) + F @ V(0.10 * l * math.sin(3 * q), 0, 0) for q in u]
            side = F[:, 1]
            vv = [p + side * l * w for p, w in zip(v, W)] + [p - side * l * w for p, w in zip(v, W)]
            ff = [(j, j + 1, j + 9, j + 8) for j in range(7)]
            obj(np.array(vv), np.array(ff), str(rng.choice(["#6f8a5c", "#809a68", "#5e7a56"])))
        else:  # blades
            P = bez(b, b + dr * L * 0.6 + V(0, 0, 0.05 * s), tip + V(0, 0, 0.05 * s), tip + V(dr[0], dr[1], -0.6) * L * 0.35, 8)
            sd = norm(np.cross(dr, V(0, 0, 1))) * 0.011 * s
            k = np.sin(np.linspace(0.35, np.pi, 8))[:, None]
            vv = np.vstack([P + sd * k, P - sd * k])
            obj(vv, np.array([(j, j + 1, j + 9, j + 8) for j in range(7)]), str(rng.choice(["#7d9468", "#66805a", "#90a478"])))


def cable(P, r=0.006, col=DARK):
    return obj(*tube(smooth(P, 24), r, 6), col, True)


def mug_vf(r=0.042, h=0.095):
    return lathe([(r * 0.92, 0), (r, 0.006), (r, h), (r * 0.9, h), (r * 0.88, 0.012), (0.001, 0.011)], 22, False)


def pencil_vf(L=0.165, r=0.0042):
    a = tube([V(0, 0, 0.022), V(0, 0, L)], r, 6)
    return (
        a,
        tube([V(0, 0, 0), V(0, 0, 0.007)], [0.0004, 0.0016], 6),
        tube([V(0, 0, 0.007), V(0, 0, 0.022)], [0.0016, r], 6),
        tube([V(0, 0, L), V(0, 0, L + 0.012)], r * 1.02, 6),
    )


PC = ["#e0b23e", "#2e2a2b", "#ead2ab", "#c98177"]


def pencil_static(c, M, L=0.165):
    for vf, k in zip(pencil_vf(L), PC):
        obj(*T(vf, c, M), k)


def pencil_dyn(dyn, name, c, M, L=0.165, r=0.0042):
    for i, (vf, k) in enumerate(zip(pencil_vf(L, r), PC)):
        v, f = T(vf, c, M)
        dyn.put(name + str(i), v, f, mat(k), False)


def lampdesk(c, a=0, col="#5f7f80"):
    c = V(*c)
    M = RZ(a)
    obj(*T(lathe([(0.08, 0), (0.08, 0.015), (0.03, 0.028)], 24), c), col)
    p = [c + V(0, 0, 0.02), c + M @ V(-0.05, 0.02, 0.24), c + M @ V(0.10, -0.05, 0.42)]
    obj(*tube(p[:2], 0.007, 8), col)
    obj(*tube(p[1:], 0.007, 8), col)
    F = frame(M @ norm(V(0.55, -0.35, -0.8)), (1, 0, 0))
    obj(*T(lathe([(0.025, -0.05), (0.035, 0), (0.085, 0.09), (0.08, 0.09)], 24, False), p[2], F), col)
    obj(*T(lathe([(0.03, 0.05), (0.001, 0.06)], 12, False), p[2], F), "#f5ecd0")


def fan(c, a=0, col="#8fa39a"):
    c = V(*c)
    M = RZ(a)
    obj(*T(lathe([(0.16, 0), (0.16, 0.02), (0.03, 0.04)], 26), c), col)
    obj(*tube([c + V(0, 0, 0.03), c + V(0, 0, 0.75)], 0.014, 8), "#d8cfb8")
    h = c + V(0, 0, 0.85)
    F = M @ rot((1, 0, 0), 90)
    obj(*T(lathe([(0.05, -0.12), (0.055, -0.02), (0.03, 0)], 16), h, F), col)
    for r in (0.19, 0.14, 0.09):
        MARKS.append(line([h + F @ V(r * math.cos(t), r * math.sin(t), 0.04) for t in np.linspace(0, 6.283, 40)], 0.6 if r > 0.18 else 0.3, taper=False))
    for i in range(18):
        t = i * 2 * np.pi / 18
        MARKS.append(
            line([h + F @ V(0.03 * math.cos(t), 0.03 * math.sin(t), 0.055), h + F @ V(0.19 * math.cos(t), 0.19 * math.sin(t), 0.04)], 0.28, taper=False)
        )
    for i in range(3):
        obj(*T(grid(lambda u, v: (0.03 + 0.12 * u, (v - 0.5) * 0.11 * (0.4 + u), 0.03 * (v - 0.5)), 4, 4), h, F @ RZ(120 * i + 15)), "#c9d0bd")


def coat(c, s, col, seed=0, a=0, hang=True):
    """a garment hanging from a hook: soft folded sheet"""
    rng = R0(seed)
    w, h = s
    ph = rng.uniform(0, 6)
    M = RZ(a)
    n = rng.integers(3, 5)
    fn = lambda u, v: (
        (u - 0.5) * w * (0.55 + 0.45 * np.clip(v * 4, 0, 1) ** 0.6) * (1 + 0.10 * v),
        -0.035 - 0.045 * np.sin(u * np.pi) - 0.018 * np.sin(u * n * 6.28 + ph) * np.clip(v * 2, 0, 1),
        -h * v + 0.04 * h * np.cos((u - 0.5) * 3) * 0 - 0.02 * np.abs(np.sin(u * n * 3.14 + ph)) * v,
    )
    obj(*T(grid(fn, 30, 14), c, M), col, True)
    for k in range(4):
        u = rng.uniform(0.15, 0.85)
        v0, v1 = sorted(rng.uniform(0.15, 0.95, 2))
        q = np.linspace(v0, v1, 7)
        x, y, z = fn(np.full(7, u) + 0.03 * np.sin(q * 4), q)
        MARKS.append(line(V(*c) + np.stack([x, y - 0.004, z], 1) @ M.T, 0.45, tol=0.015))
    if hang:
        MARKS.append(line([V(*c) + M @ V(0, -0.02, 0.0), V(*c) + M @ V(0, -0.01, 0.05)], 0.7, taper=False))


def slipper(dyn, name, c, M=np.eye(3), col="#6f8455"):
    """toe towards -Y, sole on z=0"""
    Z = Body(0.02)
    q = lambda *a: V(*a)
    Z.cap(q(-0.012, -0.062, 0.036), q(0.012, -0.062, 0.036), 0.047, 0.047, k=0.03).cap(
        q(-0.014, -0.098, 0.024), q(0.014, -0.098, 0.024), 0.038, 0.036, k=0.03
    ).box(q(0, 0, -0.044), V(0.2, 0.3, 0.05), np.eye(3), 0.004, op=1).box(q(0, 0.09, 0.05), V(0.2, 0.115, 0.2), np.eye(3), 0.004, op=1).ell(
        q(0, -0.01, 0.022), V(0.040, 0.09, 0.030), op=1
    )
    v, f = T(Z.mesh(0.0055), c, M)
    dyn.put(name, v, f, mat(col), True)
    vv, ff = lathe([(0.5, -0.5), (0.5, 0.5)], 28)
    vv = np.array([[x * (0.094 + 0.012 * (y < 0)), y * 0.265 - 0.028, z * 0.012 + 0.006] for x, y, z in vv])
    v, f = T((vv, ff), c, M)
    dyn.put(name + "s", v, f, mat("#a4926f"), False)


def curtain(dyn, name, x0, x1, y, z0, z1, t, wind, col, n=7, ph=0):
    fn = lambda u, v: (
        x0 + (x1 - x0) * u + wind * 0.10 * v**2 * math.sin(t * 1.7 + ph),
        y - 0.03 * np.sin(u * n * 6.28 + ph) * (0.7 + 0.5 * v) - wind * 0.22 * v**2 * (0.6 + 0.4 * np.sin(t * 2.1 + ph + u * 2.5 + v * 2)),
        z1 - (z1 - z0) * v + wind * 0.05 * v**2,
    )
    v, f = grid(fn, 70, 22)
    dyn.put(name, v, f, mat(col), True)
