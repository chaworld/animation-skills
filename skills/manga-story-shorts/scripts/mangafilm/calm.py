"""Lines that are drawn anew every third frame flicker when the picture stands still. This pass follows each point through the neighbouring frames (optical
flow) and averages it, so the ink seems to breathe. Where something moves fast or changes (a blink, an opening mouth) the frame stays as it was drawn."""
import os

import cv2
import numpy as np

W, H, w, h = 1080, 1920, 540, 960
WEIGHT = {0: 1, 1: 1, -1: 1, 2: 1, -2: 1, 3: 0.5, -3: 0.5}
Y, X = np.mgrid[0:H, 0:W].astype(np.float32)
blur = lambda a, s: cv2.GaussianBlur(a, (0, 0), s)
warp = lambda a, dx, dy, how=cv2.INTER_LINEAR: cv2.remap(a, X[:a.shape[0], :a.shape[1]] + dx, Y[:a.shape[0], :a.shape[1]] + dy, how, borderMode=cv2.BORDER_REPLICATE)


def calm(files, lo, hi, out):
    """files: all frames of one shot in order; writes frames lo..hi into the folder out"""
    cv2.setNumThreads(1)
    n, seen, groups, flow = len(files), {}, {}, cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_FAST)

    def get(i):
        if i not in seen:
            im = cv2.imread(files[i])
            b = blur(cv2.resize(im, (w, h), interpolation=cv2.INTER_AREA), 2.5)
            seen[i] = im.astype(np.float32), b, cv2.cvtColor(b, cv2.COLOR_BGR2GRAY)
            for k in [k for k in seen if k < i - 9]:
                del seen[k]
        return seen[i]

    def group(k):
        """three frames share one drawing of the lines, so what differs between them is real change; and their speed is real speed, not line jitter"""
        if k not in groups:
            a = [get(i) for i in range(3 * k, min(3 * k + 3, n))]
            change, v = np.zeros((h, w), np.float32), np.zeros((h, w, 2), np.float32)
            for p, q in zip(a, a[1:]):
                f = blur(flow.calc(p[2], q[2], None), 4)
                change = np.maximum(change, cv2.absdiff(p[1], warp(q[1], f[..., 0], f[..., 1])).max(2))
                v += f / (len(a) - 1)
            groups[k] = cv2.dilate(change, np.ones((15, 15), np.uint8)), v
        return groups[k]

    for i in range(lo, min(hi, n)):
        pic, b, _ = get(i)
        total, weight = pic * WEIGHT[0], np.full(pic.shape[:2], WEIGHT[0], np.float32)
        for o, k in WEIGHT.items():
            j = i + o
            if o == 0 or not 0 <= j < n:
                continue
            pic2, b2, _ = get(j)
            (ci, vi), (cj, vj) = group(i // 3), group(j // 3)
            f = (vi + vj) * 0.5 * o
            speed = np.hypot(f[..., 0], f[..., 1]) * 2 / abs(o)
            off = cv2.absdiff(b, warp(b2, f[..., 0], f[..., 1])).max(2).astype(np.float32)
            off = cv2.dilate(blur(off, 3), np.ones((9, 9), np.uint8))
            trust = np.clip((75 - off) / 20, 0, 1) * np.clip((18 - np.maximum(ci, cj)) / 9, 0, 1) * np.clip((5 - speed) / 3, 0, 1)
            trust *= np.clip(1.6 - 1.2 * np.hypot(*np.moveaxis(vi - vj, 2, 0)), 0, 1)
            trust = cv2.resize(blur(trust, 3), (W, H)) * k
            big = cv2.resize(f, (W, H)) * 2
            total += warp(pic2, big[..., 0], big[..., 1], cv2.INTER_CUBIC) * trust[..., None]
            weight += trust
        cv2.imwrite(os.path.join(out, os.path.basename(files[i])), np.clip(total / weight[..., None] + 0.5, 0, 255).astype(np.uint8), [cv2.IMWRITE_PNG_COMPRESSION, 1])
