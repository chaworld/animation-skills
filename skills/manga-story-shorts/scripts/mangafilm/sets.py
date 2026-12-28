"""Three ready places, and the parts to build your own: walls, doors, shelves, plants, cables, cracks. Metres; a place is built once, before its shots."""

import math

import numpy as np

from .blender import mat, obj
from .props import BOX2, DARK, MARKS, PAPER, R0, RZ, WOOD, WOOD2, bx, cable, carton, coat, fan, lampdesk, mug_vf, papers, pencil_static, plant, shelf, stack
from .shapes import T, V, cube, lathe, rot, tube
from .strokes import line, poly, rgb

WALL, WALL2, FLOOR = "#9db0a5", "#8ba197", "#b9ab8e"


def cracks(n, rng, fn, w=0.35):
    for i in range(n):
        u, v = rng.uniform(0, 1, 2)
        P = [(u, v)]
        for k in range(rng.integers(3, 7)):
            u += rng.uniform(-0.02, 0.02)
            v += rng.uniform(0.004, 0.03) * rng.choice([-1, 1])
            P.append((u, v))
        MARKS.append(line([fn(*q) for q in P], w, tol=0.02))


def specks(n, rng, x0, x1, y0, y1, z=0):
    for i in range(n):
        x, y = rng.uniform(x0, x1), rng.uniform(y0, y1)
        r = rng.uniform(0.004, 0.013)
        a = rng.uniform(0, 6.28, 1)[0]
        k = rng.integers(3, 6)
        MARKS.append(
            poly(
                [
                    (x + r * math.cos(a + j * 6.28 / k) * rng.uniform(0.6, 1.2), y + r * math.sin(a + j * 6.28 / k) * rng.uniform(0.6, 1.2), z + 0.001)
                    for j in range(k)
                ],
                str(rng.choice(["#8f8670", "#d3c8ad", "#7d8478", "#a08a6c"])),
                tol=0.01,
            )
        )


