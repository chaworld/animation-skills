"""The shots of 《最後一把傘》. One function per shot; `s` knows the time (s.t seconds into the shot, s.sec its length). Metres, z up, the street runs along x."""
import math

import numpy as np

from mangafilm import animals
from mangafilm.blender import GROUND, mat, obj
from mangafilm.people import cast, grip, walk
from mangafilm.props import DARK, MARKS, R0, WOOD, WOOD2, bx, cable, carton, plant
from mangafilm.sets import cracks, specks
from mangafilm.shapes import T, V, cube, lathe, norm, rot, tube
from mangafilm.stage import blink, held, keys, lerp, line

CAST = {
    "Nian": cast("woman", hair="bob", hair_colour="#3b2c29", top="#cf9a3c", pants="#4f5a5c", shoes="#a55a4b"),
    "Bo": cast("man", hair="short", hair_colour="#6b6460", shine="#9b958c", glasses=True, top="#e6d9bd", over="#5f7377", pants="#6b5a49"),
}
RED, STAND = "#b5503f", V(0.05, -0.62, 0)                          # the umbrella, and where its stand is


# ---------------------------------------------------------------- the place, built once
def shop():
    rng = R0(4)
    obj(*T(cube(14, 3.2, 0.1), (0, -1.0, -0.05)), "#b9ab8e")                                        # pavement
    obj(*T(cube(40, 12, 0.1), (0, -8.6, -0.17)), mat("#a3a294", idx=GROUND))                        # road
    specks(260, rng, -4, 4, -2.5, 0)
    for x in np.arange(-5, 5.1, 1.0):
        MARKS.append(line([(x, -2.55, 0.002), (x + 0.02, 0, 0.002)], 0.35))
    for x, w in ((-3.4, 3.6), (3.75, 2.9)):                                                         # walls left and right of the shop
        bx((x, 0.1, 1.9), (w, 0.2, 3.8), "#9db0a5")
    bx((0.35, 0.1, 3.2), (3.95, 0.2, 1.2), "#8ba197")
    cracks(16, rng, lambda u, v: (-5 + 3.2 * u, -0.003, 0.4 + 2.8 * v))
    cracks(10, rng, lambda u, v: (2.4 + 2.6 * u, -0.003, 0.4 + 2.8 * v))
    bx((0.35, 0.75, 1.3), (3.9, 0.05, 2.7), mat("#d9c08a", idx=905))                                # light inside
    for z in (0.5, 0.95, 1.4, 1.85):                                                                # shelves behind the glass
        bx((1.25, 0.55, z), (1.9, 0.3, 0.03), WOOD2)
        x = 0.35
        while x < 2.1:
            w, h = rng.uniform(0.07, 0.16), rng.uniform(0.14, 0.32)
            bx((x + w / 2, 0.52, z + h / 2 + 0.015), (w * 0.92, 0.16, h), str(rng.choice(["#a35f4a", "#c9a35c", "#5f7377", "#d9cbad", "#6d7f5e", "#b98a72"])))
            x += w + 0.01
    for x in (-1.55, -0.55, 0.28, 2.25):                                                            # door and window frames
        bx((x, 0.02, 1.3), (0.07, 0.14, 2.6), "#5f7a6b")
    for x, w, z in ((-1.05, 1.0, 2.57), (1.27, 2.0, 2.57), (1.27, 2.0, 0.36), (-0.14, 0.8, 2.57), (-1.05, 1.0, 0.06)):
        bx((x, 0.02, z), (w, 0.1, 0.09), "#5f7a6b")
    bx((1.27, 0.0, 0.17), (2.0, 0.12, 0.34), "#8a6548")
    bx((-0.14, 0.0, 1.27), (0.76, 0.05, 2.5), "#a87b52")                                            # the door, with four panes and a handle
    for x in (-0.31, 0.03):
        for z in (1.45, 2.02):
            bx((x, -0.02, z), (0.28, 0.05, 0.48), mat("#e3cf9d", idx=905))
    bx((-0.14, -0.025, 0.62), (0.56, 0.04, 0.72), "#97693f")
    bx((-0.43, -0.05, 1.08), (0.03, 0.05, 0.16), "#efe5cf")
    for i in range(10):                                                                             # striped awning
        a, b = V(-1.75 + 0.42 * i, 0, 2.95), V(-1.75 + 0.42 * i, -1.35, 2.52)
        for v in ([a, b, b + V(0.42, 0, 0), a + V(0.42, 0, 0)], [b, b - V(0, 0, 0.17), b + V(0.42, 0, -0.17), b + V(0.42, 0, 0)]):
            obj(np.array(v), np.array([[0, 1, 2, 3]]), "#a55a4b" if i % 2 else "#efe5cf", oid=70 + i)
    plant((-1.75, -0.35, 0), 1.3, 3)
    plant((2.45, -0.35, 0), 1.1, 8, "#6f8a87", 14, 1)
    carton((2.0, -0.45, 0), (0.42, 0.36, 0.30), 8, False)
    carton((2.05, -0.42, 0.31), (0.32, 0.28, 0.22), -9, True, R0(5))
    bx((-1.18, -0.42, 0.24), (0.62, 0.34, 0.04), WOOD)                                              # bench
    for x in (-1.42, -0.94):
        bx((x, -0.42, 0.11), (0.05, 0.30, 0.22), DARK)
    cable([(-5, -0.05, 3.3), (0, -0.08, 3.05), (5, -0.05, 3.35)], 0.012)
    obj(*T(lathe([(0.115, 0), (0.12, 0.02), (0.12, 0.42), (0.11, 0.43), (0.105, 0.03), (0.001, 0.02)], 22, False), STAND), "#6f8a87")


