"""Built-in 3D props. Each function builds one object, centred near the origin, facing -Y, about 3 units wide.

@prop says how it is filmed:
  mode "sway"  build once, rock left and right (the renderer plays it back and forth on the beat)
  mode "play"  rebuilt for every frame with u from 0 to 1 (a lid opening, a button being pressed)
  mode "still" one picture
  window       function(root) -> four world points (top-left, top-right, bottom-right, bottom-left) of a screen;
               the film draws a live face, number or text into it
A film adds its own in <film>/props.py with the same decorator."""

from .kit import *
from .kit import mesh

PROPS = {}


def prop(
    mode="sway", size=(980, 1000), frames=10, amp=11, tilt=5, base=0, lens=88, ty=0.0, z=1.2, dist=13, window=None
):
    def add(fn):
        PROPS[fn.__name__] = dict(
            fn=fn,
            mode=mode,
            size=size,
            frames=1 if mode == "still" else frames,
            amp=amp,
            tilt=tilt,
            base=base,
            lens=lens,
            ty=ty,
            z=z,
            dist=dist,
            window=window,
        )
        return fn

    return add


def plane(name, corners):
    """window helper: corners given in the local space of the object whose name starts with `name`"""

    def f(root):
        ob = root if name is None else next(o for o in bpy.data.objects if o.name.startswith(name))
        bpy.context.view_layer.update()
        return [ob.matrix_world @ V(c) for c in corners]

    return f


SUN, SKY = "#f5c518", "#5bb8d6"
POSES = {
    "tada": [
        (1, (1.75, -0.1, -0.15), (1.85, -0.25, 0.62), (0, R(28), 0), "open"),
        (-1, (-1.75, -0.1, -0.15), (-1.85, -0.25, 0.62), (0, R(-28), 0), "open"),
    ],
    "point": [
        (1, (1.7, -0.1, -0.2), (1.72, -0.3, 0.65), (0, R(12), 0), "point"),
        (-1, (-1.75, -0.05, -0.62), (-1.28, -0.55, -0.72), (R(35), R(75), 0), "fist"),
    ],
    "thumb": [
        (1, (1.85, -0.1, -0.75), (1.98, -0.85, 0.02), (0, R(-90), 0), "thumb"),
        (-1, (-1.8, -0.1, -0.5), (-1.32, -0.5, -0.62), (R(35), R(75), 0), "fist"),
    ],
    "clap": [
        (1, (1.6, -0.7, -1.0), (0.42, -1.35, -0.82), (0, R(-28), R(-70)), "open"),
        (-1, (-1.6, -0.7, -1.0), (-0.42, -1.35, -0.82), (0, R(28), R(70)), "open"),
    ],
}

SCREEN = (1.62, 1.16)
SCR_Z = 0.24
SCR_Y = -0.90


HOST_SCREEN = plane(None, [(-0.81, -0.79, 0.82), (0.81, -0.79, 0.82), (0.81, -0.79, -0.34), (-0.81, -0.79, -0.34)])


@prop(size=(980, 1000), lens=88, ty=0.1, window=HOST_SCREEN)
def host(pose="tada", shell="#f3e4c3", trim="#ee5a2a", accent="#ffb21e", antenna=True):
    """the show's host: an old television with arms. pose: tada | point | thumb | clap. Its face is drawn by the film."""
    root = empty("host")
    shell, trim, dark, acc = hexc(shell), hexc(trim), hexc("#2b1b24"), hexc(accent)
    S = mat("shell", shell, rough=0.34, coat=0.35)
    T = mat("trim", trim, rough=0.28, coat=0.5)
    D = mat("dark", dark, rough=0.35, coat=0.3)
    A = mat("acc", acc, rough=0.3, coat=0.5)
    W = mat("glove", (0.92, 0.92, 0.95), rough=0.55)
    G = mat("arm", hexc("#3a2a36"), rough=0.45)
    M = mat("metal", hexc("#d8dbe6"), metal=1, rough=0.22)
    rbox((2.35, 1.55, 2.05), 0.30, S, root, seg=8)
    rbox((1.95, 0.5, 1.65), 0.28, S, root, loc=(0, 0.85, 0), seg=6)  # body + rear tube hump
    # trim ring round the front
    ring = solid([rrect(2.06, 1.50, 0.24, cz=0), rrect(1.80, 1.30, 0.18, cw=False)], 0.05, 0.03, T)
    ring.parent = root
    ring.location = (0, -0.80, SCR_Z)
    inner = solid([rrect(1.84, 1.34, 0.20), rrect(1.60, 1.14, 0.16, cw=False)], 0.03, 0.02, D)
    inner.parent = root
    inner.location = (0, -0.795, SCR_Z)

    # bulging CRT glass
    def glass(b):
        n = 24
        w, h = SCREEN
        vs = []
        for j in range(n + 1):
            for i in range(n + 1):
                u, v = 2 * i / n - 1, 2 * j / n - 1
                vs.append(b.verts.new((u * w / 2, -0.075 * (1 - u * u) * (1 - v * v) - 0.0, v * h / 2)))
        for j in range(n):
            for i in range(n):
                b.faces.new(
                    (
                        vs[j * (n + 1) + i],
                        vs[j * (n + 1) + i + 1],
                        vs[(j + 1) * (n + 1) + i + 1],
                        vs[(j + 1) * (n + 1) + i],
                    )
                )

    gl = mesh("glass", glass, mat("glass", hexc("#120a14"), rough=0.10, coat=1, spec=0.5), root)
    gl.location = (0, -0.79, SCR_Z)
    # lower control strip
    z = -0.74
    rbox((0.78, 0.06, 0.075), 0.03, D, root, loc=(-0.42, -0.775, z + 0.05))
    rbox((0.70, 0.04, 0.02), 0.0, mat("slot", (0.0, 0.0, 0.0), rough=0.9), root, loc=(-0.42, -0.803, z + 0.055))
    rbox((0.20, 0.05, 0.05), 0.02, A, root, loc=(-0.42, -0.79, z - 0.085))
    for i in range(6):
        rbox((0.035, 0.05, 0.16), 0.012, D, root, loc=(0.17 + i * 0.065, -0.772, z))
    for i, mm in enumerate((T, A)):
        cyl(0.085, 0.10, mm, root, loc=(0.70 + i * 0.22, -0.80, z), rot=(R(90), 0, 0), bev=0.025)
        rbox((0.018, 0.03, 0.07), 0.004, D, root, loc=(0.70 + i * 0.22, -0.855, z + 0.03))
    ball(0.03, mat("led", hexc("#58ff6a"), emit=4), root, loc=(-0.90, -0.775, z - 0.085))
    # handle + antenna
    tube(
        [(-0.55, 0, 0.98), (-0.55, 0, 1.32), (-0.3, 0, 1.36), (0.3, 0, 1.36), (0.55, 0, 1.32), (0.55, 0, 0.98)],
        0.075,
        T,
        root,
    )
    if antenna:
        tube([(0.80, 0.1, 1.0), (0.86, 0.1, 1.35), (1.02, 0.1, 1.72)], 0.025, M, root)
        ball(0.10, T, root, loc=(1.03, 0.1, 1.78))
    # legs
    for sx in (-1, 1):
        cyl(0.13, 0.35, G, root, loc=(0.55 * sx, -0.05, -1.15), bev=0.02)
        blob(
            [((0.55 * sx, -0.02, -1.38), (0.24, 0.24, 0.17)), ((0.55 * sx, -0.24, -1.42), (0.25, 0.30, 0.14))],
            T,
            root,
            voxel=0.03,
        )
    for a in POSES[pose]:
        arm(root, *a[:1], *a[1:], G, W)
    return root


