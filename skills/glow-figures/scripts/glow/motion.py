"""Turns the "do" lists of film.json into smooth movement: every value is a track, figures lean into speed, feet follow the distance walked,
antennas and hair swing behind, hops squash and stretch."""
import math

from .draw import bump, clamp, into, lerp, out, smooth, spring
from .film import BROWS, FPS

EASE = {"smooth": smooth, "out": out, "in": into, "spring": lambda t, a, d: spring(t, a, 1.1 / max(0.15, d), 0.42)}
OFF = 1000                                                       # how far outside a figure starts when it enters from a side


def mix(a, b, k):
    return tuple(mix(p, q, k) for p, q in zip(a, b)) if isinstance(a, tuple) else lerp(a, b, k)


class Track:
    """a value that glides from key to key; a new key starts from wherever the value is at that moment"""

    def __init__(self, start):
        self.start, self.keys = start, []

    def add(self, t, value, d=0.4, how="smooth"):
        self.keys.append((t, value, max(d, 0.01), EASE[how]))
        self.keys.sort(key=lambda k: k[0])

    def at(self, t):
        v = self.start
        for a, value, d, ease in self.keys:
            if t <= a:
                break
            v = mix(v, value, ease(t, a, d))
        return v


def latest(events, t, default):
    """the last discrete value set before t, and when"""
    v, since = default, -99.0
    for a, value in events:
        if a <= t + 1e-6:
            v, since = value, a
    return v, since


def presence(item, t):
    """how far something has entered or left: (visible, dx, dy, scale, alpha, seconds since it landed)"""
    a, z = item["_at"], item["_out"]
    enter, leave = item.get("enter", "cut"), item.get("exit", "pop" if z is not None else "cut")
    lead = {"drop": 0.0, "left": 0.1, "right": 0.1}.get(enter, 0.0)
    if t < a - lead or (z is not None and t > z + {"cut": 0, "door": 0.65}.get(leave, 0.35)):
        return False, 0, 0, 1, 0, 0
    u, dx, dy, k, al = t - a, 0.0, 0.0, 1.0, 1.0
    if enter == "pop":
        k = max(0.001, spring(t, a, 2.8, 0.45))
    elif enter == "drop":
        dy = -(1 - into(t, a, 0.32, 2)) * 1700
    elif enter == "rise":
        dy = (1 - spring(t, a, 1.6, 0.55)) * 700
    elif enter in ("left", "right"):
        dx = (1 - out(t, a - lead, 0.75)) * (-OFF if enter == "left" else OFF)
    elif enter == "fade":
        al = smooth(t, a, 0.5)
    if z is not None and t > z and leave == "door":
        al = 1 - smooth(t, z + 0.40, 0.25)
    elif z is not None and t > z:
        q = clamp((t - z) / 0.35)
        if leave == "pop":
            k *= 1 - q * q
        elif leave in ("drop", "rise"):
            dy = (-1700 if leave == "rise" else 700) * q * q
        elif leave in ("left", "right"):
            dx = (-OFF if leave == "left" else OFF) * q * q
        elif leave == "fade":
            al = 1 - q
        if k < 0.02:
            return False, 0, 0, 1, 0, 0
    return True, dx, dy, k, al, u