def room():
    """drawing desk in front of the window, window wall at y=1.35, open towards -Y"""
    rng = R0(3)
    X0, X1, Y1, H = -1.5, 1.5, 1.35, 2.55
    bx((0, -0.8, -0.02), (4.2, 4.6, 0.04), FLOOR)
    specks(260, rng, -1.4, 1.4, -2.3, 1.2)
    # window wall with an opening x -.62...78, z .62..1.95
    wx0, wx1, wz0, wz1 = -0.62, 0.78, 0.62, 1.95
    for c, s in (
        (((X0 + wx0) / 2, Y1 + 0.06, H / 2), (wx0 - X0, 0.12, H)),
        (((X1 + wx1) / 2, Y1 + 0.06, H / 2), (X1 - wx1, 0.12, H)),
        (((wx0 + wx1) / 2, Y1 + 0.06, wz0 / 2), (wx1 - wx0, 0.12, wz0)),
        (((wx0 + wx1) / 2, Y1 + 0.06, (wz1 + H) / 2), (wx1 - wx0, 0.12, H - wz1)),
    ):
        obj(*T(cube(*s), c), WALL, oid=1)
    bx((X0 - 0.05, -0.6, H / 2), (0.1, 3.9, H), WALL2)
    bx((X1 + 0.05, -0.6, H / 2), (0.1, 3.9, H), WALL2)
    bx((0, -0.6, H + 0.04), (3.3, 4.1, 0.08), "#a9b3a3")
    for x in (X0 + 0.012, X1 - 0.012):
        bx((x, -0.6, 0.05), (0.02, 3.9, 0.1), WOOD)
    bx((0, Y1 - 0.012, 0.05), (3, 0.02, 0.1), WOOD)
    bx((0, Y1 - 0.02, H - 0.05), (3, 0.04, 0.05), WOOD)
    cracks(9, rng, lambda u, v: (X0 + 3 * u, Y1 - 0.003, 2.0 + 0.5 * v))
    cracks(8, rng, lambda u, v: (X0 + 0.003, -1.5 + 2.8 * u, 1.9 + 0.6 * v))
    cracks(8, rng, lambda u, v: (X1 - 0.003, -1.5 + 2.8 * u, 1.5 + 1.0 * v))
    G = "#5f7a6b"
    bx(((wx0 + wx1) / 2, Y1 - 0.04, wz0 - 0.015), (wx1 - wx0 + 0.16, 0.26, 0.035), WOOD2)  # sill
    for c, s in (
        ((wx0, Y1 + 0.03, (wz0 + wz1) / 2), (0.045, 0.09, wz1 - wz0)),
        ((wx1, Y1 + 0.03, (wz0 + wz1) / 2), (0.045, 0.09, wz1 - wz0)),
        (((wx0 + wx1) / 2, Y1 + 0.03, wz1), (wx1 - wx0 + 0.04, 0.09, 0.045)),
        (((wx0 + wx1) / 2, Y1 + 0.03, wz0 + 0.012), (wx1 - wx0, 0.09, 0.02)),
        (((wx0 + wx1) / 2, Y1 + 0.03, 1.58), (wx1 - wx0, 0.05, 0.03)),
    ):
        obj(*T(cube(*s), c), G)
    # left sash closed-over-open: sliding panel on the left half
    for c, s in (
        ((-0.60 + 0.0, Y1 + 0.06, 1.1), (0.03, 0.03, 0.95)),
        ((0.04, Y1 + 0.06, 1.1), (0.035, 0.03, 0.95)),
        ((-0.28, Y1 + 0.06, 0.66), (0.66, 0.03, 0.035)),
        ((-0.28, Y1 + 0.06, 1.55), (0.66, 0.03, 0.035)),
    ):
        obj(*T(cube(*s), c), G)
    outside()
    # desk
    dz = 0.36
    bx((0.02, 0.42, dz - 0.018), (1.62, 0.62, 0.036), WOOD)
    for x in (-0.72, 0.76):
        for y in (0.17, 0.67):
            bx((x, y, (dz - 0.036) / 2), (0.055, 0.055, dz - 0.036), DARK)
    bx((0.02, 0.135, dz - 0.075), (1.5, 0.02, 0.075), WOOD2)
    for i in range(12):
        x = rng.uniform(-0.76, 0.8)
        y = rng.uniform(0.13, 0.71)
        L = rng.uniform(0.1, 0.35)
        MARKS.append(line([(np.clip(x + q * L, -0.78, 0.82), y + 0.006 * math.sin(q * 5 + i), dz + 0.001) for q in np.linspace(0, 1, 8)], 0.3, tol=0.012))
    papers((-0.12, 0.34, dz), 7, rng, 0.16)
    papers((0.45, 0.42, dz), 4, rng, 0.10)
    papers((-0.60, 0.36, dz), 3, rng, 0.05)
    stack((-0.68, 0.58, dz), 6, rng, (0.21, 0.15))
    lampdesk((-0.50, 0.62, dz), 0)
    for x, y, c in ((0.72, 0.60, "#3c4548"), (0.66, 0.52, "#7b4a3c"), (0.77, 0.50, "#3c4548")):
        obj(*T(lathe([(0.026, 0), (0.028, 0.035), (0.016, 0.043), (0.016, 0.058), (0.02, 0.058), (0.02, 0.07), (0.001, 0.07)], 14), (x, y, dz)), c)
    obj(*T(mug_vf(0.036, 0.07), (-0.36, 0.26, dz)), "#e6d9bd")
    obj(*T(lathe([(0.030, 0.055), (0.001, 0.056)], 14, False), (-0.36, 0.26, dz)), "#5a4234")
    MARKS.append(
        line(
            V(-0.36, 0.26, dz) + np.array([(-0.036 - 0.024 * math.sin(t), 0, 0.035 + 0.022 * math.cos(t)) for t in np.linspace(0, 3.14, 10)]), 0.9, taper=False
        )
    )
    for a, x, y in ((40, -0.02, 0.20), (-65, 0.20, 0.24), (15, 0.33, 0.20)):
        pencil_static((x, y, dz + 0.005), RZ(a) @ rot((1, 0, 0), 90), 0.12 if a < 0 else 0.15)
    # left: tall bookcase, crates; right: low case, fan, kettle, coats
    shelf((-1.31, 0.55, 0), 1.05, 1.98, 0.30, 5, 7, 90)
    shelf((-1.31, -0.62, 0), 0.95, 1.35, 0.30, 3, 9, 90)
    z = 2.0
    carton((-1.30, 0.85, z), (0.34, 0.28, 0.22), 84, False)
    carton((-1.28, 0.42, z), (0.36, 0.28, 0.17), 95, False, col=BOX2)
    obj(*tube([(-1.36, 0.12, z + 0.05), (-1.22, 0.25, z + 0.05)], 0.035, 10), PAPER)
    stack((-1.3, -0.8, 1.36), 7, rng, (0.24, 0.18))
    carton((-1.28, -0.45, 1.36), (0.30, 0.26, 0.20), 92, True, R0(4))
    shelf((1.33, 0.88, 0), 0.75, 0.78, 0.28, 2, 12, -90)
    obj(
        *T(
            lathe([(0.075, 0), (0.09, 0.02), (0.092, 0.09), (0.06, 0.135), (0.03, 0.14), (0.03, 0.15), (0.012, 0.155), (0.012, 0.17), (0.001, 0.17)], 20),
            (1.30, 1.02, 0.80),
        ),
        "#a9483b",
    )
    MARKS.append(line([(1.30, 1.02 + 0.075 * math.cos(t), 0.90 + 0.12 * math.sin(t)) for t in np.linspace(0.1, 3.04, 14)], 1.0, taper=False))
    stack((1.32, 0.72, 0.80), 6, rng, (0.16, 0.2))
    fan((1.10, 0.62, 0), -35)
    bx((X1 - 0.02, 0.0, 1.72), (0.02, 1.1, 0.07), WOOD)
    for i, (y, col, s) in enumerate(
        ((0.42, "#6d7466", (0.42, 0.85)), (0.12, "#8d6a52", (0.40, 0.95)), (-0.2, "#c2b18c", (0.36, 0.62)), (-0.45, "#54666a", (0.40, 0.80)))
    ):
        coat((X1 - 0.02, y, 1.70), s, col, i + 2, -90)
    # floor clutter
    carton((1.12, -0.30, 0), (0.42, 0.34, 0.30), 12, True, R0(2))
    carton((1.16, -0.78, 0), (0.36, 0.32, 0.24), -10, False)
    carton((1.14, -0.78, 0.25), (0.30, 0.26, 0.18), 8, True, R0(8), BOX2)
    stack((-0.98, -0.15, 0), 9, rng, (0.26, 0.19))
    stack((-0.92, -0.55, 0), 6, rng, (0.24, 0.2))
    stack((-0.70, -0.02, 0), 4, rng, (0.22, 0.16))
    stack((0.86, 0.02, 0), 5, rng, (0.23, 0.17))
    stack((0.92, -1.25, 0), 7, rng, (0.26, 0.2))
    stack((-1.05, -1.25, 0), 8, rng, (0.27, 0.2))
    papers((-0.25, -0.35, 0), 6, rng, 0.38)
    papers((0.45, -0.55, 0), 6, rng, 0.32)
    papers((0, -1.2, 0), 5, rng, 0.5)
    for i in range(9):
        r = R0(50 + i)
        x, y = r.uniform(-0.55, 0.8), r.uniform(-1.1, 0.02)
        v, f = lathe([(0.001, -0.03), (0.026, -0.02), (0.034, 0), (0.025, 0.022), (0.001, 0.03)], 7)
        obj(v + r.normal(0, 0.007, v.shape) + V(x, y, 0.03), f, PAPER)
    bx((0.02, 0.92, 0.035), (0.62, 0.55, 0.07), "#7c6f8b", 4)  # floor cushion
    plant((0.62, 1.33, 0.64), 0.8, 3, n=12)
    plant((-0.50, 1.35, 0.64), 0.62, 6, "#d8cbb0", 10, 1)
    # posters: blank taped sheets
    for x, z, w, h, a in ((-1.02, 1.62, 0.24, 0.33, -3), (-0.82, 1.18, 0.17, 0.22, 4), (1.08, 1.75, 0.26, 0.34, 2), (1.12, 1.33, 0.20, 0.15, -5)):
        obj(*T(cube(w, 0.004, h), (x, Y1 - 0.006, z), rot((0, 1, 0), a)), str(rng.choice([PAPER, "#cfc3a4", "#b9c0aa"])))


