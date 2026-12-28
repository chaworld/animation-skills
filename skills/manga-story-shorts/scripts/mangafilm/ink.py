"""Turns the flat information Blender delivers into an inked, flat-coloured manga frame: one shadow tone with a brushed border, outlines whose thickness
follows the distance, a new drawing of the lines every third frame, a slight wobble of the hand, paper."""
import cv2
import numpy as np

from . import strokes

INK = np.array(strokes.INK, np.float32)
_noise = {}


def noise(h, w, cell, seed):
    k = h, w, cell, seed
    if k not in _noise:
        g = np.random.default_rng(seed).standard_normal((h // cell + 3, w // cell + 3)).astype(np.float32)
        n = cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC)
        _noise[k] = n / n.std()
    return _noise[k]


def step(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)


def read(path):
    import OpenEXR
    c = {k: v for part in OpenEXR.File(path).parts for k, v in part.channels.items()}
    g = lambda n: c["ViewLayer." + n].pixels
    return dict(colour=g("Diffuse Color")[..., :3], light=g("Diffuse Direct")[..., :3].mean(-1), z=g("Depth.Z"),
                n=np.stack([g("Normal.X"), g("Normal.Y"), g("Normal.Z")], -1), oid=g("Object Index.X").astype(np.int32), mid=g("Material Index.X").astype(np.int32))


def ink(p, frame, cam, sun, size=(1080, 1920), focus=2.0, line=4.8, paper=(0.955, 0.915, 0.815), shade=(0.72, 0.73, 0.76), marks=(), tint=(1, 1, 1), crease=38):
    """focus: at this distance (metres) an outline is exactly `line` pixels thick; nearer is thicker, farther is thinner"""
    colour, z, n, oid, mid = p["colour"], p["z"], p["n"], p["oid"], p["mid"]
    h, w = z.shape
    s, sky, look = w / 1080, z > 1e5, -cam.f.astype(np.float32)
    colour = np.where(sky[..., None], np.array(paper, np.float32), colour).astype(np.float32)
    z = np.where(sky, 60, z).astype(np.float32)
    n = np.where(sky[..., None], 0, n)
    seed = frame // 3 % 5                                        # five sets of lines, each held for three frames

    lit = (p["light"] > 0.35).astype(np.float32)
    lit[sky] = 1
    lit = np.where(mid == 50, ((n * -sun).sum(-1) > -0.12).astype(np.float32), lit)          # faces: only the soft side, no shadow of the nose or the hair
    soft = cv2.GaussianBlur(lit, (0, 0), 2.2 * s) + 0.05 * noise(h, w, int(26 * s), 11)
    m = step(0.42, 0.58, soft)
    m[(mid >= 900) | ((mid >= 60) & (mid < 70)) | sky] = 1
    dark = np.array(shade, np.float32)
    light = (dark + (1 - dark) * m[..., None]) * np.array(tint, np.float32)
    pic = colour * light

    ground = (mid >= 890) & (mid < 900)
    key, plain = np.where(sky | ground, -1, oid * 4096 + mid), mid >= 900
    inner = (oid < 800) | (oid >= 900)                           # a change of colour inside one object gets a thin line, except on animals (800-899)
    thick, thin = np.zeros((h, w), np.uint8), np.zeros((h, w), np.uint8)
    cc, view = np.cos(np.radians(crease)), np.clip(np.abs((n * look).sum(-1)), 0.12, 1)
    for ax in (0, 1):
        a, b = [slice(None)] * 2, [slice(None)] * 2
        a[ax], b[ax] = slice(0, -1), slice(1, None)
        a, b = tuple(a), tuple(b)
        ok, same = ~(plain[a] | plain[b]), key[a] == key[b]
        jump = np.abs(z[a] - z[b]) > (0.018 + 0.012 * np.minimum(z[a], z[b])) / np.minimum(view[a], view[b]) * 0.9
        edge, near = ok & (~same | (jump & (key[a] >= 0))), z[a] <= z[b]
        thick[a][edge & near] = 1                                # the line belongs to the nearer thing
        thick[b][edge & ~near] = 1
        bend = (n[a] * n[b]).sum(-1) < cc
        thin[a][ok & same & ~jump & ~sky[a] & ~ground[a] & (bend | (inner[a] & (np.abs(colour[a] - colour[b]).sum(-1) > 0.12)))] = 1
    width = np.clip(focus / np.maximum(cv2.erode(z, np.ones((3, 3), np.uint8)), 0.05), 0.34, 1.5) ** 0.8
    press = np.clip(0.95 + 0.30 * noise(h, w, int(46 * s), 21 + seed) + 0.16 * noise(h, w, int(17 * s), 31 + seed), 0.35, 1.75)

    def stroke(mask, px, extra=1.0):
        out = np.zeros((h, w), np.float32)
        if not mask.any():
            return out
        d, label = cv2.distanceTransformWithLabels(1 - mask, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
        near, (ys, xs) = d < 16 * s, np.nonzero(mask)
        own = np.zeros(label.max() + 1, np.float32)
        own[label[ys, xs]] = (width * press * extra)[ys, xs]     # the thickness comes from the line itself, not from what lies beside it
        out[near] = np.clip(own[label[near]] * px * s / 2 - d[near] + 0.5, 0, 1)
        return out

    black = np.maximum(stroke(thick, line), stroke(thin, line * 0.55, np.clip(1.15 + 0.7 * noise(h, w, int(60 * s), 44), 0, 1.4)))
    pic = pic * (1 - black[..., None]) + INK * black[..., None]
    if marks:
        pic = strokes.draw(pic.astype(np.float32), z, cam, marks, focus, line, light)
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    amp = 0.65 * s
    pic = cv2.remap(pic, x + amp * noise(h, w, int(34 * s), 61 + seed), y + amp * noise(h, w, int(34 * s), 71 + seed), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    if (w, h) != tuple(size):
        pic = cv2.resize(pic, tuple(size), interpolation=cv2.INTER_AREA if w > size[0] else cv2.INTER_CUBIC)
    wide, high = size
    return np.clip(pic * (1 + 0.012 * noise(high, wide, 2, 5) + 0.012 * noise(high, wide, 90, 6))[..., None], 0, 1)


def save(path, pic):
    cv2.imwrite(path, (pic[..., ::-1] * 255 + 0.5).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 1])