class Figure:
    NUMBERS = {"x": 0.0, "up": 0.0, "lean": 0.0, "scale": 1.0, "power": 1.0, "face": 0.0, "glint": 0.0, "droop": 0.0, "torch": 0.0}

    def __init__(self, film, scene, item):
        self.film, self.scene, self.item = film, scene, item
        self.name, self.cast = item["who"], film.cast[item["who"]]
        self.kind = self.cast["kind"]
        self.size = self.cast.get("scale", 1.0)
        lum = item.get("lum", self.cast.get("lum", 1.0 if self.kind == "blob" else 0.42))
        self.tracks = {k: Track(float(item.get(k, v))) for k, v in self.NUMBERS.items()}
        self.tracks["lum"] = Track(float(lum))
        self.tracks["brow"] = Track(self._brow(item.get("brow", "flat")))
        a = scene["_a"]
        self.poses, self.eyes, self.holds = [(a, item.get("pose", "stand"), 0.01, "out")], [(a, item.get("eyes", "dot"))], [(a, item.get("hold"))]
        self.clothes = [(a, item.get("wear"))]
        self.looks, self.aims = [(a, item.get("look", "auto"), 0.01)], [(a, item.get("aim", "front"))]
        self.hops, self.nods, self.shakes, self.drops, self.shocks = [], [], [], [], []
        for e in sorted(item["do"], key=lambda e: e["_at"]):
            t, d, how = e["_at"], e.get("for"), e.get("how", "smooth")
            for k in self.tracks:
                if k in e:
                    value = self._brow(e[k]) if k == "brow" else float(e[k])
                    if k == "x" and d is None:                   # about 420 units a second is a relaxed walk
                        self.tracks[k].add(t, value, clamp(abs(value - self.tracks[k].at(t)) / 420, 0.35, 2.2), how)
                    else:
                        self.tracks[k].add(t, value, 0.35 if d is None else d, how)
            if "pose" in e:
                self.poses.append((t, e["pose"], 0.28 if d is None or "x" in e else d, how))
            if "eyes" in e:
                self.eyes.append((t, e["eyes"]))
            if "hold" in e:
                self.holds.append((t, e["hold"]))
            if "wear" in e:
                self.clothes.append((t, e["wear"]))
            if "look" in e:
                self.looks.append((t, e["look"], 0.25))
            if "aim" in e:
                self.aims.append((t, e["aim"]))
            if "hop" in e:
                step = 0.30 + 0.0010 * float(e["hop"]) if d is None else d
                self.hops += [(t + i * (step + 0.04), float(e["hop"]) * 0.8 ** i, step) for i in range(int(e.get("times", 1)))]
            for k, box in (("nod", self.nods), ("shake", self.shakes)):
                if e.get(k):
                    box.append((t, int(e[k])))
            if e.get("sweat"):
                self.drops += [t + 0.55 * i for i in range(int(e["sweat"]))]
            if e.get("surprise"):
                self.shocks.append(t)
                self.hops.append((t, 60, 0.30))
        self.seed = sum(map(ord, self.name)) % 7 + 0.4 * scene["_a"]
        self.agrees = [l["_z"] - 0.15 for l in scene["lines"] if l["who"] not in (self.name, "narrator")]     # a small nod when somebody has spoken to them
        self._auto_look()
        self._swing()

    @staticmethod
    def _brow(v):
        return tuple(float(x) for x in (BROWS[v] if isinstance(v, str) else v))

    def _auto_look(self):
        """without orders a figure looks at whoever is speaking, and at the viewer when the narrator speaks"""
        done = []
        for i, (t, what, d) in enumerate(self.looks):
            until = self.looks[i + 1][0] if i + 1 < len(self.looks) else self.scene["_z"]
            done.append((t, "other" if what == "auto" else what, d))
            if what == "auto":
                for l in self.scene["lines"]:
                    if t < l["_a"] < until:
                        who = l["who"]
                        done.append((l["_a"] - 0.08, "other" if who == self.name else "front" if who == "narrator" else who, 0.3))
        self.looks = sorted(done, key=lambda x: x[0])

    def _swing(self):
        """a spring that is dragged along by the body: used for antenna, leaf and hair"""
        a, z, n = self.scene["_a"], self.scene["_z"], 120
        self._lag, x, v = [], 0.0, 0.0
        last, speed = self.place(a)[0], 0.0
        for i in range(int((z - a) * n) + 2):
            t = a + i / n
            here = self.place(t)[0]
            new = clamp((here - last) * n, -3000, 3000)
            force = -(new - speed) * 0.055 * n / 60 + sum(26 * math.exp(-(t - s) * 9) for s in self.shocks if 0 <= t - s < 0.5)
            last, speed = here, lerp(speed, new, 0.25)
            v += (-190 * x - 9 * v + force - speed * 0.05) / n
            x += v / n
            self._lag.append(clamp(x * 3.2, -1.6, 1.6))

    def lag(self, t):
        return self._lag[int(clamp((t - self.scene["_a"]) * 120, 0, len(self._lag) - 1))]

    def place(self, t):
        """world x and height of the feet"""
        ok, dx, dy, _, _, _ = presence(self.item, t)
        up = self.tracks["up"].at(t) - dy
        for a, h, d in self.hops:
            k = (t - a) / d
            if 0 < k < 1:
                up += h * 4 * k * (1 - k)
        return self.tracks["x"].at(t) + dx, up

    def speed(self, t):
        return (self.place(t + 0.02)[0] - self.place(t - 0.04)[0]) / 0.06

    def hands(self, t, loud=0.0):
        from .figures import hands
        v = hands(self.kind, self.poses[0][1], t, loud)
        for a, pose, d, how in self.poses[1:]:
            if t <= a:
                break
            v = mix(v, hands(self.kind, pose, t, loud), EASE["spring" if how == "smooth" else how](t, a, d))
        droop = self.tracks["droop"].at(t)
        return mix(v, hands(self.kind, "hug" if self.kind == "blob" else "stand", t), droop * 0.8) if droop > 0.01 and self.poses[-1][1] == "stand" else v

    def side(self, t):
        """which hand is busy: 1 right, -1 left"""
        pose, _ = latest([(a, p) for a, p, _, _ in self.poses], t, "stand")
        return -1 if isinstance(pose, str) and pose.endswith("left") else 1

    def hand(self, t, side=None):
        """world position of the busy hand"""
        x, up = self.place(t)
        s = self.size * self.tracks["scale"].at(t)
        h = self.hands(t)[0 if (side or self.side(t)) < 0 else 1]
        return x + h[0] * s, -up + h[1] * s - (24 * s if self.kind == "blob" else 0)

    def eye_line(self, t):
        x, up = self.place(t)
        return x, -up - (238 if self.kind == "blob" else 310) * self.size

    def toward(self, target, t, crew):
        """world point meant by a look or aim"""
        x, y = self.eye_line(t)
        if isinstance(target, (list, tuple)):
            return target[0], -target[1]
        if target == "other":
            others = [f for f in crew if f is not self]
            return min((f.eye_line(t) for f in others), key=lambda p: abs(p[0] - x), default=(x, y))
        for f in crew:
            if f.name == target:
                return f.eye_line(t)
        dx, dy = {"up": (0, -1), "down": (0, 1), "left": (-1, 0), "right": (1, 0)}.get(target, (0, 0))
        return x + dx * 900, y + dy * 900

    def gaze(self, t, crew):
        x, y = self.eye_line(t)
        v = (0.0, 0.0)
        for a, target, d in self.looks:
            if t <= a:
                break
            tx, ty = self.toward(target, t, crew)
            v = mix(v, (clamp((tx - x) / 330, -0.9, 0.9), clamp((ty - y) / 420, -0.9, 0.9)), smooth(t, a, d))
        return v

    def aim(self, t, crew):
        """angle of the torch in degrees, 0 = right, -90 = up"""
        hx, hy = self.hand(t)
        v = None
        for a, target in self.aims:
            if isinstance(target, (int, float)):
                g = float(target)
            else:
                tx, ty = self.toward("right" if target == "front" and self.side(t) > 0 else "left" if target == "front" else target, t, crew)
                g = math.degrees(math.atan2(ty - hy, tx - hx))
            if v is None:
                v = g
            elif t > a:
                v += ((g - v + 180) % 360 - 180) * smooth(t, a, 0.35)
        return v + 1.2 * math.sin(t * 2.1)

    def inside(self, t):
        """0-1: how far behind a doorway the figure still is, while it comes or goes through a door"""
        a, z = self.item["_at"], self.item["_out"]
        k = 1 - smooth(t, a + 0.15, 0.55) if self.item.get("enter") == "door" else 0
        return max(k, smooth(t, z, 0.45)) if self.item.get("exit") == "door" and z is not None and t > z else k

    def state(self, t, crew):
        """everything figures.py needs to paint this moment, or None when the figure is not there"""
        ok, _, _, grow, alpha, u = presence(self.item, t)
        if not ok:
            return None
        g = {k: tr.at(t) for k, tr in self.tracks.items()}
        x, up = self.place(t)
        loud, v = self.film.loud(self.name, t), self.speed(t)
        sq = 1 - 0.13 * g["droop"] + 0.03 * loud
        for a, h, d in self.hops:                                # crouch, stretch, land
            k = clamp(h / 120, 0.35, 1.2)
            sq += k * (-0.12 * bump(t, a - 0.10, 0.14) + 0.12 * bump(t, a, d) - 0.16 * bump(t, a + d - 0.02, 0.17))
        if self.item.get("enter") == "drop":
            sq -= 0.24 * bump(t, self.item["_at"] + 0.30, 0.2)
        if self.item.get("enter") == "pop":
            sq += 0.10 * bump(t, self.item["_at"], 0.25)
        lean = g["lean"] + clamp(v / 90, -16, 16) - (2 * g["droop"])
        lean += 1.3 * math.sin(t * 1.15 + self.seed)             # nobody stands perfectly still
        gx, gy = self.gaze(t, crew)
        gx += 0.22 * bump(t % 3.7, self.seed % 2.0, 0.9) * (1 if self.seed % 2 > 1 else -1)
        for a in self.agrees:
            gy += 0.55 * bump(t, a, 0.36)
        for a, n in self.nods:
            if 0 < t - a < n * 0.32:
                gy += 0.9 * abs(math.sin(math.pi * (t - a) / 0.32))
                sq -= 0.03 * abs(math.sin(math.pi * (t - a) / 0.32))
        for a, n in self.shakes:
            if 0 < t - a < n * 0.3:
                gx += 0.8 * math.sin(math.tau * (t - a) / 0.3)
                lean += 3 * math.sin(math.tau * (t - a) / 0.3)
        eyes, since = latest(self.eyes, t, "dot")
        shock = max([1 - smooth(t, a + 0.7, 0.2) for a in self.shocks if t >= a], default=0)
        if shock > 0.5 and eyes == "dot":
            eyes = "wide"
        from .figures import blink
        opened = min(blink(t, sum(map(ord, self.name)) % 7), 1 - 0.95 * bump(t, since - 0.02, 0.14) if since > self.scene["_a"] else 1)
        brow = g["brow"]
        if shock:
            brow = mix(brow, (1.1, 0.0), shock)
        walked = 0.0
        if self.kind == "person":
            walked = self.tracks["x"].at(t) + presence(self.item, t)[1]
        return {"t": t, "u": u, "x": x, "up": up, "sq": clamp(sq, 0.6, 1.4), "lean": lean, "scale": self.size * g["scale"] * grow, "alpha": alpha,
                "lum": g["lum"] * (1 - 0.30 * g["droop"]), "look": (clamp(gx, -1, 1), clamp(gy + 0.75 * g["droop"], -1, 1)), "eyes": eyes, "open": opened, "brow": brow,
                "hands": self.hands(t, loud), "power": g["power"] * (1 - 0.7 * g["droop"]), "face": g["face"], "glint": g["glint"], "loud": loud,
                "lag": self.lag(t) + 0.9 * g["droop"] + (0.25 * loud * math.sin(t * 21)), "walk": walked / 190, "stride": clamp(abs(v) / 260, 0, 1.1),
                "hold": latest(self.holds, t, None)[0], "wear": latest(self.clothes, t, None)[0], "inside": self.inside(t), "torch": g["torch"], "item": lambda c, layer: None}


