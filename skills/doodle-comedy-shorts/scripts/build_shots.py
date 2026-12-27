#!/usr/bin/env python3
"""Turn a per-film shots.py into shots.json for Remotion, then run the framing checker.

  python3 build_shots.py --project film/ --shots shots.py

shots.py defines   def spec(shot, h): return layers, camera_keys
where `h` (one block = consecutive lines sharing a shot name) gives:
  h.fr / h.to        block start / end frame        h.n  number of lines     h.i0  first line index
  h.st(j) h.en(j)    start / end frame of line j    h.cm(j) after the comma (or the line midpoint)
  h.mid(j, r)        a fraction r into line j
and these builders are injected into the module: Ly, P, F, K (see references/shot-spec.md).
Exit code 1 when the checker finds a problem, so a pipeline stops before rendering.
"""
import argparse, importlib.util, json, os, sys
from PIL import Image

def K(f, s, x, y, snap=False, free=False): return {"f": int(f), "s": s, "x": x, "y": y, "snap": snap, "free": free}
def F(f, s, kx, ky, snap=False, sy=280, free=False):
    """Camera key that puts world point (kx,ky) at screen (180, sy). sy=280 keeps the key item above the subtitle band."""
    return K(f, s, kx, ky + (320 - sy) / s, snap, free)
def Ly(n, role="bg", **kw):
    d = {"n": n, "role": role}; d.update({("from" if k == "frm" else k): v for k, v in kw.items()}); return d
def P(n, f, role="hint", **kw):
    d = {"n": n, "role": role, "from": int(f), "pop": True}; d.update({("from" if k == "frm" else k): v for k, v in kw.items()}); return d

def hold(cam, lead=3):
    """A snap key means 'punch in NOW': keep the camera where it was until 3 frames before it, even if the last key is long ago."""
    out = []
    for k in sorted(cam, key=lambda k: k["f"]):
        if k["snap"] and out and k["f"] - out[-1]["f"] > lead: out.append({**out[-1], "f": k["f"] - lead, "snap": False})
        out.append(k)
    return out

def inside(cam):
    """Keep the camera on the 360x640 drawing: beyond its edge there is only white. K(..., free=True) or F(..., free=True) allows it."""
    out = []
    for k in cam:
        k = dict(k)
        if not k.pop("free", False):
            mx, my = min(180, 180 / k["s"]), min(320, 320 / k["s"])
            k["x"], k["y"] = min(max(k["x"], mx), 360 - mx), min(max(k["y"], my), 640 - my)
        out.append(k)
    return out

class Block:
    def __init__(self, b):
        self.lines = b["lines"]; self.fr = b["from"]; self.to = b["to"]; self.n = len(self.lines); self.i0 = self.lines[0]["i"]; self.shot = b["shot"]
    def st(self, j): return self.lines[j]["startF"]
    def en(self, j): return self.lines[j]["startF"] + self.lines[j]["durF"]
    def cm(self, j): c = self.lines[j]["commaF"]; return c if c else round(self.st(j) + self.lines[j]["durF"] * 0.5)
    def mid(self, j, r=0.5): return round(self.st(j) + self.lines[j]["durF"] * r)

def ease(t): return 2 * t * t if t < 0.5 else 1 - (-2 * t + 2) ** 2 / 2
def camat(ks, f):
    if f <= ks[0]["f"]: return ks[0]
    for a, b in zip(ks, ks[1:]):
        if a["f"] <= f < b["f"]:
            span = b["f"] - a["f"]; t = min(1, (f - a["f"]) / min(3, span)) if b["snap"] else ease((f - a["f"]) / span)
            return {k: a[k] + (b[k] - a[k]) * t for k in ("s", "x", "y")}
    return ks[-1]