@prop(size=(860, 900), frames=8, amp=9, tilt=4, lens=92, ty=-0.35, z=0.8)
def cat(mouth=0.0):
    """a satisfied customer. mouth 0..1 opens it; use talk to switch between closed and open"""
    root = empty("cat")
    O = mat("fur", hexc("#f39a35"), rough=0.5, coat=0.15)
    C = mat("cream", hexc("#fff0d8"), rough=0.55)
    ST = mat("stripe", hexc("#b9560f"), rough=0.5)
    K = mat("k", (0.015, 0.01, 0.015), rough=0.12, coat=1)
    W = mat("w", (1, 1, 1), emit=0.7)
    P = mat("pink", hexc("#ff8f93"), rough=0.4)
    blob(
        [((0, 0.05, -0.75), (0.78, 0.62, 0.80)), ((0, -0.02, -0.2), (0.55, 0.48, 0.5))], O, root, voxel=0.045, smooth=10
    )  # body
    blob([((0, -0.36, -0.62), (0.45, 0.36, 0.58))], C, root, voxel=0.04)  # bib
    h = empty("head", root, (0, -0.10, 0.55))
    blob(
        [
            ((0, 0, 0), (0.88, 0.70, 0.70)),
            ((-0.42, -0.16, -0.18), (0.42, 0.42, 0.36)),
            ((0.42, -0.16, -0.18), (0.42, 0.42, 0.36)),
        ],
        O,
        h,
        voxel=0.045,
        smooth=10,
    )
    blob(
        [
            ((-0.16, -0.56, -0.22), (0.24, 0.19, 0.17)),
            ((0.16, -0.56, -0.22), (0.24, 0.19, 0.17)),
            ((0, -0.50, -0.34), (0.22, 0.20, 0.14)),
        ],
        C,
        h,
        voxel=0.03,
    )
    for sx in (-1, 1):
        e = mesh(
            "ear",
            lambda b: bmesh.ops.create_cone(b, cap_ends=True, segments=4, radius1=0.34, radius2=0.03, depth=0.58),
            O,
            h,
        )
        e.location = (0.52 * sx, 0, 0.70)
        e.rotation_euler = (0, R(18 * sx), R(45))
        e.scale = (1, 0.62, 1)
        k = e.modifiers.new("s", "SUBSURF")
        k.levels = 3
        k.render_levels = 3
        e2 = mesh(
            "ear2",
            lambda b: bmesh.ops.create_cone(b, cap_ends=True, segments=4, radius1=0.22, radius2=0.02, depth=0.40),
            P,
            h,
        )
        e2.location = (0.51 * sx, -0.13, 0.68)
        e2.rotation_euler = (0, R(18 * sx), R(45))
        e2.scale = (1, 0.5, 1)
        k = e2.modifiers.new("s", "SUBSURF")
        k.levels = 3
        k.render_levels = 3
        ball(0.185, K, h, loc=(0.36 * sx, -0.60, 0.06), scale=(0.9, 0.45, 1.12))
        ball(0.055, W, h, loc=(0.36 * sx - 0.05, -0.685, 0.14), scale=(1, 0.4, 1))
        ball(0.026, W, h, loc=(0.36 * sx + 0.06, -0.68, -0.02), scale=(1, 0.4, 1))
        for j in (-1, 0, 1):
            tube(
                [
                    (0.30 * sx, -0.66, -0.22 + 0.03 * j),
                    (0.62 * sx, -0.72, -0.20 + 0.07 * j),
                    (0.98 * sx, -0.62, -0.18 + 0.14 * j),
                ],
                0.010,
                W if 0 else mat("wh", (0.95, 0.95, 0.9), rough=0.4),
                h,
            )
        for j in range(2):
            tube(
                [(0.84 * sx, -0.18, 0.02 - 0.17 * j), (0.70 * sx, -0.44, 0.0 - 0.17 * j)],
                0.045,
                ST,
                h,
                radii=[0.4, 1.1],
            )
        blob([((0.30 * sx, -0.62, -1.42), (0.23, 0.30, 0.16))], C, root, voxel=0.03)
        blob([((0.62 * sx, -0.05, -1.25), (0.36, 0.48, 0.30))], O, root, voxel=0.04)
        blob(caps((0.40 * sx, -0.30, -0.35), (0.30 * sx, -0.52, -1.25), 0.17, 8), O, root, voxel=0.035)
    for j in (-1, 0, 1):
        tube([(0.16 * j, -0.53, 0.52), (0.13 * j, -0.62, 0.30)], 0.05, ST, h, radii=[0.5, 1.1])
    ball(0.075, P, h, loc=(0, -0.755, -0.14), scale=(1.15, 0.6, 0.75))
    if mouth > 0:
        ball(
            0.15,
            mat("mo", hexc("#5a0f1c"), rough=0.4),
            h,
            loc=(0, -0.675, -0.37),
            scale=(0.95, 0.45, 0.35 + 1.0 * mouth),
        )
        ball(0.09, P, h, loc=(0, -0.725, -0.40 - 0.06 * mouth), scale=(1, 0.35, 0.7))
    else:
        tube(
            [
                (-0.16, -0.735, -0.27),
                (-0.08, -0.765, -0.315),
                (0, -0.76, -0.25),
                (0.08, -0.765, -0.315),
                (0.16, -0.735, -0.27),
            ],
            0.016,
            K,
            h,
        )
    tube(
        [(0.55, 0.35, -1.25), (1.15, 0.35, -1.2), (1.35, 0.3, -0.7), (1.15, 0.25, -0.25), (1.35, 0.2, 0.02)],
        0.13,
        O,
        root,
        radii=[1, 1, 1, 0.95, 0.8],
    )
    tube(
        [(-0.50, -0.28, 0.10), (-0.30, -0.55, 0.0), (0, -0.62, -0.03), (0.30, -0.55, 0.0), (0.50, -0.28, 0.10)],
        0.055,
        mat("collar", hexc("#e02432"), rough=0.35, coat=0.4),
        root,
    )
    ball(0.11, mat("bell", hexc("#ffcf3a"), metal=1, rough=0.2), root, loc=(0, -0.68, -0.12))
    return root