def street():
    """seen along the pavement, for the last shot"""
    shop()
    rng = R0(9)
    for x, w, h, c in ((6.6, 2.8, 3.0, "#c5b999"), (9.6, 3.0, 4.2, "#a9b3a3"), (13.0, 3.6, 3.4, "#d3c6a4")):                 # the houses after the shop
        bx((x, 0.4, h / 2), (w, 1.0, h), c)
        for k in range(2):
            bx((x - 0.6 + 1.2 * k, -0.11, 1.5), (0.7, 0.04, 0.9), "#75888a")
    for i in range(7):                                                                              # and those across the road
        h = rng.uniform(3, 6)
        bx((2.5 + 2.6 * i, -9, h / 2), (2.4, 2.2, h), str(rng.choice(["#cbbf9f", "#b8b79e", "#d3c6a4", "#a8b0a0"])))
        for z in np.arange(1.2, h - 0.6, 1.3):
            bx((2.5 + 2.6 * i, -7.88, z), (0.8, 0.05, 0.7), "#75888a")
    bx((24, -4, 2.2), (2, 16, 4.4), "#b8b79e")
    for x in (4.4, 8.4, 12.4):
        obj(*tube([(x, -2.7, 0), (x, -2.7, 4.6)], 0.06, 10), "#8d8a70")
        cable([(x - 4, -2.7, 4.5), (x - 2, -2.7, 4.25), (x, -2.7, 4.5)], 0.012)


PLACES = {"shop": dict(build=shop, sun=(0.35, 0.75, -0.9), paper=(0.80, 0.83, 0.80)), "street": dict(build=street, sun=(-0.6, 0.5, -0.9), paper=(0.80, 0.83, 0.80))}


# ---------------------------------------------------------------- things of this film
def folded(s, at, m=np.eye(3)):
    """the umbrella, closed; the tip is at `at`"""
    s.put("umb", lathe([(0.006, 0), (0.008, 0.06), (0.036, 0.30), (0.028, 0.60), (0.009, 0.66)], 10), RED, at, m=m)
    s.put("umbh", tube([V(0, 0, 0.64), V(0, 0, 0.84), V(0.0, -0.02, 0.88), V(0, -0.055, 0.88), V(0, -0.07, 0.84)], 0.011, 8), WOOD, at, m=m, smooth=True)