class Prop:
    """an object: numbers are tracks, words and lists switch at their cue"""

    def __init__(self, scene, item, kinds):
        k = kinds[item["t"]]
        self.scene, self.item, self.kind = scene, item, k
        self.w, self.h = k["w"], k["h"]
        s = item.get("scale", 1.0)
        base = {"x": 0.0, "up": self.h / 2 * s if k["stands"] else 700.0, "scale": s, "rot": 0.0, "alpha": 1.0, **k["defaults"]}
        base.update({key: v for key, v in item.items() if key not in ("t", "id", "at", "out", "enter", "exit", "front", "do", "note", "sound") and not key.startswith("_")})
        self.tracks, self.words = {}, {}
        for key, v in base.items():
            if isinstance(v, (int, float)) and not isinstance(v, bool):
                self.tracks[key] = Track(float(v))
            else:
                self.words[key] = [(-1e9, v)]
        self.swings, self.hops = [], []
        if item.get("enter") == "drop":
            self.swings.append((item.get("_at", 0) + 0.3, 7))
        for e in sorted(item.get("do", []), key=lambda e: e["_at"]):
            t, d, how = e["_at"], e.get("for", 0.4), e.get("how", "smooth")
            for key, v in e.items():
                if key in self.tracks and isinstance(v, (int, float)):
                    self.tracks[key].add(t, float(v), d, how)
                elif key in base:
                    self.words.setdefault(key, [(-1e9, base[key])]).append((t, v))
            if e.get("swing"):
                self.swings.append((t, float(e["swing"])))
            if e.get("hop"):
                self.hops.append((t, float(e["hop"]), 0.34))
        q = item.get("content")
        self.child = None
        if q:
            q.setdefault("_at", item.get("_at", 0))
            self.child = Prop(scene, {**q, "wires": 0, "x": 0, "up": 0}, kinds)

    def place(self, t):
        ok, dx, dy, _, _, _ = presence(self.item, t)
        up = self.tracks["up"].at(t) - dy + sum(h * 4 * k * (1 - k) for a, h, d in self.hops for k in [(t - a) / d] if 0 < k < 1)
        return self.tracks["x"].at(t) + dx, -up

    def angle(self, t):
        r = self.tracks["rot"].at(t)
        if self.tracks.get("wires") and self.tracks["wires"].start:
            r += 0.5 * math.sin(t * 1.3 + self.tracks["x"].start)
        return r + sum(s * math.exp(-(t - a) * 1.9) * math.sin((t - a) * 6.5) for a, s in self.swings if t > a)

    def values(self, t):
        return {**{k: latest(v, t, None)[0] for k, v in self.words.items()}, **{k: tr.at(t) for k, tr in self.tracks.items()}}

    def draw(self, c, t):
        from .draw import group, here
        """returns True when it can be seen"""
        ok, _, _, grow, alpha, u = presence(self.item, t)
        if not ok:
            return False
        p, (x, y) = self.values(t), self.place(t)
        p["u"] = u
        if self.child:
            p["content"] = {"_w": self.child.w, "_h": self.child.h, "_draw": lambda c, t, u: self.child.paint(c, t, u)}
        hang = 1500 if self.tracks.get("wires") and self.tracks["wires"].start else 0       # things on wires swing from the ceiling
        c.save()
        c.translate(x, y - hang)
        c.rotate(self.angle(t))
        c.translate(0, hang)
        with group(c, 0, 0, 0, p["scale"] * grow, alpha * p["alpha"]):
            p["at"] = here(c)
            self.call(c, p, t)
        c.restore()
        return grow > 0.7 and alpha * p["alpha"] > 0.3

    def through(self, c, t, figure):
        """paint a figure inside this doorway, then the open leaf once more on top of it"""
        from .draw import rounded
        (x, y), k, stage = self.place(t), self.tracks["scale"].at(t), c.getTotalMatrix()
        c.save()
        c.translate(x, y)
        c.scale(k, k)
        c.clipPath(rounded(-140, -270, 280, 640, 10))
        c.setMatrix(stage)
        figure()
        c.restore()
        c.save()
        c.translate(x, y)
        c.scale(k, k)
        self.call(c, {**self.values(t), "u": t - self.item["_at"], "at": (0, 0), "leaf": True}, t)
        c.restore()

    def paint(self, c, t, u):
        from .draw import here
        p = self.values(t)
        p.update(u=u, at=here(c))
        c.save()
        c.scale(p["scale"], p["scale"])
        self.call(c, p, t)
        c.restore()

    def call(self, c, p, t):
        try:
            self.kind["fn"](c, p, t)
        except Exception as e:
            import traceback
            last = traceback.extract_tb(e.__traceback__)[1:]
            own = next((f for f in last if f.filename.endswith("props.py")), last[-1] if last else None)
            raise SystemExit(f"{self.scene['id']}: the prop {self.item['t']!r} failed" + (f" at {own.filename}:{own.lineno}: {own.line}" if own else "") + f"\n  {type(e).__name__}: {e}")


def frames(t):
    return t * FPS