@prop(mode="play", size=(1000, 1240), frames=16, lens=66, ty=0.7, z=3.2)
def giftbox(u=0.0, inside="18:00"):
    """the lid flies off and something rises out: a desk clock when `inside` is a time, otherwise a golden word"""
    o = u
    root = empty("gift")
    Rr = mat("red", hexc("#e3142e"), rough=0.3, coat=0.5)
    Y = mat("ribbon", hexc("#ffd22e"), rough=0.25, metal=0.5, coat=0.4)
    rbox((2.2, 2.2, 0.08), 0.02, Rr, root, loc=(0, 0, -1.2))
    for a in range(4):
        w = empty("w", root)
        w.rotation_euler = (0, 0, R(90 * a))
        rbox((2.2, 0.08, 1.7), 0.03, Rr, w, loc=(0, -1.06, -0.4))
        rbox((0.42, 0.10, 1.72), 0.02, Y, w, loc=(0, -1.08, -0.4))
    lid = empty("lid", root, (0, 0, 0.5))
    rbox((2.4, 2.4, 0.42), 0.05, Rr, lid, loc=(0, 0, 0.12))
    rbox((0.44, 2.43, 0.45), 0.03, Y, lid, loc=(0, 0, 0.12))
    rbox((2.43, 0.44, 0.45), 0.03, Y, lid, loc=(0, 0, 0.12))
    for sx in (-1, 1):
        tube(
            [(0, 0, 0.36), (0.45 * sx, 0, 0.72), (0.95 * sx, 0, 0.82), (0.95 * sx, 0, 0.38), (0, 0, 0.34)], 0.13, Y, lid
        )
    ball(0.17, Y, lid, loc=(0, 0, 0.40))
    k = o
    lid.location = (1.9 * k * 0.9, 0.8 * k, 0.5 + (3.2 * k - 2.6 * k * k) * 1.25)
    lid.rotation_euler = (R(-30 * k), R(75 * k), R(20 * k))
    c = empty("clock", root, (0, 0, -0.22 + min(1, max(0, (o - 0.12) / 0.6)) ** 0.7 * 1.32))
    if set(inside) <= set("0123456789:"):
        punchclock(c, inside)
    else:
        word = text(inside, "gold", width=2.0, depth=0.12, maxh=1.1)
        word.parent = c
        word.location = (0, -0.3, 0.1)
    return root


SEG = {
    "0": "abcdef",
    "1": "bc",
    "2": "abged",
    "3": "abgcd",
    "4": "fgbc",
    "5": "afgcd",
    "6": "afgedc",
    "7": "abc",
    "8": "abcdefg",
    "9": "abcdfg",
}


def digits(s, par, m, y, z, h=0.42, w=0.22):
    g = 0.11
    adv = lambda c: (0.05 if c == ":" else w) + g
    x = -(sum(map(adv, s)) - g) / 2
    for ch in s:
        a = adv(ch) - g
        x += a / 2
        if ch == ":":
            for dz in (-0.1, 0.1):
                rbox((0.055, 0.03, 0.055), 0.01, m, par, loc=(x - 0.0, y, z + dz))
        else:
            for sg in SEG[ch]:
                dx, dz, sz = {
                    "a": (0, h / 2, (w * 0.8, 0.03, 0.055)),
                    "d": (0, -h / 2, (w * 0.8, 0.03, 0.055)),
                    "g": (0, 0, (w * 0.8, 0.03, 0.055)),
                    "b": (w / 2, h / 4, (0.055, 0.03, h * 0.42)),
                    "c": (w / 2, -h / 4, (0.055, 0.03, h * 0.42)),
                    "f": (-w / 2, h / 4, (0.055, 0.03, h * 0.42)),
                    "e": (-w / 2, -h / 4, (0.055, 0.03, h * 0.42)),
                }[sg]
                rbox(sz, 0.012, m, par, loc=(x + dx, y, z + dz))
        x += a / 2 + g


def punchclock(par, t="18:00"):
    B = mat("pc", hexc("#2f6f6a"), rough=0.3, coat=0.5)
    C = mat("pcc", hexc("#f3e4c3"), rough=0.4, coat=0.3)
    K = mat("pk", (0.012, 0.008, 0.01), rough=0.12, coat=1)
    L = mat("led", hexc("#ff3a1a"), emit=5)
    rbox((1.75, 0.9, 1.35), 0.16, C, par, seg=6)
    rbox((1.5, 0.1, 0.72), 0.08, K, par, loc=(0, -0.44, 0.20))
    digits(t, par, L, -0.50, 0.20)
    rbox((1.1, 0.12, 0.12), 0.03, B, par, loc=(0, -0.45, -0.42))
    rbox((0.86, 0.02, 0.62), 0.01, mat("card", (0.95, 0.93, 0.85), rough=0.8), par, loc=(0, -0.47, -0.62))