def opened(s, grip_at, up):
    """the umbrella, open, held at the handle; up is the direction of the stick"""
    z = norm(up)
    x = norm(np.cross((0, 1, 0), z))
    m = np.stack([x, np.cross(z, x), z], 1)
    v, f, n, k = [], [], 32, 7
    for j in range(k + 1):
        a = j / k * 1.18
        for i in range(n):
            q = 2 * math.pi * i / n
            r = 0.62 * math.sin(a) * (1 - 0.055 * (j / k) ** 2 * (1 - abs(math.cos(4 * q))))        # eight ribs, the cloth hangs a little between them
            v.append((r * math.cos(q), r * math.sin(q), 0.62 * math.cos(a) * 0.72 + 0.42))
    for j in range(k):
        f += [(j * n + i, (j + 1) * n + i, (j + 1) * n + (i + 1) % n, j * n + (i + 1) % n) for i in range(n)]
    v = np.array(v)
    s.put("dome", (v, f), RED, grip_at, m=m, smooth=True)
    s.put("stick", tube([V(0, 0, -0.10), V(0, 0, 0.92)], 0.009, 8), WOOD, grip_at, m=m)
    for i in range(8):
        q = math.pi * i / 4
        rib = [V(0.625 * math.sin(a) * math.cos(q), 0.625 * math.sin(a) * math.sin(q), 0.625 * math.cos(a) * 0.72 + 0.42) @ m.T + grip_at for a in np.linspace(0, 1.18, 9)]
        s.draw(line(rib, 0.6, tol=0.015, taper=False))


def weather(s, near=True):
    s.rain(((-4, 4), (-5.5, -2.0), (-0.12, 4.2)), 150, seed=2)
    if near:
        s.rain(((-1.6, 1.6), (-3.2, -1.7), (0, 3.4)), 34, seed=5, w=0.5)
    for i in range(9):                                                                              # drops from the edge of the awning
        x, u = -1.6 + 0.43 * i, (s.t * 1.7 + i * 0.37) % 1
        s.draw(line([(x, -1.36, 2.34 - 2.2 * u * u), (x, -1.36, 2.40 - 2.2 * u * u)], 0.6, "#7f97a0", 0.0))


# ---------------------------------------------------------------- the shots
def s01(s):
    weather(s)
    s.person("Nian", (-0.40, -0.60, 0), 12, eye=0.5 * blink(s.t, 1.7), look=(0, 0.6), head=(-12 + 4 * s.part(1.9, 2.4), 0, -6 + 30 * s.part(2.3, 2.8)))
    s.person("Bo", (0.56, -0.58, 0), -8, eye=0.5 * blink(s.t, 0.9), look=(0, 0.5), head=(-9, 4, 6 - 34 * s.part(2.4, 2.9)), left=(0.20, -0.16, 0.84), right=(-0.20, -0.16, 0.84))
    folded(s, STAND + V(0, 0, 0.03), rot((0, 1, 0), 5))
    s.camera(lerp((0.10, -5.3, 1.10), (0.08, -4.7, 1.10), s.t / s.sec), (0.08, 0, 1.36), 38, focus=3.6)


def s02(s):
    top = STAND + V(0.07, 0, 0.86)
    folded(s, STAND + V(0, 0, 0.03), rot((0, 1, 0), 5))
    go, back = s.part(0.35, 0.95), s.part(1.35, 1.75)
    for who, x, turn, side in (("Nian", -0.33, 78, "right"), ("Bo", 0.55, -78, "left")):
        sign = -1 if x < 0 else 1
        wrist = lerp(top + V(sign * 0.34, -0.06, -0.06), top + V(sign * 0.135, -0.03, 0.005), go - 0.55 * back)
        point = norm(V(-sign, 0.1, 0.12 - 0.3 * back))
        s.person(who, (x, -0.52, 0), turn, parts=("torso", "hands"), lean=14, **{f"{side}_to": wrist, f"curl_{side[0]}": 0.12 + 0.30 * go - 0.30 * back, f"grip_{side[0]}": grip(rotated(point, -turn), rotated((0, 0.98, -0.15), -turn))})
    s.camera(lerp((0.10, -1.85, 1.12), (0.10, -1.72, 1.10), s.t / s.sec), (0.11, -0.6, 0.84), 34, line=5.2)


def rotated(v, deg):
    return rot((0, 0, 1), deg) @ V(*v)