def ox(c, s, col, **k):
    return obj(*T(cube(*s), c), mat(col, idx=60))


def outside():
    """what the window shows"""
    ox((-1.6, 5.2, 0.6), (2.6, 0.3, 5.6), "#cbbf9f")
    ox((1.9, 7.5, 0.0), (2.6, 0.3, 4.6), "#b8b79e")
    ox((0.4, 10, -1), (3.6, 0.3, 3.6), "#d3c6a4")
    for x in np.arange(-2.7, -0.4, 0.62):
        for z in (0.2, 1.35, 2.5):
            ox((x, 5.02, z), (0.36, 0.05, 0.62), "#75888a")
            ox((x, 5.0, z - 0.36), (0.46, 0.10, 0.05), "#a79a7b")
    for x in (1.2, 1.9, 2.6):
        for z in (-0.2, 0.9):
            ox((x, 7.3, z), (0.42, 0.05, 0.6), "#75888a")
    for x, z in ((-1.9, 3.6), (2.2, 2.55)):
        obj(*T(lathe([(0.38, 0), (0.40, 0.75), (0.1, 0.92)], 18), (x, 5.4 if x < 0 else 7.6, z)), mat("#a7b0ae", idx=60))
    for k in range(3):
        MARKS.append(line([(-4 + 8 * q, 4.2 + 0.5 * k, 2.0 - 0.25 * k - 0.5 * (4 * q * (1 - q)) * 0.7) for q in np.linspace(0, 1, 24)], 0.7, taper=False))