@prop(mode="play", size=(1000, 1080), frames=12, lens=82, ty=0.45, z=4.2)
def button(u=0.0):
    """the big red button; a cat paw comes down and presses it"""
    paw = min(1, u / 0.55) ** 1.6
    press = 0 if u < 0.45 else min(1, (u - 0.45) / 0.2)
    root = empty("btn")
    M = mat("base", hexc("#ffc61e"), rough=0.25, metal=0.35, coat=0.6)
    mat("st", hexc("#1c1520"), rough=0.35)
    Rr = mat("dome", hexc("#f0142c"), rough=0.12, coat=1, emit=0.15 + 0.9 * press)
    Mt = mat("mt", hexc("#dfe3ee"), metal=1, rough=0.18)
    cyl(1.75, 0.42, M, root, loc=(0, 0, -0.62), bev=0.10, seg=96)
    cyl(1.42, 0.16, Mt, root, loc=(0, 0, -0.36), bev=0.05, seg=96)
    for i in range(20):
        a = 2 * math.pi * i / 20
        ball(
            0.075,
            mat("b%d" % (i % 2), (1, 0.95, 0.7), emit=6 if (i + int(press > 0)) % 2 else 0.6),
            root,
            loc=(1.60 * math.cos(a), 1.60 * math.sin(a), -0.40),
            seg=16,
        )
    d = empty("d", root, (0, 0, -0.22 * press))
    cyl(1.18, 0.42, Rr, d, loc=(0, 0, -0.10), bev=0.05, seg=96)
    ball(1.18, Rr, d, loc=(0, 0, 0.10), scale=(1, 1, 0.42), seg=64)
    O = mat("fur", hexc("#f39a35"), rough=0.5)
    C = mat("cream", hexc("#fff0d8"), rough=0.55)
    ST = mat("stripe", hexc("#b9560f"), rough=0.5)
    p = empty("paw", root, (0, -0.1, 0.62 + 3.2 * (1 - paw) - 0.22 * press))
    blob(
        [((0, 0, 0.30), (0.52, 0.55, 0.36))]
        + [((x, -0.36, 0.20), (0.20, 0.24, 0.20)) for x in (-0.36, -0.12, 0.12, 0.36)]
        + caps((0, 0.05, 0.45), (0.35, 0.5, 3.2), 0.40, 12),
        O,
        p,
        voxel=0.045,
        smooth=8,
    )
    blob(
        [((x, -0.42, 0.18), (0.17, 0.20, 0.17)) for x in (-0.36, -0.12, 0.12, 0.36)]
        + [((0, -0.30, 0.24), (0.42, 0.28, 0.22))],
        C,
        p,
        voxel=0.035,
        smooth=5,
    )
    for j in range(3):
        z = 1.0 + 0.55 * j
        tube(
            [
                (-0.40 + 0.11 * j * 0.55 + 0.04, -0.05 + 0.09 * j, z),
                (0.05 + 0.1 * j * 0.5, -0.36 + 0.13 * j, z + 0.05),
                (0.45 + 0.1 * j * 0.5, -0.02 + 0.1 * j, z),
            ],
            0.06,
            ST,
            p,
        )
    return root


@prop(mode="play", size=(1000, 1240), frames=8, lens=70, ty=0.55, z=1.0)
def papers(u=0.0, flag="救", seed=4):
    """somebody buried in paperwork, waving a white flag with one character on it. Loop it with "loop": true"""
    wave = u
    root = empty("pm")
    rnd = random.Random(seed)
    ms = [mat("p%d" % i, hexc(c), rough=0.8) for i, c in enumerate(("#ffffff", "#e9e6de", "#d8d6d0", "#f6f2e6"))]
    mat("ink", (0.05, 0.05, 0.06), rough=0.9)
    for cx, cy, n in (
        (-1.15, 0.25, 46),
        (0.1, 0.55, 66),
        (1.2, 0.2, 40),
        (-0.45, -0.55, 24),
        (0.75, -0.65, 18),
    ):
        z = -1.45
        lean = rnd.uniform(-0.0011, 0.0011)
        for i in range(n):
            t = rnd.choice((0.03, 0.045, 0.06, 0.08))
            q = lean * i * i * 0.35
            rbox(
                (1.12 + rnd.uniform(-0.03, 0.03), 1.42, t),
                0.008,
                rnd.choice(ms),
                root,
                loc=(cx + q + rnd.uniform(-0.05, 0.05), cy + rnd.uniform(-0.05, 0.05), z + t / 2),
                rot=(0, rnd.uniform(-0.015, 0.015), rnd.uniform(-0.14, 0.14)),
                seg=2,
            )
            z += t + 0.004
    # sleeve + glove holding a little white flag, sticking out of the pile
    a = empty("a", root, (0.18, -0.25, 1.15))
    a.rotation_euler = (0, R(-14 + 28 * wave), 0)
    tube([(0, 0.1, -1.3), (0, 0.05, -0.6), (0, 0, 0.42)], 0.16, mat("sleeve", hexc("#8c93a8"), rough=0.7), a)
    g = glove(a, mat("g", (0.95, 0.9, 0.86), rough=0.6), "fist", 1, 1.35)
    g.location = (0, 0, 0.42)
    cyl(0.028, 1.5, mat("pole", (0.35, 0.25, 0.18), rough=0.5), a, loc=(-0.02, -0.22, 1.25), bev=0)

    def fl(b):
        n = 14
        vs = [
            [
                b.verts.new((0.02 + 1.05 * i / n, 0.05 * math.sin(i / n * 6 + wave * 4) * i / n, 0.72 * (j / 6)))
                for i in range(n + 1)
            ]
            for j in range(7)
        ]
        for j in range(6):
            for i in range(n):
                b.faces.new((vs[j][i], vs[j][i + 1], vs[j + 1][i + 1], vs[j + 1][i]))

    f = mesh("flag", fl, mat("flag", (0.98, 0.98, 0.98), rough=0.8, emit=0.1), a)
    f.location = (-0.02, -0.22, 1.25)
    pp, w, h = polys(flag, "ChironHeiHK")
    t = solid(pp, 0.004, 0, mat("red", hexc("#d8142a"), rough=0.7), res=0)
    t.parent = a
    k = 0.52
    t.scale = (k, k, k)
    t.location = (0.50, -0.30, 1.61)
    return root


