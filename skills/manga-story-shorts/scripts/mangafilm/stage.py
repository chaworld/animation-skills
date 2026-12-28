"""What a shot function gets: one object, `s`, that knows the time and puts people, cats, things and the camera where you say."""
import math
import sys

import numpy as np

from . import animals, people
from .blender import Cam, Moving
from .props import MARKS, RZ
from .shapes import T, V, lerp, norm, rot
from .strokes import line, poly


def ease(t, a, b):
    """0 before a, 1 after b, soft in between"""
    u = min(1, max(0, (t - a) / max(1e-6, b - a)))
    return u * u * (3 - 2 * u)


def over(t, a, b, k=1.2):
    """like ease, but swings a little past the end and comes back: drops, pops, a door flung open"""
    u = min(1, max(0, (t - a) / max(1e-6, b - a)))
    return 1 + (k + 1) * (u - 1) ** 3 + k * (u - 1) ** 2


def keys(t, table):
    """a value over time: keys(t, [(0, 10), (1.5, 30), (2, 30)]); numbers or points"""
    if t <= table[0][0]:
        return np.asarray(table[0][1], float) if np.ndim(table[0][1]) else table[0][1]
    for (a, x), (b, y) in zip(table, table[1:]):
        if t <= b:
            v = lerp(x, y, ease(t, a, b))
            return v if np.ndim(v) else float(v)
    return np.asarray(table[-1][1], float) if np.ndim(table[-1][1]) else table[-1][1]


def blink(t, *at):
    """1 with open eyes, 0 in the middle of a blink: eye=.55 * blink(s.t, 1.2, 3.0)"""
    return 1 - max((max(0, 1 - abs(t - a) / 0.09) for a in at), default=0)