def door(c, col, open_deg=0, seed=0, dyn=None, name="door", plant_=True):
    """in the wall x=c[0], faces +X; hinge at the far side; returns nothing. moving doors go through dyn"""
    x, y, _ = c
    w, h = 0.86, 2.02
    put = (lambda n, vf, m: dyn.put(name + n, *vf, mat(m), False)) if dyn is not None else (lambda n, vf, m: obj(*vf, m))
    M = RZ(-open_deg)
    H = V(x - 0.03, y + w / 2, 0)  # hinge, opens into the flat (towards -X)
    P = lambda c0, s: T(cube(*s), H + M @ V(*c0), M)
    put("p", P((0, -w / 2, h / 2), (0.045, w - 0.02, h - 0.02)), col)
    k = tuple(np.array(rgb(col)) * 0.86)
    for i, (z, hh) in enumerate(((0.42, 0.56), (1.0, 0.36), (1.56, 0.52))):
        put("q%d" % i, P((0.026, -w / 2, z), (0.012, w - 0.24, hh)), k)
    for i in range(5):
        put("b%d" % i, P((0.036, -w / 2 - 0.22 + 0.11 * i, 1.56), (0.014, 0.018, 0.50)), col)
    put(
        "h",
        T(lathe([(0.022, 0), (0.022, 0.03), (0.034, 0.035), (0.034, 0.065), (0.001, 0.07)], 14), H + M @ V(0.02, -w + 0.09, 1.0), M @ rot((0, 1, 0), 90)),
        "#b5a26a",
    )
    put("k", P((0.025, -w + 0.09, 1.14), (0.012, 0.05, 0.09)), "#8d8468")