def check(SH, L, total, img_dir, band=(522, 590)):
    BB = {}
    def bbox(n):
        n = n[0] if isinstance(n, list) else n
        if n not in BB:
            f = os.path.join(img_dir, n + ".png")
            if not os.path.exists(f): sys.exit(f"missing layer image {f}: draw it first or fix the name in shots.py")
            BB[n] = Image.open(f).getbbox()
        return BB[n]
    ends = [L[i + 1]["startF"] if i + 1 < len(L) else total for i in range(len(L))]
    def subon(f): return any(l["startF"] <= f < ends[i] for i, l in enumerate(L))
    probs = {}
    for sh in SH:
        for f in range(sh["from"], sh["to"], 3):
            if any(k["snap"] and k["f"] - 1 <= f <= k["f"] + 3 for k in sh["cam"]): continue
            c = camat(sh["cam"], f); boxes = {}
            for idx, l in enumerate(sh["layers"]):
                if not (l.get("from", -1) <= f < l.get("to", 10 ** 9)) or l["role"] not in ("key", "hint", "char") or "move" in l: continue
                if l.get("pop") and f - l["from"] < 3: continue
                if l["role"] == "key" and not (l.get("kf0", -1) <= f < l.get("kf1", 10 ** 9)): continue
                bb = l.get("box") or bbox(l["n"])
                if not bb: continue
                dx, dy = l.get("x", 0), l.get("y", 0)
                X = lambda x: 180 + (x - c["x"]) * c["s"]; Y = lambda y: 320 + (y - c["y"]) * c["s"]
                boxes[idx] = (str(l["n"]), l["role"], (X(bb[0] + dx), Y(bb[1] + dy), X(bb[2] + dx), Y(bb[3] + dy)), idx)
            for n, role, (a, b, c2, d), ix in boxes.values():
                if role == "char": continue
                inband = subon(f) and d > band[0] and b < band[1]; area = max(1, (c2 - a) * (d - b))
                if role == "key":
                    vis = max(0, min(c2, 360) - max(a, 0)) * max(0, min(d, 640) - max(b, 0))
                    if vis < 0.6 * area: probs.setdefault((sh["shot"], n, "key mostly off-screen"), f)
                    if inband: probs.setdefault((sh["shot"], n, "key in subtitle band"), f)
                    for m, r2, (e, g, h_, k_), ix2 in boxes.values():
                        if r2 == "char" and ix2 > ix:
                            ov = max(0, min(c2, h_) - max(a, e)) * max(0, min(d, k_) - max(b, g))
                            if ov > 0.3 * area: probs.setdefault((sh["shot"], n, f"key covered by {m}"), f)
                if role == "hint":
                    if c2 < 0 or a > 360 or d < 0 or b > 640: continue
                    if a < -2 or c2 > 362 or b < -2 or d > 642: probs.setdefault((sh["shot"], n, "hint cut off"), f)
                    if inband: probs.setdefault((sh["shot"], n, "hint in subtitle band"), f)
    return probs

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--project", required=True); ap.add_argument("--shots", required=True)
    a = ap.parse_args()
    TL = json.load(open(os.path.join(a.project, "src", "timeline.json"), encoding="utf8")); L = TL["lines"]; total = TL["totalF"]
    blocks = []
    for l in L:
        if blocks and blocks[-1]["shot"] == l["shot"]: blocks[-1]["lines"].append(l)
        else: blocks.append({"shot": l["shot"], "lines": [l]})
    for k, b in enumerate(blocks):
        b["from"] = 0 if k == 0 else b["lines"][0]["startF"]; b["to"] = total if k == len(blocks) - 1 else blocks[k + 1]["lines"][0]["startF"]
    spec_mod = importlib.util.spec_from_file_location("shots", a.shots); mod = importlib.util.module_from_spec(spec_mod)
    mod.Ly, mod.P, mod.F, mod.K = Ly, P, F, K; spec_mod.loader.exec_module(mod)
    SH = []
    for b in blocks:
        h = Block(b); layers, cam = mod.spec(b["shot"], h)
        SH.append({"shot": b["shot"], "from": b["from"], "to": b["to"], "layers": layers, "cam": inside(hold(cam))})
    json.dump(SH, open(os.path.join(a.project, "src", "shots.json"), "w", encoding="utf8"), ensure_ascii=False)
    probs = check(SH, L, total, os.path.join(a.project, "public", "img"))
    for (shot, n, why), f in probs.items(): print(f"[{shot}] {n}: {why} (first at frame {f}, {f/TL['fps']:.1f}s)")
    print(f"{len(SH)} shots, {len(probs)} framing issues")
    sys.exit(1 if probs else 0)

if __name__ == "__main__":
    main()
