"""A cat that walks, sits and looks. Its bones are a dict of points (metres, in its own space: forward is -y); change any of them, or blend two poses with mix()."""

import math

import numpy as np

from .blender import mat
from .shapes import Body, V, eul, ik, lerp, norm, smooth
from .strokes import INK, line, poly

COATS = {
    "calico": ("#efe6d6", "#c98a4b", "#4a4648", "#b9b26a"),
    "ginger": ("#d39a5c", "#c07f41", "#efe0c8", "#8fa05a"),
    "black": ("#4a4648", "#443f42", "#4a4648", "#c9b75f"),
    "white": ("#f1ebdf", "#efe6d6", "#f1ebdf", "#7fa3ad"),
    "grey": ("#9a9da0", "#83878c", "#e9e4d8", "#b9b26a"),
}


def stand(bob=0):
    return dict(
        hip=V(0, 0.125, 0.158 + bob),
        mid=V(0, 0, 0.155 + bob),
        chest=V(0, -0.115, 0.165 + bob),
        head=V(0, -0.215, 0.262 + bob),
        fl=V(0.045, -0.125, 0.014),
        fr=V(-0.045, -0.125, 0.014),
        hl=V(0.05, 0.135, 0.014),
        hr=V(-0.05, 0.135, 0.014),
        yaw=0,
        pitch=0,
        roll=0,
        tail=[V(0, 0.19, 0.19), V(0, 0.25, 0.24), V(0, 0.27, 0.31), V(0, 0.25, 0.36)],
        eye=0.45,
        open=0,
    )


def sit():
    return dict(
        hip=V(0, 0.075, 0.085),
        mid=V(0, 0.045, 0.15),
        chest=V(0, -0.01, 0.215),
        head=V(0, -0.055, 0.335),
        fl=V(0.032, -0.085, 0.014),
        fr=V(-0.032, -0.085, 0.014),
        hl=V(0.085, -0.04, 0.014),
        hr=V(-0.085, -0.04, 0.014),
        yaw=0,
        pitch=0,
        roll=0,
        tail=[V(0.05, 0.15, 0.03), V(0.13, 0.13, 0.025), V(0.17, 0.05, 0.025), V(0.15, -0.03, 0.025)],
        eye=0.45,
        open=0,
    )


def trot(ph, stride=0.15, lift=0.05, bounce=0.012, speedlean=0):
    """ph in cycles; diagonal pairs"""
    p = stand(bounce * math.cos(4 * math.pi * ph) - 0.004)

    def paw(base, q):
        q = q % 1.0
        if q < 0.55:
            u = q / 0.55
            return base + V(0, -stride / 2 + stride * u, 0)
        u = (q - 0.55) / 0.45
        e = u * u * (3 - 2 * u)
        return base + V(0, stride / 2 - stride * e, lift * math.sin(math.pi * u) ** 1.2)

    for k, o in (("fl", 0), ("hr", 0.05), ("fr", 0.5), ("hl", 0.55)):
        p[k] = paw(p[k], ph + o)
    for k, o, a in (("hip", 0.12, 0.008), ("chest", 0, 0.006)):
        p[k] = p[k] + V(a * math.sin(2 * math.pi * ph), 0, 0.006 * math.sin(4 * math.pi * (ph + o)))
    p["head"] = p["head"] + V(0, -0.012, -0.012 + 0.006 * math.sin(4 * math.pi * ph - 0.8))
    p["pitch"] = 2.5 * math.sin(4 * math.pi * ph - 0.5)
    w = math.sin(2 * math.pi * ph)
    p["tail"] = [
        V(0.01 * w, 0.19, 0.2),
        V(0.03 * w, 0.235, 0.275),
        V(0.03 * math.sin(2 * math.pi * ph - 0.8), 0.245, 0.345),
        V(0.02 * math.sin(2 * math.pi * ph - 1.6) - 0.0, 0.225, 0.41),
    ]
    return p


def mix(a, b, t):
    r = {}
    for k in a:
        r[k] = (
            [lerp(x, y, t) for x, y in zip(a[k], b[k])] if k == "tail" else (lerp(a[k], b[k], t) if isinstance(a[k], np.ndarray) else a[k] * (1 - t) + b[k] * t)
        )
    return r