def corridor():
    """runs along +Y; doors in the wall x=-.75, railing at x=.75"""
    rng = R0(21)
    L0, L1 = -3.2, 9.0
    H = 2.55
    DY = (0.6, 3.3, 6.0)
    x = -0.75
    w = 0.98
    bx((0, (L0 + L1) / 2, -0.03), (1.7, L1 - L0, 0.06), "#b7aa8f")
    specks(420, rng, -0.72, 0.72, -1.2, 7.5)
    ys = [L0] + [q for d in DY for q in (d - w / 2 + 0.02, d + w / 2 - 0.02)] + [L1]
    for i in range(0, len(ys), 2):
        a, b = ys[i], ys[i + 1]
        obj(*T(cube(0.12, b - a, H), (x - 0.06, (a + b) / 2, H / 2)), WALL, oid=2)
        obj(*T(cube(0.014, b - a, 0.95), (x + 0.004, (a + b) / 2, 0.475)), WALL2, oid=3)
        obj(*T(cube(0.03, b - a, 0.03), (x + 0.006, (a + b) / 2, 0.965)), "#6f8379", oid=4)
    for d, c in zip(DY, ("#5f7f80", "#8a6548", "#a55a4b")):
        bx((x - 0.06, d, 2.32), (0.12, w, 0.5), WALL)
        for yy in (d - w / 2 + 0.03, d + w / 2 - 0.03):
            bx((x + 0.0, yy, 1.04), (0.16, 0.07, 2.08), "#6b5a49")
        bx((x + 0.0, d, 2.08), (0.16, w, 0.07), "#6b5a49")
        bx((x - 0.02, d, 0.012), (0.18, w - 0.1, 0.03), "#8f8a78")
    # ceiling, beams, lamp, pipes, meters
    bx((0, (L0 + L1) / 2, H + 0.05), (1.7, L1 - L0, 0.1), "#a9b0a0")
    for yy in (-1.0, 1.95, 4.65, 7.4):
        bx((0, yy, H - 0.08), (1.62, 0.16, 0.18), "#9da795")
    for yy in (0.5, 3.3, 6.0):
        obj(*T(lathe([(0.12, 0), (0.13, -0.03), (0.10, -0.09), (0.001, -0.11)], 20), (0, yy, H)), "#f1e6c6")
    cable([(x + 0.03, yy, 2.35 + 0.02 * math.sin(yy * 3)) for yy in np.arange(L0, L1, 0.5)], 0.011, "#7d8a80")
    cable([(x + 0.03, yy, 2.28) for yy in np.arange(L0, L1, 0.5)], 0.018, "#a2a891")
    cable([(x + 0.03, yy, 2.22 + 0.03 * math.sin(yy * 2 + 1)) for yy in np.arange(L0, L1, 0.5)], 0.007)
    for yy in (1.45, 1.95, 4.2, 4.65, 6.85):
        bx((x + 0.05, yy, 1.72), (0.10, 0.22, 0.30), "#c5bda2")
        obj(*T(lathe([(0.07, 0), (0.07, 0.02), (0.001, 0.021)], 18), (x + 0.10, yy, 1.77), rot((0, 1, 0), 90)), "#e9e0c8")
        MARKS.append(line([(x + 0.125, yy - 0.03, 1.75), (x + 0.125, yy + 0.02, 1.80)], 0.5))
        cable([(x + 0.05, yy, 1.87), (x + 0.04, yy + 0.02, 2.05), (x + 0.03, yy, 2.26)], 0.006)
    cracks(20, rng, lambda u, v: (x + 0.002, -1 + 8.5 * u, 1.1 + 1.1 * v))
    cracks(10, rng, lambda u, v: (x + 0.013, -1 + 8.5 * u, 0.2 + 0.7 * v))
    # shoe racks and doorstep things
    rack((x + 0.17, 1.42, 0), 5)
    rack((x + 0.17, 4.18, 0), 6)
    rack((x + 0.17, 6.92, 0), 8)
    for yy, a, s in ((-0.35, 0, 1.0), (1.92, 1, 1.15), (2.35, 0, 0.8), (4.98, 0, 0.55), (7.3, 1, 1.2)):
        plant((x + 0.17, yy, 0), s, int(yy * 10) % 50 + 1, str(rng.choice(["#b0694c", "#cdbfa1", "#6f8a87"])), 18, a)
    umb((x + 0.10, 1.02, 0), "#5a4a5e", 4)
    umb((x + 0.09, 3.82, 0), "#3f4a4e", 3)
    umb((x + 0.12, 3.90, 0), "#a3543f", -5)
    carton((x + 0.22, -0.95, 0), (0.36, 0.34, 0.30), 94, False)
    carton((x + 0.22, -0.95, 0.31), (0.30, 0.28, 0.2), 80, True, R0(5), BOX2)


def rail():
    rng = R0(33)
    L0, L1 = -3.2, 9.0
    bx((0.80, (L0 + L1) / 2, 0.22), (0.10, L1 - L0, 0.44), "#a9ab95")
    bx((0.80, (L0 + L1) / 2, 0.455), (0.14, L1 - L0, 0.035), "#8f9382")
    for z in (1.08, 0.80):
        bx((0.80, (L0 + L1) / 2, z), (0.045 if z > 1 else 0.02, L1 - L0, 0.035 if z > 1 else 0.02), "#5f7a6b")
    for yy in np.arange(L0 + 0.2, L1, 0.17):
        bx((0.80, yy, 0.77), (0.016, 0.016, 0.60), "#5f7a6b")
    for yy, s, k in ((-0.6, 0.9, 0), (0.1, 0.75, 1), (0.42, 0.9, 0), (1.5, 0.8, 0), (2.5, 0.9, 1), (3.9, 0.85, 0), (4.4, 0.8, 1), (5.6, 0.9, 0)):
        plant((0.80, yy, 0.47), s, int(yy * 7) % 40 + 3, str(rng.choice(["#b0694c", "#cdbfa1", "#6f8a87", "#8d6a52"])), 14, k)
    bike((0.56, 2.05, 0))


