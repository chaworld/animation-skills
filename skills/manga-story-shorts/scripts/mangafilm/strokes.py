"""Strokes drawn on top of the 3D picture, at places in the 3D world: eyes, mouths, folds, cracks, rain. They are as thick as the outlines and hide behind things."""
import cv2
import numpy as np

INK = (30 / 255, 25 / 255, 27 / 255)
SHIFT = 4                                                        # OpenCV takes sixteenths of a pixel


def rgb(c):
    if isinstance(c, str):
        c = c.lstrip("#")
        return tuple(int(c[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return tuple(c)


def line(points, w=0.6, c=INK, tol=0.02, taper=True):
    """a brush line through 3D points. w: 1 is an outline. tol: how many metres it may lie inside a surface and still show"""
    return "line", np.asarray(points, float), w, rgb(c), tol, taper, None


def poly(points, c, tol=0.02, w=0):
    """a flat filled shape; w > 0 outlines it"""
    return "poly", np.asarray(points, float), w, rgb(c), tol, False, None


def draw(img, depth, cam, marks, zref, lw, shade=None):
    h, w = depth.shape
    s, unit = w / 1080, 1 << SHIFT
    for kind, pts, wide, col, tol, taper, out in marks:
        if out is not None and out @ (pts.mean(0) - cam.p) > 0.12 * np.linalg.norm(pts.mean(0) - cam.p):
            continue                                             # it belongs to a side that looks away from the camera
        q, d = cam.project(pts, w, h)
        if d.min() < 0.02 or q[:, 0].max() < -50 or q[:, 0].min() > w + 50 or q[:, 1].max() < -50 or q[:, 1].min() > h + 50:
            continue
        k = lw * s * wide * np.clip(zref / np.maximum(d, 0.05), 0.34, 1.6) ** 0.8
        x0, y0 = np.maximum(q.min(0).astype(int) - 12, 0)
        x1, y1 = np.minimum(q.max(0).astype(int) + 13, [w, h])
        if x1 <= x0 or y1 <= y0:
            continue
        near, sub, o = depth[y0:y1, x0:x1], img[y0:y1, x0:x1], np.array([x0, y0])
        m = np.zeros((y1 - y0, x1 - x0), np.uint8)
        if kind == "poly":
            if 0 < tol <= 0.008:                                 # printed on a surface: gone when seen from the side
                n = np.cross(pts[len(pts) // 3] - pts[0], pts[2 * len(pts) // 3] - pts[0])
                v = pts.mean(0) - cam.p
                if abs(n @ v) < 0.40 * np.linalg.norm(n) * np.linalg.norm(v):
                    continue
            if shade is not None and sum(col) > 0.6:
                cy, cx = np.clip(q.mean(0)[::-1].astype(int), 0, [h - 1, w - 1])
                col = np.array(col) * shade[cy, cx]
            shape = [np.round((q - o) * unit).astype(np.int32)]
            cv2.fillPoly(m, shape, 255, cv2.LINE_AA, SHIFT)
            front = d.mean() - tol <= near + (d.max() - d.min())
            a = m / 255 * (front & (near <= d.max() + 0.012 + 0.012 * d.mean()))
            sub[:] = sub * (1 - a[..., None]) + np.array(col) * a[..., None]
            if wide:
                m[:] = 0
                cv2.polylines(m, shape, True, 255, max(1, int(round(k.mean()))), cv2.LINE_AA, SHIFT)
                a = m / 255 * front
                sub[:] = sub * (1 - a[..., None]) + np.array(INK) * a[..., None]
            continue
        run = np.r_[0, np.cumsum(np.linalg.norm(np.diff(q, axis=0), axis=1))]
        if run[-1] < 1:
            continue
        u = np.linspace(0, run[-1], int(run[-1] / 1.3) + 2)      # a dot every 1.3 pixels, with the pressure of a brush
        x, y, dd, kk = (np.interp(u, run, v) for v in (q[:, 0], q[:, 1], d, k))
        if taper:
            kk = kk * (0.18 + 0.82 * np.sin(np.pi * np.clip(u / run[-1] * 0.92 + 0.05, 0, 1)) ** 0.7)
        seen = dd - tol <= depth[np.clip(y.astype(int), 0, h - 1), np.clip(x.astype(int), 0, w - 1)]
        for px, py, r, ok in zip(x - x0, y - y0, np.maximum(kk, 1) / 2, seen):
            if ok:
                cv2.circle(m, (int(round(px * unit)), int(round(py * unit))), int(r * unit), 255, -1, cv2.LINE_AA, SHIFT)
        a = m / 255
        sub[:] = sub * (1 - a[..., None]) + np.array(col) * a[..., None]
    return img
