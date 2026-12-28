"""One moment of the film as a picture: background, actors and objects, then headline, caption, tags and footnote on top."""
import math
import random

import numpy as np
import skia

from . import figures, pen, words
from .film import FPS
from .motion import Figure, Prop, Track, latest, presence
from .props import nib
from .pen import CREAM, H, TAU, W, brush, clamp, color, group, lerp, linear, poly, rgb, smooth, spring

FLOOR = 1302                                                     # screen height of the floor
TURN = 0.55                                                      # how long one scene takes to give way to the next


class Painter:
    def __init__(self, film):
        import os
        words.load(os.path.join(film.build, "fonts"))
        self.film, kinds = film, film.load_props()
        self.scenes = [Scene(film, s, kinds) for s in film.scenes]
        self.chapters = []                                       # [(name, first second, last second)]
        for s in film.scenes:
            if s.get("chapter") or not self.chapters:
                self.chapters.append([s.get("chapter", ""), s["_a"], s["_z"]])
            self.chapters[-1][2] = s["_z"]

    def scene(self, t):
        return next((s for s in self.scenes if s.a <= t + 1e-6 < s.z), self.scenes[-1])

    def layer(self, s, t):
        surface = skia.Surface(W, H)
        self.paint(surface.getCanvas(), s, t)
        return surface.makeImageSnapshot()

    def paint(self, c, s, t):
        """the whole picture of one scene. Returns what the layout check needs: [(kind, name, (x0, y0, x1, y1))]"""
        pen.NIGHTFALL[0] = s.night
        pen.background(c, t, s.night)
        seen = s.paint(c, t)
        spans = [(a, z) for _, a, z in self.chapters]
        words.header(c, t, self.film.data.get("brand", ""), spans, next((n for n, a, z in reversed(self.chapters) if s.a >= a - 1e-6), ""), s.night)
        seen += s.paint_words(c, t)
        if s.night:
            pen.vignette(c)
        pen.grain(c, 0.75 if s.night else 1.0)
        return seen

    def frame(self, n):
        """frame n as uint8 rgb"""
        t = pen.NOW[0] = n / FPS
        i = max(k for k, s in enumerate(self.scenes) if s.a - 0.14 <= t or k == 0)
        s, before, a = self.scenes[i], self.scenes[i - 1], self.scenes[i].a - 0.14
        surface = skia.Surface(W, H)
        c = surface.getCanvas()
        how = s.s.get("in", "auto")
        if i == 0 or t - a >= TURN or how == "cut":
            self.paint(c, s if how != "cut" or t >= s.a or i == 0 else before, t)
        else:
            q = (t - a) / TURN
            e = q * q * (3 - 2 * q)
            e = 0.35 * e * e * (3 - 2 * e) + 0.65 * e
            old, new = self.layer(before, t), self.layer(s, t)
            if how == "tear" or how == "auto" and s.night != before.night:
                self._tear(c, old, new, e, i)
            else:                                                # same light: the camera moves on to the next sheet
                c.drawImage(old, -e * W, 0)
                c.drawImage(new, (1 - e) * W, 0)
                x, k = (1 - e) * W, 0.12 * math.sin(math.pi * e)
                edge = linear(x - 60, 0, x + 60, 0, [rgb((40, 30, 20), 0), rgb((40, 30, 20), k), rgb((40, 30, 20), 0)])
                c.drawRect(skia.Rect.MakeXYWH(x - 60, 0, 120, H), brush(shader=edge))
        z = self.film.total / FPS
        if t > z - 0.6:
            c.drawPaint(brush(rgb((8, 14, 18), smooth(t, z - 0.6, 0.55))))
        return surface.toarray(colorType=skia.kRGBA_8888_ColorType)[..., :3]

    @staticmethod
    def _tear(c, old, new, e, seed):
        """day and night change places: a sheet with a torn edge is pulled up from below"""
        r, x, y = random.Random(seed), np.arange(-20, W + 40, 12.0), lerp(H + 90, -140, e)
        o = np.zeros(len(x))
        for k, a in ((1, 0.5), (3, 0.3), (7, 0.18), (17, 0.10), (41, 0.07)):
            o += a * np.sin(TAU * (k * x / W + r.random()))
        edge = np.c_[x, y + o * 26 + (x / W - 0.5) * 60]
        c.drawImage(old, 0, -e * 120)
        corners = [[W + 40, H + 200], [-40, H + 200]]
        torn = np.vstack([np.c_[edge[:, 0], edge[:, 1] - 20 - 8 * np.sin(edge[:, 0] * 0.05)], corners])
        c.drawPath(poly(torn + (0, -14)), brush(rgb((0, 0, 0), 0.40), blur=20))
        c.drawPath(poly(torn), brush(rgb((252, 248, 240))))
        c.save()
        c.clipPath(poly(np.vstack([edge, corners])), skia.ClipOp.kIntersect, True)
        c.drawImage(new, 0, 0)
        c.restore()


