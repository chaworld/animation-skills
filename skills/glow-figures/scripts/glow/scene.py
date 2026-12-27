"""One moment of the film as a picture."""
import math

import numpy as np

from . import figures, words
from .draw import Cam, Stage, brush, clamp, into, lerp, out, rgb, smooth, white
from .draw import beam as draw_beam
from .film import FPS, W
from .motion import Figure, Prop, Track, latest

HEAD = {"blob": 420, "person": 470}


def plain(say):
    """what a narrator's line looks like on screen when nothing else is asked for"""
    return " ".join("".join(c if c.isalnum() or c in "%+-.:$/" else " " for c in say).split())


class Painter:
    def __init__(self, film):
        import os
        words.load(os.path.join(film.build, "fonts"))
        self.film, self.stage, kinds = film, Stage(), film.load_props()
        self.scenes = [Scene(film, s, kinds) for s in film.scenes]
        for a, b in zip(self.scenes, self.scenes[1:]):
            a.whip_out = b.s.get("in") == "whip"

    def scene(self, t):
        return next((s for s in self.scenes if s.a <= t + 1e-6 < s.z), self.scenes[-1])

    def frame(self, n, most=16):
        """frame n as uint8 rgb. Fast movement is painted several times and averaged, like a camera shutter"""
        t = n / FPS
        s = self.scene(t)
        k = min(most, s.samples(t)) if most > 1 else 1
        acc = 0
        for i in range(k):
            s.paint(self.stage, min(t + i / k * 0.62 / FPS, s.z - 1e-4))
            acc = acc + self.stage.bloom().astype(np.float32)
        return self.stage.develop(acc / k, n)