SKIN = ["#f3c49a", "#e8b083", "#f7d3b0", "#d99a6c"]
HAIR = ["#1d1714", "#33241c", "#5a3a22", "#15151c", "#7a4a28"]


@prop(size=(760, 980), frames=8, amp=10, tilt=5, lens=134, ty=-0.24, z=0.9)
def person(
    hood="#2a93c4", skin=0, hair=0, style="mop", pose="cheer", ex="happy", glasses=False, legs=True, hi=1, badge=False
):
    r = empty("p")
    S = mat("skin", hexc(SKIN[skin]), rough=0.5, coat=0.1)
    Hd = mat("hood", hexc(hood), rough=0.6)
    H2 = mat("hair", hexc(HAIR[hair]), rough=0.45, coat=0.2)
    K = mat("k", (0.014, 0.01, 0.014), rough=0.12, coat=1)
    W = mat("w", (1, 1, 1), rough=0.3, emit=0.35)
    P = mat("pk", hexc("#f08a80"), rough=0.6)
    Dk = mat("pants", hexc("#2b2f3f"), rough=0.7)
    vx = 0.035 if hi else 0.055
    blob(
        [
            ((0, 0.02, -0.55), (0.50, 0.38, 0.52)),
            ((0, 0.02, -0.88), (0.52, 0.40, 0.30)),
            ((0, 0.02, -0.22), (0.40, 0.34, 0.25)),
        ],
        Hd,
        r,
        voxel=vx,
        smooth=6,
    )
    blob(
        [
            (
                (0.24 * math.cos(a) * 1.45, 0.06 + 0.24 * math.sin(a) * 1.35, -0.02 + 0.05 * math.sin(a)),
                (0.13, 0.13, 0.11),
            )
            for a in [2 * math.pi * k / 12 for k in range(12)]
        ],
        Hd,
        r,
        voxel=vx,
        smooth=5,
    )
    if badge:
        cyl(
            0.115,
            0.03,
            mat("bd", hexc(SUN), rough=0.3, coat=0.6),
            r,
            loc=(0.20, -0.375, -0.42),
            rot=(R(82), 0, 0),
            bev=0.01,
        )
    for s in (-1, 1):
        tube([(0.09 * s, -0.33, -0.16), (0.10 * s, -0.39, -0.30), (0.09 * s, -0.41, -0.44)], 0.018, W, r)
    h = empty("h", r, (0, -0.03, 0.60))
    ball(0.60, S, h, scale=(1, 0.92, 0.95), seg=48 if hi else 28)
    for s in (-1, 1):
        ball(0.13, S, h, loc=(0.585 * s, 0.0, -0.04), scale=(0.6, 0.8, 1))
    top = [((0, 0.10, 0.22), (0.66, 0.60, 0.50)), ((0, 0.26, -0.05), (0.62, 0.46, 0.52))]
    fr = {
        "mop": [
            ((-0.40, -0.40, 0.30), (0.24, 0.20, 0.17), (0, R(20), 0)),
            ((-0.12, -0.50, 0.34), (0.24, 0.17, 0.17), (0, R(8), 0)),
            ((0.18, -0.49, 0.35), (0.24, 0.17, 0.16), (0, R(-14), 0)),
            ((0.44, -0.36, 0.28), (0.20, 0.20, 0.18), (0, R(-25), 0)),
            ((0.10, 0.0, 0.70), (0.20, 0.22, 0.14)),
            ((-0.22, 0.0, 0.66), (0.18, 0.2, 0.14)),
        ],
        "bob": [
            ((-0.30, -0.46, 0.32), (0.34, 0.18, 0.15), (0, R(22), 0)),
            ((0.30, -0.46, 0.32), (0.34, 0.18, 0.15), (0, R(-22), 0)),
            ((-0.60, 0.02, -0.18), (0.16, 0.36, 0.44)),
            ((0.60, 0.02, -0.18), (0.16, 0.36, 0.44)),
        ],
        "pony": [
            ((-0.24, -0.47, 0.35), (0.36, 0.17, 0.14), (0, R(25), 0)),
            ((0.34, -0.42, 0.33), (0.26, 0.18, 0.14), (0, R(-30), 0)),
            ((-0.62, 0.30, 0.42), (0.20, 0.20, 0.20)),
            ((-0.86, 0.34, 0.08), (0.19, 0.19, 0.42), (0, R(14), 0)),
        ],
        "bun": [((0, -0.46, 0.38), (0.50, 0.18, 0.12)), ((0, 0.15, 0.80), (0.24, 0.24, 0.20))],
        "short": [
            ((-0.2, -0.44, 0.42), (0.36, 0.18, 0.12)),
            ((0.24, -0.42, 0.44), (0.34, 0.18, 0.12)),
            ((0, -0.1, 0.62), (0.5, 0.4, 0.16)),
        ],
        "cap": [((0, 0.2, -0.15), (0.63, 0.45, 0.30))],
    }[style]
    if style != "cap":
        blob(top + fr, H2, h, voxel=vx, smooth=5)
    else:
        C = mat("cap", hexc(SUN), rough=0.5)
        blob([((0, 0.05, 0.26), (0.65, 0.62, 0.42))], C, h, voxel=vx, smooth=5)
        blob([((0, -0.70, 0.22), (0.44, 0.32, 0.05))], C, h, voxel=0.03, smooth=3)
        blob(fr, H2, h, voxel=vx, smooth=5)
    for s in (-1, 1):
        if ex == "shock":
            ball(0.165, W, h, loc=(0.23 * s, -0.50, 0.03), scale=(1, 0.4, 1.1))
            ball(0.05, K, h, loc=(0.23 * s, -0.575, 0.03), scale=(1, 0.5, 1))
        elif ex == "flat":
            ball(0.085, K, h, loc=(0.23 * s, -0.525, -0.02), scale=(1, 0.4, 1))
            tube(
                [(0.12 * s, -0.575, 0.05), (0.23 * s, -0.59, 0.045), (0.34 * s, -0.545, 0.03)],
                0.024,
                mat("lid", hexc("#a86a48"), rough=0.6),
                h,
            )
            tube(
                [(0.13 * s, -0.565, -0.12), (0.23 * s, -0.575, -0.155), (0.33 * s, -0.53, -0.12)],
                0.018,
                mat("bag", hexc("#8a5a6a"), rough=0.7),
                h,
            )
        elif ex == "joy":
            tube([(0.13 * s, -0.555, -0.02), (0.23 * s, -0.575, 0.07), (0.34 * s, -0.52, -0.02)], 0.030, K, h)
        else:
            ball(0.085, K, h, loc=(0.23 * s, -0.525, 0.0), scale=(0.9, 0.4, 1.25))
            ball(0.028, W, h, loc=(0.23 * s - 0.03, -0.562, 0.045), scale=(1, 0.4, 1))
        ball(0.085, P, h, loc=(0.37 * s, -0.455, -0.16), scale=(1.1, 0.3, 0.7))
        if glasses:
            pts = [
                (
                    0.23 * s + 0.165 * math.cos(t),
                    -0.60 + 0.10 * abs(0.23 * s + 0.165 * math.cos(t)) ** 2,
                    0.165 * math.sin(t),
                )
                for t in [2 * math.pi * k / 14 for k in range(15)]
            ]
            tube(pts, 0.020, K, h)
    if glasses:
        tube([(-0.07, -0.60, 0.02), (0, -0.61, 0.04), (0.07, -0.60, 0.02)], 0.018, K, h)
    M = mat("mo", hexc("#7a1420"), rough=0.4)
    if ex in ("happy", "joy"):
        ball(0.15, M, h, loc=(0, -0.50, -0.22), scale=(1, 0.35, 0.72))
        ball(0.10, P, h, loc=(0, -0.525, -0.275), scale=(1, 0.3, 0.45))
    elif ex == "shock":
        ball(0.10, M, h, loc=(0, -0.52, -0.27), scale=(0.85, 0.35, 1.3))
    elif ex == "flat":
        tube(
            [(-0.10, -0.545, -0.23), (-0.03, -0.555, -0.21), (0.03, -0.555, -0.24), (0.10, -0.545, -0.22)], 0.018, K, h
        )
    else:
        tube([(-0.11, -0.54, -0.19), (0, -0.55, -0.25), (0.11, -0.54, -0.19)], 0.018, K, h)
    A = {
        "cheer": [
            ((0.42, 0, -0.18), (0.80, -0.05, 0.02), (0.92, -0.12, 0.62)),
            ((-0.42, 0, -0.18), (-0.80, -0.05, 0.02), (-0.92, -0.12, 0.62)),
        ],
        "cheek": [
            ((0.42, 0, -0.18), (0.86, -0.25, -0.18), (0.60, -0.44, 0.34)),
            ((-0.42, 0, -0.18), (-0.86, -0.25, -0.18), (-0.60, -0.44, 0.34)),
        ],
        "type": [
            ((0.42, 0, -0.25), (0.62, -0.30, -0.62), (0.30, -0.78, -0.60)),
            ((-0.42, 0, -0.25), (-0.62, -0.30, -0.62), (-0.30, -0.78, -0.60)),
        ],
        "point": [
            ((0.42, 0, -0.18), (0.86, -0.15, -0.10), (0.90, -0.35, 0.45)),
            ((-0.42, 0, -0.18), (-0.74, -0.12, -0.50), (-0.50, -0.36, -0.66)),
        ],
        "shrug": [
            ((0.42, 0, -0.18), (0.78, -0.10, -0.50), (1.05, -0.30, -0.18)),
            ((-0.42, 0, -0.18), (-0.78, -0.10, -0.50), (-1.05, -0.30, -0.18)),
        ],
    }[pose]
    for a, b, c in A:
        a, b, c = V(a), V(b), V(c)
        tube([a, b, b * 0.4 + c * 0.6, c], 0.135, Hd, r)
        d = (c - b).normalized()
        ball(0.155, S, r, loc=c + d * 0.10, seg=24)
        if pose == "point" and c.x > 0:
            tube([c + d * 0.1, c + d * 0.42], 0.062, S, r)
    if legs:
        for s in (-1, 1):
            tube([(0.20 * s, 0.02, -1.0), (0.21 * s, 0.02, -1.45)], 0.17, Dk, r)
            blob(
                [((0.21 * s, -0.10, -1.56), (0.19, 0.30, 0.12))], mat("sh", hexc("#f4f1e6"), rough=0.5), r, voxel=0.035
            )
    return r