def rack(c, seed):
    rng = R0(seed)
    c = V(*c)
    for yy in (-0.24, 0.24):
        bx(c + V(0, yy, 0.21), (0.26, 0.02, 0.42), WOOD)
    for z in (0.05, 0.23, 0.42):
        bx(c + V(0, 0, z), (0.27, 0.52, 0.016), WOOD2)
    for z in (0.058, 0.238, 0.428):
        for yy in (-0.155, 0.0, 0.155):
            if rng.random() < 0.88:
                shoe(c + V(0.02, yy - 0.033, z), rng)
                shoe(c + V(0.02, yy + 0.033, z), rng, same=True)


_sc = ["#54453b"]


def shoe(c, rng, same=False):
    if not same:
        _sc[0] = str(rng.choice(["#54453b", "#8d5a44", "#5f7377", "#d9cbad", "#3f4346", "#7c8a6a"]))
    B = []
    for u in np.linspace(0, 1, 7):
        B.append((u, 0.028 * (0.75 + 0.5 * math.sin(u * 3.0)), 0.075 - 0.035 * u if u < 0.45 else 0.058 - 0.04 * (u - 0.45) / 0.55))
    v = []
    f = []
    for u, w, h in B:
        x = -0.11 + 0.22 * u
        v += [(x, -w, 0), (x, -w * 0.8, h), (x, w * 0.8, h), (x, w, 0)]
    for i in range(6):
        a = 4 * i
        f += [(a, a + 4, a + 5, a + 1), (a + 1, a + 5, a + 6, a + 2), (a + 2, a + 6, a + 7, a + 3)]
    f += [(0, 1, 2, 3), (24, 27, 26, 25)]
    obj(np.array(v) * V(1, 0.95, 1) + c, f, _sc[0])
    bx(c + V(-0.065, 0, 0.074), (0.075, 0.028, 0.012), "#2f2a2b")


def umb(c, col, a):
    c = V(*c)
    M = rot((0, 1, 0), -7) @ rot((1, 0, 0), a)
    obj(*T(lathe([(0.006, 0), (0.008, 0.08), (0.034, 0.35), (0.026, 0.62), (0.008, 0.70)], 9), c, M), col)
    obj(*tube([c + M @ V(0, 0, 0.68), c + M @ V(0, 0, 0.80), c + M @ V(0.0, 0.02, 0.83), c + M @ V(0, 0.05, 0.825), c + M @ V(0, 0.06, 0.79)], 0.008, 7), WOOD2)


def bike(c):
    c = V(*c)
    r = 0.31
    col = "#5f7f80"
    A, B = c + V(0, -0.50, r), c + V(0, 0.50, r)
    for h in (A, B):
        obj(*tube([h + V(0, r * math.cos(t), r * math.sin(t)) for t in np.linspace(0, 6.283, 36)], 0.016, 8, False), "#3d3a3b", True)
        MARKS.append(line([h + V(0, (r - 0.03) * math.cos(t), (r - 0.03) * math.sin(t)) for t in np.linspace(0, 6.283, 36)], 0.35, taper=False))
        for i in range(12):
            t = i * np.pi / 6
            MARKS.append(line([h, h + V(0, (r - 0.02) * math.cos(t), (r - 0.02) * math.sin(t))], 0.25, taper=False))
    s, p, k = c + V(0, -0.18, 0.78), c + V(0, -0.08, 0.30), c + V(0, 0.36, 0.80)
    for a, b in ((A, p), (A, s), (p, s), (p, k), (s * 0.92 + p * 0.08, k), (k, B)):
        obj(*tube([a, b], 0.015, 8), col)
    obj(*tube([k, k + V(0, -0.03, 0.16)], 0.012, 8), "#b5b5a5")
    obj(*tube([k + V(-0.24, -0.12, 0.17), k + V(-0.12, -0.03, 0.18), k + V(0.12, -0.03, 0.18), k + V(0.24, -0.12, 0.17)], 0.012, 8), "#b5b5a5")
    obj(*T(cube(0.13, 0.25, 0.05, 0.8), s + V(0, -0.02, 0.05)), "#4a3a33")
    b = k + V(0, 0.17, 0.03)
    obj(*T(cube(0.30, 0.24, 0.02), b - V(0, 0, 0.11)), "#a08a5c")
    for q, z in (
        ((0, -0.12, 0), (0.30, 0.01, 0.22)),
        ((0, 0.12, 0), (0.30, 0.01, 0.22)),
        ((-0.15, 0, 0), (0.01, 0.24, 0.22)),
        ((0.15, 0, 0), (0.01, 0.24, 0.22)),
    ):
        obj(*T(cube(*z), b + V(*q)), "#b49c69")