class Cam:
    def __init__(self, x, up, zoom):
        self.x, self.up, self.zoom = x, up, zoom

    def screen(self, x, y):
        """world (x, y downwards from the floor) to picture"""
        return W / 2 + (x - self.x) * self.zoom, FLOOR + (y + self.up) * self.zoom

    def apply(self, c):
        c.translate(*self.screen(0, 0))
        c.scale(self.zoom, self.zoom)


class Scene:
    def __init__(self, film, s, kinds):
        self.film, self.s, self.a, self.z, self.night = film, s, s["_a"], s["_z"], bool(s.get("night"))
        self.figures = [Figure(film, s, a) for a in s["figures"]]
        self.props = [Prop(s, p, kinds) for p in s["props"]]
        self.kinds, self.held = kinds, {}
        first, cams = {"x": 0.0, "up": 0.0, "zoom": 1.0}, s.get("camera", [])
        if cams and cams[0]["_at"] <= self.a + 1e-6:
            first.update({k: float(v) for k, v in cams[0].items() if k in first})
        self.cam = {k: Track(v) for k, v in first.items()}
        for e in cams:
            if e["_at"] > self.a + 1e-6:
                for k in self.cam:
                    if k in e:
                        self.cam[k].add(e["_at"], float(e[k]), e.get("for", 1.2), e.get("how", "smooth"))
        self.captions = [(q, a, z) for l in s["lines"] if l.get("sub") is not False for q, a, z in words.phrases(l)]

    def camera(self, t):
        g = {k: tr.at(t) for k, tr in self.cam.items()}
        q = clamp((t - self.a) / max(0.1, self.z - self.a), 0, 1.2)
        return Cam(g["x"], g["up"], g["zoom"] * (1 + 0.030 * q))  # always creeping closer, so nothing is ever frozen

    def paint(self, c, t):
        cam, seen = self.camera(t), []
        c.save()
        cam.apply(c)
        for front in (False, True):
            for p in self.props:
                if bool(p.item.get("front")) == front and p.draw(c, t):
                    (x, y), k = p.place(t), p.tracks["scale"].at(t)
                    if p.item["t"] == "arrow" and p.tracks["draw"].at(t) > 0.5:
                        dx, dy, by = (p.tracks[n].at(t) * k for n in ("dx", "dy", "belly"))
                        px, py = x + dx / 2 + dy * by / k / 2, y - dy / 2 + dx * by / k / 2      # the highest or lowest point of the bow
                        xs, ys = (x, x + dx, px), (y, y - dy, py)
                        seen.append(("mark", "arrow", (*cam.screen(min(xs) - 12, min(ys) - 12), *cam.screen(max(xs) + 12, max(ys) + 12))))
                    if not p.kind["solid"]:
                        continue
                    seen.append(("front" if front else "prop", p.item["t"], (*cam.screen(x - p.w / 2 * k, y - p.h / 2 * k), *cam.screen(x + p.w / 2 * k, y + p.h / 2 * k))))
            for f in self.figures:
                if bool(f.item.get("front")) == front:
                    self._figure(c, cam, f, t, seen)
        c.restore()
        return seen

    def _figure(self, c, cam, f, t, seen):
        st = f.state(t, self.figures)
        if not st:
            return
        hold, held_at = st["hold"], None
        if isinstance(hold, dict):
            if id(hold) not in self.held:
                self.held[id(hold)] = Prop(self.s, {"scale": 0.5, **hold, "x": 0, "up": 0, "_at": self.a - 9, "_out": None}, self.kinds)
            p = self.held[id(hold)]
            pose, _ = latest([(a, q) for a, q, _, _ in f.poses], t, "stand")
            (lx, ly), (rx, ry) = st["hands"]
            both = pose in ("carry", "hug", "type")
            hx, hy = ((lx + rx) / 2, (ly + ry) / 2) if both else (rx, ry) if f.side(t) > 0 else (lx, ly)
            hx, hy = hx + hold.get("x", 0), hy - hold.get("up", p.h * p.tracks["scale"].start * (0.5 if pose == "carry" else 0.18))

            k = p.tracks["scale"].start
            held_at = None if pose == "carry" else (hx, hy, p.w * k / 2, p.h * k / 2)

            def item(c, layer):
                if layer == ("behind" if pose == "carry" else "over"):
                    c.save()
                    c.translate(hx, hy)
                    c.rotate(p.angle(t))
                    p.paint(c, t, t - self.a)
                    c.restore()
            st["item"] = item
        target = f.item.get("write_on")
        page = next((p for p in self.props if p.item.get("id") == target), None) if target else None
        if page and presence(page.item, t)[0]:                   # the hand follows the words as they appear
            v = page.values(t)
            if 0.001 < v.get("write", 1) < 0.999:
                (px, py), (nx, ny) = page.place(t), nib(page.item["t"], v)
                a, k = math.radians(page.angle(t)), page.tracks["scale"].at(t)
                nx, ny = px + k * (nx * math.cos(a) - ny * math.sin(a)), py + k * (nx * math.sin(a) + ny * math.cos(a))
                fx, up = f.place(t)
                s, busy = st["scale"], 1 if nx >= fx else 0
                hx, hy = (nx - fx) / s + 34 + 4 * math.sin(t * 19), (ny + up - f.sink()) / s + 26 + 3 * math.sin(t * 31)
                near = smooth(min(v["write"], 1 - v["write"]), 0, 0.1)    # there and back without a jump
                both = list(st["hands"])
                both[busy] = hx, hy = lerp(both[busy][0], hx, near), lerp(both[busy][1], hy, near)
                st["hands"] = tuple(both)

                def pencil(c, layer, hx=hx, hy=hy, near=near):
                    if layer == "over":
                        with group(c, hx - 34, hy - 26, -42, 1, near):
                            c.translate(70, 0)
                            self.kinds["pencil"]["fn"](c, {"tip": 0.0, "u": 1.0}, t)
                st["item"] = pencil
        st["up"] -= f.sink()
        with group(c, a=st["alpha"]):
            if self.night:                                       # a thin rim of light, otherwise dark hair and ink sink into the night
                rim = skia.Paint(ImageFilter=skia.ImageFilters.DropShadow(0, 0, 2.6, 2.6, rgb((206, 226, 226), 0.75)))
                x, y, r = st["x"], -st["up"], 700 * st["scale"]
                c.saveLayer(skia.Rect.MakeLTRB(x - r, y - r, x + r, y + r * 0.3), rim)
            (figures.creature if f.kind == "creature" else figures.person)(c, f.cast, st)
            if self.night:
                c.restore()
        s = st["scale"]
        for i, a in enumerate(f.drops):                          # drops of sweat fly off the head
            u = (t - a) / 0.8
            if 0 < u < 1:
                q, top = -1 if i % 2 else 1, 230 if f.kind == "creature" else 470
                figures.sweat(c, st["x"] + q * (112 + 26 * u) * s, -st["up"] - (top - 70 * u * u + 20 * u) * s, s * 1.2, (1 - u) * smooth(u, 0, 0.15))
        if st["alpha"] > 0.5:
            x, y = cam.screen(st["x"], -st["up"] - (178 if f.kind == "creature" else 432) * s)
            k = cam.zoom * s
            seen.append(("face", f.name, (x - 78 * k, y - 56 * k, x + 78 * k, y + 56 * k)))
            x, y, w, h = *cam.screen(st["x"], -st["up"]), *((104, 268) if f.kind == "creature" else (84, 530))
            seen.append(("body", f.name, (x - w * k, y - h * k, x + w * k, y - (128 * k if f.item.get("seated") and f.kind == "person" else 0))))
            if isinstance(hold, dict) and held_at:
                hx, hy, hw, hh = held_at
                x, y = cam.screen(st["x"] + hx * s, -st["up"] + hy * s)
                seen.append(("held", f"{hold['t']} in the hand of {f.name}", (x - hw * k, y - hh * k, x + hw * k, y + hh * k)))

    # ---------- everything people read
    def paint_words(self, c, t):
        cam, seen, s = self.camera(t), [], self.s
        for i, n in enumerate(s.get("labels", [])):
            k = self._shown(n, t)
            if k > 0.01:
                to = n.get("to")
                b = words.tag(c, n["text"], *cam.screen(n.get("x", 0), -n.get("up", 700)), k, n.get("size", 46), color(n.get("fill"), CREAM),
                              cam.screen(to[0], -to[1]) if to else None, 600 + i * 4)
                seen.append(("words", n["text"], b))
        for i, n in enumerate(s.get("bubbles", [])):
            k = self._shown(n, t)
            f = next((f for f in self.figures if f.name == n["who"]), None)
            if k > 0.01 and f and presence(f.item, t)[0]:
                x, up = f.place(t)
                hx, hy = cam.screen(x, -(up - f.sink()) - figures.height(f.kind) * f.size * f.tracks["scale"].at(t))
                size = n.get("size", 48)
                bx, by = cam.screen(n["x"], -n["up"]) if "x" in n and "up" in n else (hx, hy)
                rows = n["text"].split("|")
                half = max(words.width(r, size, "kai") for r in rows) / 2 + 40
                high = len(rows) * size * 0.64 + 26
                if not ("x" in n and "up" in n):
                    bx, by = clamp(hx + n.get("x", 0), 34 + half, W - 34 - half), hy - high - 30
                seen.append(("bubble", n["text"], words.bubble(c, n["text"], bx, max(by, 440 + high), k, (hx, hy + 6), size, 640 + i)))
        if s.get("title"):
            seen.append(("title", " ".join(s["title"]), words.headline(c, s["title"], t, self.a, self.night, bool(s.get("_still")) or self.a == 0)))
        cur = next(((q, a, z) for q, a, z in reversed(self.captions) if t >= a - 0.06), None)
        end = s.get("closing")
        if cur and not (end and t > end["_at"] + 0.35) and t < cur[2] + 1.2:
            seen.append(("caption", cur[0], words.caption(c, cur[0], t, cur[1], self.night)))
        if s.get("source"):
            b = words.footnote(c, s["source"], t, s["_source_at"], self.night)
            if b:
                seen.append(("note", s["source"][0], b))
        if end:
            b = words.closing(c, end["text"], end.get("small", []), t, end["_at"])
            if b:
                seen.append(("words", end["text"], b))
        return [x for x in seen if x[2]]

    @staticmethod
    def _shown(n, t):
        k = spring(t, n["_at"], 1.9, 0.55)
        return k * (1 - smooth(t, n["_out"], 0.2)) if n["_out"] is not None else k