def s03(s):
    weather(s, False)
    folded(s, STAND + V(0, 0, 0.03), rot((0, 1, 0), 5))
    offer, wave = s.part(1.0, 1.4), s.part(1.75, 2.1)
    shake = math.sin(s.t * 15) * wave * (1 - s.part(2.7, 3.0))
    s.person("Nian", (-0.27, -0.62, 0), 40, eye=(0.75 - 0.2 * offer) * blink(s.t, 0.8, 2.6), look=(0.6, 0.2), head=(-4 + 6 * offer, 0, 26), blush=0.9 * s.part(0.2, 0.6), brow=0.6 * (1 - offer),
             mouth="talk" if 1.05 < s.t < 1.6 else "smile" if s.t > 1.6 else "o", open=0.5 + 0.5 * math.sin(s.t * 18),
             right=lerp((-0.21, -0.03, 0.82), (-0.10, -0.40, 1.08), offer), grip_r=(grip((0.35, -1, 0.05), (0.2, 0.1, 1)), offer), curl_r=0.35 - 0.25 * offer)
    s.person("Bo", (0.45, -0.60, 0), -40, eye=0.7 * blink(s.t, 0.5, 2.2), look=(-0.6, 0), head=(6, 0, -22), blush=0.7 * s.part(0.3, 0.7), brow=0.5,
             mouth="talk" if 1.85 < s.t < 2.7 else "flat", open=0.5 + 0.5 * math.sin(s.t * 17 + 1),
             left=lerp((0.245, -0.03, 0.89), (0.20 + 0.03 * shake, -0.36, 1.25), wave), right=lerp((-0.245, -0.03, 0.89), (-0.12 - 0.03 * shake, -0.36, 1.25), wave),
             grip_l=(grip((0, -0.2, 1), (0, -1, -0.2)), wave), grip_r=(grip((0, -0.2, 1), (0, -1, -0.2)), wave), curl_l=0.35 - 0.23 * wave, curl_r=0.35 - 0.23 * wave)
    s.camera(lerp((0.08, -3.55, 1.34), (0.08, -3.35, 1.35), s.t / s.sec), (0.09, -0.5, 1.20), 34, focus=2.5)


def s04(s):
    folded(s, STAND + V(0, 0, 0.03), rot((0, 1, 0), 5))
    stop = s.part(1.15, 1.45)
    x = keys(min(s.t, 1.5), [(0, 0.95), (1.45, 0.29)])
    pose = animals.mix(animals.trot(s.t * 2.1), animals.sit(), stop)
    pose["eye"], pose["pitch"], pose["yaw"] = 0.9 * blink(s.t, 2.0), -16 * s.part(1.6, 1.9), 0
    s.cat((x, -1.02, 0), -90 + 82 * stop, pose, "ginger")
    for who, at, turn in (("Nian", (-0.33, -0.55, 0), 40), ("Bo", (0.47, -0.48, 0), -40)):
        s.person(who, at, turn, parts=("legs", "feet"))
    s.camera(lerp((0.16, -3.0, 0.34), (0.16, -2.8, 0.32), s.t / s.sec), (0.14, -0.7, 0.44), 34, focus=1.9, line=5.2)


def s05(s):
    x = lambda t: 0.55 * t
    cycle = s.t * 0.95
    gait = 0.55 / 0.95 * 0.6
    left, right = V(x(s.t), -2.05, 0), V(x(s.t), -1.45, 0)
    s.person("Nian", right, 90, walk(CAST["Nian"], cycle, gait / 1.0), head=(2, 0, -14), look=(-0.4, 0))
    hand = left + V(0.20, 0.20, 1.16 + 0.008 * math.sin(4 * math.pi * cycle))
    b = s.person("Bo", left, 90, walk(CAST["Bo"], cycle + 0.5, gait / 1.104), left_to=hand, grip_l=grip((0, -0.9, 0.25), (-1, 0, 0)), curl_l=1.0, head=(0, 0, 10))
    opened(s, held(b["left"])[0], (0.03, 0.10, 1))
    s.cat((x(s.t) + 0.12, -1.76, 0), 90, animals.trot(s.t * 2.4, 0.13), "ginger")
    s.rain(((-1.5, 7), (-4, -0.9), (0, 3.6)), 190, seed=3)
    s.camera((-2.55 + 0.12 * s.t, -1.95, 1.30), (3.0, -1.72, 0.98 + 0.75 * s.part(0.6, 3.2)), 42, focus=3.0)      # looks up, to make room for the title