@prop(size=(420, 540), frames=6, amp=14, tilt=8, lens=134, ty=-0.24, z=0.9)
def shopper(**look):
    """the same person seen from behind, for crowds that queue or walk away"""
    r = empty("shopper")
    p = person(**{"pose": "type", "hi": 0, **look})
    p.parent = r
    p.rotation_euler = (0, 0, R(180))
    return r


@prop(
    mode="still",
    size=(1000, 860),
    lens=140,
    ty=0.42,
    z=2.0,
    window=plane("lid", [(-0.93, -0.05, 1.26), (0.93, -0.05, 1.26), (0.93, -0.05, 0.10), (-0.93, -0.05, 0.10)]),
)
def laptop(color="#3a3d4a", angle=100):
    """open laptop with a live screen"""
    e = empty("laptop")
    A = mat("alu", hexc(color), rough=0.35, metal=0.6)
    K = mat("key", hexc("#15161c"), rough=0.5)
    rbox((2.0, 1.3, 0.09), 0.04, A, e, loc=(0, -0.65, 0))
    for j in range(4):
        for i in range(11):
            rbox((0.13, 0.13, 0.03), 0.012, K, e, loc=(-0.80 + i * 0.16, -0.22 - j * 0.17, 0.05))
    rbox((0.62, 0.34, 0.012), 0.01, K, e, loc=(0, -1.05, 0.049))
    lid = empty("lid", e, (0, 0, 0.045))
    lid.rotation_euler = (R(90 - angle), 0, 0)
    rbox((2.0, 0.072, 1.32), 0.035, A, lid, loc=(0, 0, 0.66))
    rbox((1.86, 0.012, 1.16), 0.01, mat("screen", hexc("#0b1016"), rough=0.2), lid, loc=(0, -0.038, 0.68))
    return e