class Scene:
    def __init__(self, film, s, kinds):
        self.film, self.s, self.a, self.z, self.whip_out = film, s, s["_a"], s["_z"], False
        self.figures = [Figure(film, s, a) for a in s["figures"]]
        self.props = [Prop(s, p, kinds) for p in s["props"]]
        self.kinds, self.held = kinds, {}
        xs = [f.item.get("x", 0) for f in self.figures] or [0]
        first = {"x": sum(xs) / len(xs), "zoom": 1.25, "floor": 1500}
        cams = s.get("camera", [])
        if cams and cams[0]["_at"] <= self.a + 1e-6:
            first.update({k: v for k, v in cams[0].items() if k in first})
        self.cam = {k: Track(float(v)) for k, v in first.items()}
        self.quakes = [(e["_at"], float(e["shake"])) for e in cams if e.get("shake")]
        for e in cams:
            if e["_at"] > self.a + 1e-6:
                for k in self.cam:
                    if k in e:
                        self.cam[k].add(e["_at"], float(e[k]), e.get("for", 0.6), e.get("how", "smooth"))
        self.light, self.alarm = Track(1.0), Track(0.0)
        for key, track in (("light", self.light), ("alarm", self.alarm)):
            for e in s.get(key, []):
                if e["_at"] <= self.a + 1e-6:
                    track.start = float(e.get("to", 1))
                else:
                    track.add(e["_at"], float(e.get("to", 1)), e.get("for", 0.35))
        self.spots = sorted([(e["_at"], e["on"]) for e in s.get("light", []) if "on" in e], key=lambda e: e[0])
        self._words()

    def _words(self):
        st, shown = {"y": 440, "size": 104, "big": 150, **self.s.get("text", {})}, []
        for l in self.s["lines"]:
            show, spoken = l.get("show"), l["who"] != "narrator"
            if show is False:
                continue
            as_bubble = l.get("bubble", spoken and show is None)
            if show is None:
                show = l["say"].rstrip("。") if as_bubble else plain(l["say"])
            shown.append((l, show, as_bubble))
        self.lines, self.bubbles, last = [], [], None
        for i, (l, show, as_bubble) in enumerate(shown):
            later = [m for m, _, b in shown[i + 1:] if b == as_bubble or not as_bubble]
            end = self.z + 0.2 if l.get("keep") or not later else later[0]["_a"] - 0.12
            if as_bubble:
                end = min(self.z + 0.2, max(l["_z"] + 0.5, l["_a"] + 1.1)) if not l.get("keep") else self.z + 0.2
                nxt = next((m for m, _, b in shown[i + 1:] if b and m["who"] == l["who"]), None)
                self.bubbles.append((l, show, l["_a"] - 0.04, min(end, nxt["_a"] - 0.03) if nxt else end))
                continue
            y = l.get("y") or (last.box[3] + l.get("size", st["size"]) * 1.05 if last and last.end > l["_a"] else st["y"])
            last = words.Line(show, l["say"], l["_on"], l["_a"], end, y, l.get("size", st["size"]), l.get("big", st["big"]))
            self.lines.append(last)

    # ---------- camera and blur
    def camera(self, t):
        g = {k: tr.at(t) for k, tr in self.cam.items()}
        zoom = g["zoom"] * (1 + 0.010 * (t - self.a))            # always creeping closer, so nothing is ever frozen
        x, floor = g["x"], g["floor"]
        if self.s.get("in") == "whip":
            x -= (1 - out(t, self.a, 0.36)) * 760 / zoom
        if self.whip_out:
            x += into(t, self.z - 0.15, 0.15, 2) * 520 / zoom
        for a, k in self.quakes:
            if t > a:
                q = k * math.exp(-(t - a) * 6)
                x, floor = x + q * math.sin(t * 71), floor + q * math.cos(t * 83)
        return Cam(x, floor, zoom)

    def samples(self, t):
        """how many times to paint this frame: about one per 7 pixels of movement"""
        def points(t):
            c, got = self.camera(t), []
            for f in self.figures:
                x, up = f.place(t)
                got += [c.screen(x, -up), c.screen(*f.hand(t, 1)), c.screen(*f.hand(t, -1))]
            for p in self.props:
                x, y = p.place(t)
                got += [c.screen(x, y), c.screen(x + 150 * math.cos(math.radians(p.angle(t) * 6)), y)]
            return got
        a, b = points(t), points(min(t + 0.62 / FPS, self.z - 1e-4))
        far = max((math.dist(p, q) for p, q in zip(a, b) if -400 < p[0] < W + 400), default=0)
        return int(clamp(math.ceil(far / 7), 1, 16))

    def spot(self, t, cam):
        """the ceiling light follows whoever speaks, unless told where to go"""
        where = lambda x: clamp(cam.screen(x, 0)[0], 140, W - 140)
        find = {f.name: f for f in self.figures}
        place = lambda w: where(find[w].place(t)[0]) if w in find else where(w) if isinstance(w, (int, float)) else W / 2
        v, keys = W / 2, self.spots or [(l["_a"], l["who"]) for l in self.s["lines"]]
        for a, w in keys:
            if t > a or a <= self.a + 1e-6:
                v = lerp(v, place(w), 1 if a <= self.a + 1e-6 else smooth(t, a - 0.1, 0.5))
        return v

    # ---------- paint
    def paint(self, stage, t):
        """returns what a layout check needs: [(kind, name, (x0, y0, x1, y1))] in screen pixels"""
        cam, seen, beams = self.camera(t), [], []
        c = stage.begin(t, cam, self.spot(t, cam), self.light.at(t), self.alarm.at(t), W / 2, self.s.get("floor", 1))
        for front in (False, True):
            for p in self.props:
                if bool(p.item.get("front")) == front and p.draw(c, t) and p.kind["solid"]:
                    (x, y), k = p.place(t), p.tracks["scale"].at(t)
                    x0, y0 = cam.screen(x - p.w / 2 * k, y - (p.h / 2 + (96 if p.words.get("label", [(0, "")])[-1][1] else 0)) * k)
                    seen.append(("front" if front else "prop", p.item["t"], (x0, y0, *cam.screen(x + p.w / 2 * k, y + p.h / 2 * k))))
            for f in self.figures:
                if bool(f.item.get("front")) == front:
                    door = self._doorway(f, t)
                    if door:                                     # behind the frame, then the open leaf over it
                        door.through(c, t, lambda: self._figure(c, stage, cam, f, t, seen, beams))
                    else:
                        self._figure(c, stage, cam, f, t, seen, beams)
        c = stage.flatten()
        for hx, hy, angle, on in beams:
            c.save()
            c.setMatrix(cam.matrix())
            r = math.radians(angle)
            draw_beam(c, hx + 90 * math.cos(r), hy + 90 * math.sin(r), angle, 1300, 15, on * 0.8, t)
            c.restore()
        if self.s.get("out") == "iris":
            self._iris(stage, cam, t)
        for l in self.lines:
            if l.draw(c, t):
                seen.append(("words", "".join(ch for _, _, r in l.rows for ch, *_ in r), l.box))
        for l, show, a, z in self.bubbles:
            if a <= t <= z:
                f = next((f for f in self.figures if f.name == l["who"]), None)
                x, y, tail = W / 2, 700, False
                if "from" in l:                                  # a voice out of a phone, a door, a box
                    (x, y), tail = cam.screen(l["from"][0], -l["from"][1]), True
                    x, y = clamp(x, 90, W - 90), max(y, 330)
                elif f and f.state(t, self.figures):
                    tail = True
                    fx, up = f.place(t)
                    x, y = cam.screen(fx, -up - figures.height(f.cast) * f.size * f.tracks["scale"].at(t))
                    x, y = clamp(x, 90, W - 90), max(y - 14, 330)
                b = words.bubble(c, show, x, y, t, a, z, l.get("size", 72), bool(l.get("key")), tail)
                if b:
                    seen.append(("bubble", show, b))
        for n in self.s.get("notes", []):
            z = n["_out"] if n["_out"] is not None else self.z + 1
            k = smooth(t, n["_at"], 0.35) * (1 - smooth(t, z - 0.2, 0.2))
            if k > 0.01:
                size, y = n.get("size", 50), n.get("y", 900)
                x = n.get("x", W / 2)
                words.text(c, n["text"], x, y, size, white(1, 0.4 * k), "round", blur=12)
                w = words.text(c, n["text"], x, y, size, white(n.get("lum", 0.9), k), "round")
                seen.append(("words", n["text"], (x - w / 2, y - size, x + w / 2, y + size * 0.2)))
        dark = max(1 - smooth(t, self.a, 0.5) if self.s.get("in") == "dark" else 0, smooth(t, self.z - 0.55, 0.45) if self.s.get("out") == "dark" else 0)
        if dark > 0:
            c.drawPaint(brush(rgb((0, 0, 0), dark)))
        return seen

    def _doorway(self, f, t):
        """the door a figure is stepping through right now"""
        k = f.inside(t)
        doors = [p for p in self.props if p.item["t"] == "door"]
        return min(doors, key=lambda p: abs(p.place(t)[0] - f.place(t)[0])) if k > 0.02 and doors else None

    def _worn(self, item, base):
        """a prop held in the hand or worn on the body"""
        if id(item) not in self.held:
            self.held[id(item)] = Prop(self.s, {**base, **item, "wires": 0, "_at": self.a - 9, "_out": None}, self.kinds)
        return self.held[id(item)]

    def _iris(self, stage, cam, t):
        k = into(t, self.z - 1.25, 0.45, 2)
        if k <= 0:
            return
        f = next((f for f in self.figures if f.name == self.s.get("iris")), self.figures[0] if self.figures else None)
        x, y = (cam.screen(f.eye_line(t)[0], f.eye_line(t)[1] - 40)) if f else (W / 2, 1100)
        stage.iris(x, y, lerp(1500, 215 * cam.zoom, out(t, self.z - 1.25, 0.45, 2)) * (1 - smooth(t, self.z - 0.42, 0.16)))

    def _figure(self, c, stage, cam, f, t, seen, beams):
        st = f.state(t, self.figures)
        if not st:
            return
        hold, on = st["hold"], clamp(st["torch"])
        if hold and hold != "nothing" and on > 0.01:             # a torch, or a phone or bulb used as one
            beams.append((*f.hand(t), f.aim(t, self.figures), on * st["alpha"]))
        if hold == "torch":
            angle = f.aim(t, self.figures)
            hx, hy = st["hands"][0 if f.side(t) < 0 else 1]
            local = angle - st["lean"]

            def item(c, layer):
                if layer == "under":
                    figures.torch(c, hx, hy, local, on)
            st["item"] = item
        elif isinstance(hold, dict):
            p = self._worn(hold, {"scale": 0.6, "x": 0, "up": 0})
            pose, _ = latest([(a, q) for a, q, _, _ in f.poses], t, "stand")
            lx, rx = st["hands"][0], st["hands"][1]
            hx, hy = ((lx[0] + rx[0]) / 2, (lx[1] + rx[1]) / 2) if pose in ("carry", "hug", "type") else rx if f.side(t) > 0 else lx

            def item(c, layer):
                if layer == "under":
                    c.save()
                    c.translate(hx, hy - p.h * p.tracks["scale"].start * 0.32)
                    p.paint(c, t, t - self.a)
                    c.restore()
            st["item"] = item
        if isinstance(st["wear"], dict):
            w, inner = self._worn(st["wear"], {"x": 0}), st["item"]

            def dressed(c, layer):
                inner(c, layer)
                if layer == "over":
                    c.save()
                    c.translate(w.tracks["x"].at(t), -w.tracks["up"].at(t))
                    c.rotate(w.tracks["rot"].at(t))
                    w.paint(c, t, t - self.a)
                    c.restore()
            st["item"] = dressed
        k = st["inside"]
        if k > 0:                                                # further back: a little smaller and higher
            st["scale"] *= 1 - 0.14 * k
            st["up"] += 16 * k
        c.save()
        if st["alpha"] < 0.995:
            c.saveLayer(None, brush(rgb((255, 255, 255), st["alpha"])))
        (figures.blob if f.kind == "blob" else figures.person)(c, f.cast, st)
        if st["alpha"] < 0.995:
            c.restore()
        c.restore()
        s = st["scale"]
        side = 1 if f.kind == "blob" else 0.9
        for i, a in enumerate(f.drops):                          # drops of sweat fly off the head
            u = (t - a) / 0.8
            if 0 < u < 1:
                q = -1 if i % 2 else 1
                figures.sweat(c, st["x"] + q * (106 + 26 * u) * s * side, -st["up"] - (330 - 70 * u * u + 20 * u) * s, s, (1 - u) * smooth(u, 0, 0.15))
        stage.pool(st["x"], st["lum"] * st["alpha"] * clamp(1 - st["up"] / 500), 230 * s)
        x, y = cam.screen(st["x"], -st["up"] - (238 if f.kind == "blob" else 318) * s)
        z = cam.zoom * s
        if st["alpha"] > 0.5:
            seen.append(("face", f.name, (x - 92 * z, y - 70 * z, x + 92 * z, y + 70 * z)))