def rooftops():
    rng = R0(5)
    for i in range(16):
        y = -3 + rng.uniform(0, 1) * 0.9 + i * 1.0
        d = rng.uniform(5, 11)
        h = rng.uniform(0.2, 2.0)
        bx((d, y, h - 3), (1.8, rng.uniform(1.2, 2.2), 6), str(rng.choice(["#cbbf9f", "#b8b79e", "#d3c6a4", "#a8b0a0"])))
        if rng.random() < 0.6:
            obj(*T(lathe([(0.30, 0), (0.31, 0.6), (0.08, 0.72)], 16), (d - 0.3, y, h)), "#a7b0ae")
        for k in range(2):
            bx((d - 0.92, y - 0.4 + 0.7 * k, h - 0.7), (0.04, 0.32, 0.5), "#75888a")
    bx((18, 20, -1.0), (3, 40, 6), "#cfc6ab")


def flat_inside(y=3.3):
    """what shows behind an open door"""
    x = -0.75
    c = "#8d8a70"
    bx((x - 1.9, y, 1.3), (0.1, 3.2, 2.7), "#a39a78")
    bx((x - 1.0, y - 1.3, 1.3), (1.9, 0.1, 2.7), c)
    bx((x - 1.0, y + 1.3, 1.3), (1.9, 0.1, 2.7), c)
    bx((x - 1.0, y, -0.02), (1.9, 2.7, 0.05), "#94714f")
    bx((x - 1, y, 2.6), (1.9, 2.7, 0.1), "#8b8a75")
    shelf((x - 1.70, y - 0.40, 0.0), 0.9, 1.75, 0.28, 4, 31, 90)
    bx((x - 1.6, y + 0.62, 0.42), (0.55, 0.9, 0.84), "#7d8f86")
    bx((x - 1.6, y + 0.62, 0.86), (0.60, 0.95, 0.04), WOOD2)
    for i, (dy, r, h, k) in enumerate(((0.45, 0.12, 0.14, "#a9483b"), (0.80, 0.10, 0.10, "#6f8a87"))):
        obj(
            *T(
                lathe([(r * 0.9, 0), (r, 0.02), (r, h), (r * 1.05, h + 0.01), (0.02, h + 0.035), (0.018, h + 0.06), (0.001, h + 0.06)], 20),
                (x - 1.55, y + dy, 0.88),
            ),
            k,
        )
    for i in range(5):
        obj(*tube([(x - 1.82, y + 0.35 + 0.13 * i, 1.62), (x - 1.80, y + 0.35 + 0.13 * i, 1.36)], 0.008, 6), "#c9c2ad")
        obj(*T(lathe([(0.045, 0), (0.05, 0.012), (0.001, 0.013)], 14), (x - 1.80, y + 0.35 + 0.13 * i, 1.31), rot((0, 1, 0), 90)), "#c9c2ad")
    bx((x - 1.82, y + 0.6, 1.63), (0.03, 0.8, 0.03), WOOD)
    cable([(x - 0.95, y + 0.1, 2.55), (x - 0.95, y + 0.1, 2.05)], 0.005)
    obj(*T(lathe([(0.03, 0.12), (0.05, 0.11), (0.17, 0), (0.16, 0)], 24, False), (x - 0.95, y + 0.1, 1.93)), "#d9b45c")
    plant((x - 1.6, y + 1.0, 0.88), 0.8, 14, n=12)