@prop(size=(760, 980), frames=8, amp=16, tilt=6, lens=100, ty=0.35, z=0.6)
def medal(kind="gold"):
    """gold or silver medal on a ribbon"""
    r = empty("md")
    g = kind == "gold"
    M = mat("m", hexc("#ffc21e" if g else "#dfe5f0"), metal=1, rough=0.20)
    M2 = mat("m2", hexc("#d88a00" if g else "#9aa6bc"), metal=1, rough=0.30)
    for s in (-1, 1):
        for x, c in ((0, "#2a93c4"), (0.17, "#ffffff"), (-0.17, SUN)):
            rbox(
                (0.17, 0.04, 1.9),
                0,
                mat("rb", hexc(c), rough=0.7),
                r,
                loc=(0.42 * s + x * 0.98, 0.05 + 0.02 * s, 1.35),
                rot=(0, R(24 * s), 0),
            )
    cyl(1.0, 0.18, M, r, loc=(0, 0, -0.35), rot=(R(90), 0, 0), bev=0.05, seg=96)
    cyl(0.82, 0.20, M2, r, loc=(0, -0.004, -0.35), rot=(R(90), 0, 0), bev=0.02, seg=96)
    for k in range(28):
        a = 2 * math.pi * k / 28
        ball(0.035, M, r, loc=(0.905 * math.cos(a), -0.095, -0.35 + 0.905 * math.sin(a)), seg=10)
    if g:
        ps, w, h = polys("1", "Baloo2", ysc=1.0)
        k = 0.95 / h
        ps = [[(int(x * k), int(y * k)) for x, y in c] for c in ps]
    else:
        ps = [star(0.60, 0.26)]
    o = solid(ps, 0.05, 0.03, M)
    o.parent = r
    o.location = (0, -0.15, -0.35)
    cyl(0.10, 0.10, M, r, loc=(0, 0, 0.70), bev=0.03)
    return r


@prop(mode="play", size=(1080, 420), frames=2, lens=78, ty=-0.25, z=2.2)
def podium(u=0.0, color="#5bb8d6"):
    """round stage; its bulbs blink on the beat. Draw it first and stand things on it"""
    odd = round(u)
    root = empty("pod")
    T = mat("t", hexc(color), rough=0.18, coat=1)
    G = mat("g", hexc("#ffca3a"), metal=1, rough=0.2)
    D = mat("d", hexc("#20201c"), rough=0.25, coat=0.8)
    cyl(2.7, 0.34, D, root, loc=(0, 0, -0.55), seg=128, bev=0.05)
    cyl(2.76, 0.06, G, root, loc=(0, 0, -0.37), seg=128, bev=0.02)
    cyl(2.15, 0.34, T, root, loc=(0, 0, -0.18), seg=128, bev=0.05)
    cyl(2.2, 0.05, G, root, loc=(0, 0, 0), seg=128, bev=0.02)
    for r, z, n in ((2.72, -0.55, 36), (2.17, -0.18, 28)):
        for i in range(n):
            a = 2 * math.pi * i / n
            ball(
                0.075,
                mat("bl%d" % ((i + odd) % 2), (1, 0.95, 0.70), emit=7 if (i + odd) % 2 else 0.7),
                root,
                loc=(r * math.cos(a), r * math.sin(a), z),
                seg=14,
            )
    return root


METER = plane(None, [(-1.12, -0.49, 0.52), (1.12, -0.49, 0.52), (1.12, -0.49, -0.18), (-1.12, -0.49, -0.18)])


@prop(mode="still", size=(760, 560), lens=92, ty=0.06, z=0.6, window=METER)
def meter(color="#e8302a", w=2.6):
    """taxi meter with an empty window; the film draws running digits into it"""
    r = empty("mt")
    C = mat("c", hexc(color), rough=0.28, coat=0.6)
    D = mat("d", hexc("#15161f"), rough=0.3, coat=0.4)
    S = mat("s", hexc("#d8dde8"), metal=1, rough=0.2)
    L = mat("lamp", hexc("#ffd23a"), emit=1.3)
    rbox((w, 0.9, 1.45), 0.16, C, r, seg=6)
    rbox((w - 0.26, 0.10, 0.78), 0.08, D, r, loc=(0, -0.44, 0.17))
    rbox((w - 0.9, 0.5, 0.34), 0.10, L, r, loc=(0, 0, 0.88))
    rbox((w + 0.2, 1.0, 0.14), 0.05, D, r, loc=(0, 0, -0.76))
    for i in range(3):
        cyl(0.10, 0.08, S, r, loc=(-0.86 + i * 0.36, -0.47, -0.47), rot=(R(90), 0, 0), bev=0.02)
    rbox((0.8, 0.06, 0.07), 0.0, D, r, loc=(0.72, -0.45, -0.47))
    return r