def cat(dyn, p, pos=(0, 0, 0), M=np.eye(3), h=0.006, name="cat", S=1.0, oid=800, coat="calico"):
    """returns marks and the mouth position/frame"""
    X = lambda v: (np.asarray(v, float) * S) @ M.T + V(*pos)
    b = Body(0.05)
    hip, mid, ch, hd = p["hip"], p["mid"], p["chest"], p["head"]
    b.cap(hip, mid, 0.083, 0.092).cap(mid, ch, 0.092, 0.078).cap(ch, lerp(ch, hd, 0.75), 0.066, 0.05)
    b.ell(mid + V(0, 0.01, -0.028), V(0.082, 0.115, 0.065))
    for k, sx in (("fl", 1), ("fr", -1)):
        sh = ch + V(0.042 * sx, 0.005, -0.03)
        paw = p[k]
        el, en = ik(sh, paw + V(0, 0.004, 0.012), 0.078, 0.078, V(0.0, 1, 0.1))
        b.cap(sh, el, 0.036, 0.027, k=0.035).cap(el, en, 0.026, 0.021, k=0.02).ell(en + V(0, -0.012, -0.004), V(0.024, 0.031, 0.019), k=0.015)
    for k, sx in (("hl", 1), ("hr", -1)):
        sh = hip + V(0.045 * sx, -0.005, -0.02)
        paw = p[k]
        el, en = ik(sh, paw + V(0, 0.012, 0.012), 0.085, 0.085, V(0, -1, 0.15))
        b.cap(sh, el, 0.052, 0.036, k=0.04).cap(el, en, 0.031, 0.021, k=0.02).ell(en + V(0, -0.018, -0.004), V(0.024, 0.036, 0.019), k=0.015)
    t = smooth([hip + V(0, 0.05, 0.01)] + list(p["tail"]), 12)
    for a, c in zip(t[:-1], t[1:]):
        b.cap(a, c, 0.024, 0.024, k=0.012)
    H = eul(p["pitch"], p["roll"], p["yaw"])
    hp = lambda *q: hd + H @ V(*q)
    hb = Body(0.03)  # head on its own for projecting the face

    def head(B):
        B.ell(hp(0, 0.005, 0.004), V(0.078, 0.066, 0.064), H, k=0.03).ell(hp(0, -0.022, -0.022), V(0.064, 0.05, 0.038), H, k=0.03).ell(
            hp(0, -0.058, -0.022), V(0.031, 0.022, 0.021), H, k=0.016
        )
        for sx in (1, -1):
            B.cap(hp(0.047 * sx, 0.004, 0.04), hp(0.064 * sx, 0.008, 0.093), 0.027, 0.006, k=0.016)
        B.ell(hp(-0.079, 0.004, 0.082), V(0.012, 0.03, 0.011), H @ eul(0, 35, 0), op=1)

    head(b)
    head(hb)
    v, f = b.mesh(h)

    # colour patches: spheres that follow the joints
    def fld(L):
        return np.max([r - np.linalg.norm((v - c) / np.asarray(e), axis=1) for c, r, e in L], 0) + 0.006 * np.sin(v[:, 0] * 90 + v[:, 2] * 70) * np.sin(
            v[:, 1] * 80
        )

    fA = fld([(hp(0.05, -0.01, 0.05), 0.05, (1, 1, 1.1)), (mid + V(0.05, 0.03, 0.07), 0.085, (1, 1, 1)), (hip + V(-0.04, 0.06, 0.06), 0.05, (1, 1, 1))])
    fB = fld(
        [
            (hp(-0.055, 0.02, 0.055), 0.047, (1, 1, 1.1)),
            (hip + V(0.03, 0.05, 0.03), 0.07, (1, 1, 1)),
            (ch + V(-0.06, -0.0, 0.05), 0.06, (1, 1, 1)),
            (t[-1], 0.05, (1, 1, 1)),
            (p["hr"] + V(-0.02, 0, 0.07), 0.03, (1, 1, 1)),
        ]
    )
    dyn.put(name, X(v), f, mat(*COATS[coat][:3]), True, oid=oid, values=dict(fA=fA, fB=fB))
    # face
    mk = []
    d = H @ V(0, 1, 0)
    pr = lambda q: X(hb.project([hp(x, -0.16, z) for x, z in q], d) - d * 0.0015)
    e = p["eye"]
    for sx in (1, -1):
        cx, cz, rx, rz = 0.034 * sx, 0.004, 0.0145, 0.0125
        a = np.linspace(0, 2 * np.pi, 22)
        if e > 0.08:
            lid = lambda y: np.minimum(y, rz * (2 * e - 1))
            ring = [(cx + rx * np.cos(q), cz + lid(rz * np.sin(q))) for q in a]
            mk.append(poly(pr(ring), COATS[coat][3], w=0.35))
            pw = 0.0052
            mk.append(poly(pr([(cx + pw * np.cos(q), cz + lid(0.0115 * np.sin(q))) for q in a]), INK))
        top = cz + rz * (2 * e - 1) if e > 0.08 else cz - 0.003
        hw = rx * 1.12 * (math.sqrt(max(0, 1 - (2 * e - 1) ** 2)) * 0.55 + 0.45) if e > 0.08 else rx
        mk.append(line(pr([(cx + u * hw, top + (0.0015 if e > 0.08 else -0.004) * (1 - u * u) - 0.002 * u * sx * 0) for u in np.linspace(-1, 1, 9)]), 0.95))
    mk.append(poly(pr([(-0.0075, -0.012), (0.0075, -0.012), (0, -0.0195)]), "#c77f74", w=0.3))
    mk.append(line(pr([(0, -0.0195), (0, -0.027)]), 0.4, taper=False))
    for sx in (1, -1):
        mk.append(line(pr([(0, -0.027), (0.007 * sx, -0.0325), (0.0155 * sx, -0.0295)]), 0.5))
        for i, (dz, ang) in enumerate(((0.0, 0.1), (-0.007, -0.12), (-0.014, -0.32))):
            c0 = hb.project([hp(0.026 * sx, -0.16, -0.02 + dz)], d)[0]
            dr = H @ norm(V(sx, -0.25, ang))
            mk.append(line(X([c0 + dr * q for q in np.linspace(0.0, 0.075, 6)] - V(0, 0, 1) * np.linspace(0, 0.27, 6)[:, None] ** 2 * 0.1), 0.28, tol=0.03))
    mouth = hp(0, -0.078, -0.03)
    return mk, X(mouth), M @ H, X(hd)