def alley():
    """house wall with a ledge along X; ledge top at z=0, wall at y=.24"""
    rng = R0(17)
    X0, X1 = -2.2, 9.5
    bx(((X0 + X1) / 2, 0.34, 0.6), (X1 - X0, 0.2, 5), "#c5b999")
    bx(((X0 + X1) / 2, 0.12, -0.06), (X1 - X0, 0.28, 0.12), "#a9a58c")
    bx(((X0 + X1) / 2, 0.13, -0.14), (X1 - X0, 0.22, 0.05), "#918f7b")
    for i in range(170):  # tiles showing where plaster is worn
        x = rng.uniform(X0, X1)
        z = round(rng.uniform(-1.4, 2.2) / 0.09) * 0.09
        obj(*T(cube(0.17, 0.012, 0.075), (round(x / 0.19) * 0.19, 0.236, z)), str(rng.choice(["#b9ab88", "#d0c3a2", "#aeb09a"])))
    cracks(34, rng, lambda u, v: (X0 + (X1 - X0) * u, 0.238, -1.2 + 3.4 * v), 0.4)
    for i, x in enumerate((-1.2, 1.3, 3.7, 6.3, 8.7)):  # windows with old iron grilles
        w, h = 1.05, 0.95
        z = 0.95
        bx((x, 0.23, z), (w + 0.12, 0.05, h + 0.12), "#6b5a49")
        bx((x, 0.21, z), (w, 0.04, h), "#6f8285")
        bx((x, 0.19, z), (0.04, 0.04, h), "#5f7a6b")
        for k in range(8):
            bx((x - w / 2 + 0.075 + 0.128 * k, 0.10, z), (0.014, 0.014, h + 0.1), "#5f7a6b")
        for k in (-0.45, 0, 0.45):
            bx((x, 0.10, z + k * h), (w + 0.05, 0.016, 0.02), "#5f7a6b")
        bx((x, 0.05, z + h / 2 + 0.20), (w + 0.4, 0.55, 0.03), "#8fa39a", M=rot((1, 0, 0), 14))
    for x in (0.12, 5.0, 7.55):  # air conditioners
        bx((x, 0.02, 0.95), (0.72, 0.32, 0.52), "#cfc8b0")
        obj(*T(lathe([(0.19, 0), (0.19, 0.02), (0.001, 0.021)], 26), (x - 0.08, -0.14, 0.95), rot((1, 0, 0), 90)), "#8e9284")
        for r in (0.17, 0.12, 0.07):
            MARKS.append(line([(x - 0.08 + r * math.cos(t), -0.163, 0.95 + r * math.sin(t)) for t in np.linspace(0, 6.283, 30)], 0.35, taper=False))
        for k in range(6):
            MARKS.append(line([(x + 0.17, -0.143, 0.78 + 0.065 * k), (x + 0.33, -0.143, 0.78 + 0.065 * k)], 0.4, taper=False))
        cable([(x + 0.3, 0.1, 0.8), (x + 0.42, 0.2, 0.45), (x + 0.38, 0.21, 0.1), (x + 0.40, 0.21, -1.2)], 0.02, "#b5ad92")
    for x in (2.35, 5.62):
        obj(*tube([(x, 0.20, -1.5), (x, 0.20, 3)], 0.035, 10), "#8fa39a")
        [bx((x, 0.2, z), (0.10, 0.08, 0.03), "#6b7a72") for z in (-0.6, 0.45, 1.7)]
    for x, s, k in ((-0.45, 0.8, 0), (3.15, 0.75, 1), (4.42, 0.8, 0), (7.0, 0.8, 0), (8.1, 0.75, 1)):
        plant((x, 0.185, 0.0), s * 0.85, int(x * 9) % 31, str(rng.choice(["#b0694c", "#cdbfa1", "#6f8a87"])), 12, k)
    # washing poles in front
    for y, z in ((-1.05, 1.42),):
        obj(*tube([(X0, y, z), (X1, y, z)], 0.014, 8), "#b7c0ae")
    for i, (x, s, c) in enumerate(
        (
            (0.4, (0.55, 0.62), "#7c93a0"),
            (1.7, (0.42, 0.75), "#d9cbad"),
            (3.3, (0.60, 0.55), "#a3543f"),
            (4.6, (0.40, 0.80), "#6d7f5e"),
            (6.4, (0.55, 0.65), "#c9a35c"),
            (7.5, (0.45, 0.7), "#8d8a9c"),
        )
    ):
        coat((x, -1.05, 1.42), s, c, i + 11)