@prop(size=(860, 980), frames=8, amp=12, tilt=4, lens=84, ty=0.30, z=2.4)
def bag(label="福", color="#e3202c"):
    """lucky bag with one character on it"""
    r = empty("bag")
    C = mat("c", hexc(color), rough=0.38, coat=0.35)
    G = mat("g", hexc("#ffcf3a"), metal=0.7, rough=0.22, coat=0.4)

    def b(bm):
        v = [
            bm.verts.new(p)
            for p in (
                (-1.45, -0.62, -1.5),
                (1.45, -0.62, -1.5),
                (1.45, 0.62, -1.5),
                (-1.45, 0.62, -1.5),
                (-1.60, -0.74, 1.35),
                (1.60, -0.74, 1.35),
                (1.60, 0.74, 1.35),
                (-1.60, 0.74, 1.35),
            )
        ]
        for f in ((0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (3, 2, 1, 0)):
            bm.faces.new([v[i] for i in f])

    o = mesh("bag", b, C, r, smooth=False)
    k = o.modifiers.new("s", "SOLIDIFY")
    k.thickness = 0.05
    k = o.modifiers.new("b", "BEVEL")
    k.width = 0.03
    k.segments = 3
    for y in (-0.76, 0.76):
        rbox((3.26, 0.05, 0.20), 0.02, G, r, loc=(0, y * 0.985, 1.30))
    for y in (-0.70, 0.70):
        tube(
            [(-0.70, y, 1.30), (-0.72, y, 1.95), (-0.35, y, 2.25), (0.35, y, 2.25), (0.72, y, 1.95), (0.70, y, 1.30)],
            0.055,
            G,
            r,
        )
    d = empty("d", r, (0, -0.715, -0.10))
    d.rotation_euler = (R(-2.5), 0, 0)
    D = solid(
        [[(int(x * 10000), int(y * 10000)) for x, y in ((0, 1.12), (-1.12, 0), (0, -1.12), (1.12, 0))]], 0.02, 0.03, G
    )
    D.parent = d
    t = text(label, "red", width=1.12, depth=0.06, ysc=1.05, o1=0.03, o2=0)
    t.parent = d
    t.location = (0, -0.08, 0)
    return r


@prop(size=(560, 640), frames=6, amp=14, tilt=4, lens=120, z=1.4)
def box(title="新品", words=("最強", "配方"), color="#7a4af0", stripe="#ffd23a"):
    """product box: `title` on the stripe, one or two short words under it"""
    r = empty("box")
    rbox((1.9, 1.1, 2.1), 0.05, mat("c", hexc(color), rough=0.35, coat=0.4), r)
    rbox((1.92, 1.12, 0.42), 0.02, mat("s", hexc(stripe), rough=0.4), r, loc=(0, 0, 0.62))
    label(title, r, mat("ink", hexc("#1a1030"), rough=0.6), min(1.5, 0.42 * len(title)), (0, -0.572, 0.62))
    white = mat("w", (1, 1, 1), rough=0.4, emit=0.4)
    for z, word in zip((0.02, -0.64) if len(words) > 1 else (-0.3,), words):
        label(word, r, white, min(1.6, 0.59 * len(word)), (0, -0.562, z))
    return r


@prop(mode="still", size=(420, 1300), lens=60, ty=2.2, z=2.2)
def plug():
    """a big plug on a cable that comes from above"""
    e = empty("pg")
    D = mat("d", hexc("#22242e"), rough=0.4, coat=0.3)
    Y = mat("y", hexc("#ffd23a"), rough=0.3, coat=0.5)
    G = mat("g", hexc("#ffc53a"), metal=1, rough=0.18)
    rbox((1.0, 0.70, 1.1), 0.12, Y, e, loc=(0, 0, 0.75))
    rbox((0.86, 0.56, 0.40), 0.06, D, e, loc=(0, 0, 0.05))
    rbox((0.62, 0.30, 0.34), 0.03, G, e, loc=(0, 0, -0.28))
    tube([(0, 0, 1.25), (0, 0, 2.2), (0, 0, 7.5)], 0.20, D, e)
    for i in range(3):
        rbox((0.70, 0.72, 0.06), 0.02, D, e, loc=(0, 0, 0.55 + i * 0.2))
    return e


@prop(mode="play", size=(900, 1200), frames=2, lens=74, ty=-0.1, z=0.4)
def remote(u=0.0, label_text="關機"):
    """TV remote with a gloved finger on the power button; u=1 presses it"""
    press = u
    r = empty("rm")
    D = mat("d", hexc("#2b2f45"), rough=0.35, coat=0.4)
    K = mat("k", hexc("#e9edf6"), rough=0.4)
    Rr = mat("r", hexc("#f0202c"), rough=0.15, coat=1, emit=0.25 + 1.6 * press)
    rbox((1.7, 0.5, 4.4), 0.30, D, r, loc=(0, 0, 0), seg=8)
    cyl(0.46, 0.10, mat("ring", hexc("#f6f8ff"), rough=0.3), r, loc=(0, -0.26, 1.45), rot=(R(90), 0, 0), bev=0.03)
    cyl(0.36, 0.24, Rr, r, loc=(0, -0.33 + 0.12 * press, 1.45), rot=(R(90), 0, 0), bev=0.07)
    pw = mat("pw", (1, 1, 1), emit=1)
    pts = [
        (0.15 * math.cos(a), -0.462 + 0.12 * press, 1.45 + 0.15 * math.sin(a))
        for a in [R(125 + 290 * k / 16) for k in range(17)]
    ]
    tube(pts, 0.025, pw, r)
    tube([(0, -0.465 + 0.12 * press, 1.47), (0, -0.465 + 0.12 * press, 1.63)], 0.025, pw, r)
    for j in range(4):
        for i in range(3):
            rbox(
                (0.34, 0.14, 0.24),
                0.06,
                K if (i + j) % 4 else mat("yy", hexc("#ffd23a"), rough=0.4),
                r,
                loc=(-0.48 + i * 0.48, -0.27, 0.55 - j * 0.40),
            )
    rbox((1.2, 0.10, 0.34), 0.05, mat("lb", hexc("#12a56c"), rough=0.4), r, loc=(0, -0.24, -1.55))
    label(label_text, r, mat("lw", (1, 1, 1), emit=0.5), 0.62, (0, -0.31, -1.55))
    GL = mat("gl", (0.95, 0.95, 0.98), rough=0.5)
    g = glove(r, GL, "point", 1, 2.1)
    g.location = (0.52, -1.50 + 0.14 * press, 0.08 + 0.08 * press)
    g.rotation_euler = (R(-22), R(-16), 0)
    tube([(0.52, -1.50, 0.08), (1.25, -1.9, -1.4), (2.1, -2.2, -3.6)], 0.30, mat("sl", hexc("#3b4fd8"), rough=0.6), r)
    return r