class Stage:
    def __init__(self, cast):
        self.cast, self.dyn, self.told = cast, Moving(), set()
        self.begin(0, 1, 0)

    def begin(self, t, sec, i, shot=""):
        if i == 0 or t < getattr(self, "t", 0):
            self.told.clear()
        self.shot = shot
        self.t, self.sec, self.i = t, sec, i                     # seconds into the shot, length of the shot, number of the frame
        self.marks, self.cam, self.focus, self.line, self.shade = [], None, None, 4.8, (0.72, 0.73, 0.76)

    def part(self, a, b):
        """how far we are between second a and b of the shot, 0 to 1, soft"""
        return ease(self.t, a, b)

    def camera(self, pos, look, fov=40, roll=0, focus=None, line=4.8):
        """pos and look in metres; fov is the height of the picture in degrees. focus: distance at which outlines have their normal thickness"""
        self.cam, self.line = Cam(pos, look, fov, roll), line
        self.focus = focus or max(1.0, float(np.linalg.norm(V(*look) - V(*pos))) * 0.95)

    def person(self, who, at=(0, 0, 0), turn=0, pose=None, left_to=None, right_to=None, look_at=None, parts="all", **change):
        """turn: 0 looks towards -y, 90 towards +x. left_to / right_to: a point in the world for the wrist. look_at: the head turns to a point in the world.
        Returns points in the world: head, mouth, eyes, chest, pelvis; left and right as (place, directions) for things held in the fist, left_tip and right_tip for things between the fingers"""
        if who not in self.cast:
            raise SystemExit(f"{who!r} is not in CAST ({', '.join(self.cast)})")
        s, m, at = self.cast[who], RZ(turn), V(*at)
        p = dict(pose or people.stand(s))
        wrong = [k for k in change if k not in p]
        if wrong:
            raise SystemExit(f"person: I do not know {', '.join(wrong)}; a pose has {', '.join(p)}")
        p.update({k: V(*v) if k in ("left", "right", "foot_l", "foot_r", "pelvis") else v for k, v in change.items()})
        for k, goal in (("left", left_to), ("right", right_to)):
            if goal is not None:
                p[k] = (V(*goal) - at) @ m
        if look_at is not None:
            eyes = V(0, 0, p["pelvis"][2] + s["torso"] * 1.07 + 0.09)
            d = (V(*look_at) - at) @ m - eyes
            p["head"] = (float(np.clip(-math.degrees(math.atan2(d[2], math.hypot(d[0], d[1]))), -40, 45)), p["head"][1], float(np.clip(math.degrees(math.atan2(d[0], -d[1])), -65, 65)))
        for k, side in (("left", 1), ("right", -1)):             # an arm that is too short would silently stop half way
            up = p["pelvis"][2] + s["torso"] * 0.85
            lean = math.radians(p["lean"])
            shoulder = V(side * s["shoulder"], -s["torso"] * 0.85 * math.sin(lean), p["pelvis"][2] + (up - p["pelvis"][2]) * math.cos(lean))
            short = float(np.linalg.norm(p[k] - shoulder)) - sum(s["arm"])
            if short > 0.03 and (who, k) not in self.told and "hands" in (parts if parts != "all" else "hands"):
                self.told.add((who, k))
                print(f"  note: shot {self.shot}+{self.t:.1f}: the {k} hand of {who} is {short * 100:.0f} cm too far away for the arm", file=sys.stderr, flush=True)
        i = list(self.cast).index(who)
        marks, out = people.person(self.dyn, who + ".", s, p, at, m, 600 + 20 * (i % 9), parts)
        self.marks += marks
        return out

    def cat(self, at=(0, 0, 0), turn=0, pose=None, coat="calico", size=1.0, name="cat"):
        """pose: animals.stand(), sit(), trot(cycles) or mix(a, b, k). Returns mouth and head as points in the world"""
        n = 800 + sum(map(ord, name)) % 90
        marks, mouth, turned, head = animals.cat(self.dyn, pose or animals.sit(), V(*at), RZ(turn), name=name, S=size, oid=n, coat=coat)
        self.marks += marks
        return dict(mouth=(mouth, turned), head=head)

    def put(self, name, shape, colour, at=(0, 0, 0), turn=0, m=None, smooth=False, oid=None):
        """a thing that moves: any (points, faces) from shapes.py. Give parts of one thing the same oid (1-589) and there is no line between them"""
        v, f = T(shape, at, RZ(turn) if m is None else m)
        self.dyn.put(name, v, f, colour, smooth, oid)

    def draw(self, *marks):
        """strokes for this frame only: s.draw(line(points, .6), poly(points, "#c8413b"))"""
        self.marks += marks

    def rain(self, box=((-3, 3), (-3, 3), (0, 4)), n=140, slant=0.10, seed=1, colour="#7f97a0", speed=7.0, w=0.32):
        """falling strokes inside a box (metres), and small splashes on its floor. Two calls, near and far, look deeper than one"""
        rng, (x, y, z) = np.random.default_rng(seed), box
        for px, py, pz, long in np.c_[rng.uniform(*x, n), rng.uniform(*y, n), rng.uniform(0, 1, n), rng.uniform(0.10, 0.26, n)]:
            h = z[1] - (pz * (z[1] - z[0]) + self.t * speed) % (z[1] - z[0])
            self.marks.append(line([(px + slant * h, py, h), (px + slant * (h + long), py, h + long)], w, colour, 0.0, True))
        for px, py, ph in np.c_[rng.uniform(*x, n // 4), rng.uniform(*y, n // 4), rng.uniform(0, 1, n // 4)]:
            u = (self.t * 2.6 + ph) % 1
            r = 0.012 + 0.05 * u
            self.marks.append(line([(px + r * math.cos(a), py + r * math.sin(a), z[0] + 0.004) for a in np.linspace(0.3, 5.6, 9)], w * (1 - u), colour, 0.02))


def held(hand, turn=(0, 0, 0)):
    """place and directions for a thing in a closed hand: x across the palm through the fist (a stick, a handle), y away from the palm, z along the fingers"""
    from .shapes import eul
    p, m = hand
    return p, m @ eul(*turn)


__all__ = ["Stage", "ease", "over", "keys", "blink", "held", "line", "poly", "V", "lerp", "norm", "rot", "MARKS", "RZ"]
