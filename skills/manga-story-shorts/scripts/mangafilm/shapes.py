"""Shapes for the 3D shots. Hard things are meshes from small makers (cube, lathe, tube, grid); soft things (bodies, heads, hair, animals) are a Body:
capsules and ellipsoids that melt into each other, turned into a mesh again for every frame. Metres, z is up."""

import math

import numba as nb
import numpy as np
from skimage.measure import marching_cubes


@nb.njit(fastmath=True, parallel=True, cache=True)
def _eval(ox, oy, oz, h, nx, ny, nz, T, A, B, R, K, M, C, CT):
    F = np.empty((nx, ny, nz), np.float32)
    S = 6
    rad = h * S * 0.5 * 1.7320508 * 1.35 + h
    for bi in nb.prange((nx + S - 1) // S):
        for bj in range((ny + S - 1) // S):
            for bk in range((nz + S - 1) // S):
                i0, j0, k0 = bi * S, bj * S, bk * S
                i1, j1, k1 = min(i0 + S, nx), min(j0 + S, ny), min(k0 + S, nz)
                d = _pt(ox + (i0 + S * 0.5 - 0.5) * h, oy + (j0 + S * 0.5 - 0.5) * h, oz + (k0 + S * 0.5 - 0.5) * h, T, A, B, R, K, M, C, CT)
                far = abs(d) > rad
                for i in range(i0, i1):
                    for j in range(j0, j1):
                        for k in range(k0, k1):
                            F[i, j, k] = d if far else _pt(ox + i * h, oy + j * h, oz + k * h, T, A, B, R, K, M, C, CT)
    return F


@nb.njit(fastmath=True, cache=True)
def _prim(px, py, pz, q, T, A, B, R, M):
    if T[q] == 0:
        bx = B[q, 0] - A[q, 0]
        by = B[q, 1] - A[q, 1]
        bz = B[q, 2] - A[q, 2]
        ax = px - A[q, 0]
        ay = py - A[q, 1]
        az = pz - A[q, 2]
        l = bx * bx + by * by + bz * bz + 1e-12
        t = (ax * bx + ay * by + az * bz) / l
        t = 0.0 if t < 0 else (1.0 if t > 1 else t)
        dx = ax - bx * t
        dy = ay - by * t
        dz = az - bz * t
        return np.sqrt(dx * dx + dy * dy + dz * dz) - (R[q, 0] + (R[q, 1] - R[q, 0]) * t)
    ax = px - A[q, 0]
    ay = py - A[q, 1]
    az = pz - A[q, 2]
    x = M[q, 0, 0] * ax + M[q, 1, 0] * ay + M[q, 2, 0] * az
    y = M[q, 0, 1] * ax + M[q, 1, 1] * ay + M[q, 2, 1] * az
    z = M[q, 0, 2] * ax + M[q, 1, 2] * ay + M[q, 2, 2] * az
    if T[q] == 1:
        k0 = np.sqrt((x / R[q, 0]) ** 2 + (y / R[q, 1]) ** 2 + (z / R[q, 2]) ** 2)
        k1 = np.sqrt((x / R[q, 0] ** 2) ** 2 + (y / R[q, 1] ** 2) ** 2 + (z / R[q, 2] ** 2) ** 2) + 1e-9
        return k0 * (k0 - 1) / k1
    rr = B[q, 0]
    dx = abs(x) - R[q, 0] + rr
    dy = abs(y) - R[q, 1] + rr
    dz = abs(z) - R[q, 2] + rr  # rounded box, radius in B[0]
    mx = max(dx, 0.0)
    my = max(dy, 0.0)
    mz = max(dz, 0.0)
    return np.sqrt(mx * mx + my * my + mz * mz) + min(max(dx, max(dy, dz)), 0.0) - rr


@nb.njit(fastmath=True, cache=True)
def _pt(px, py, pz, T, A, B, R, K, M, C, CT):
    d = 1e3
    for q in range(len(T)):
        if CT[q] != 0:
            continue
        e = _prim(px, py, pz, q, T, A, B, R, M)
        k = K[q]
        g = max(k - abs(d - e), 0.0) / k
        d = min(d, e) - g * g * k * 0.25
    for q in range(len(T)):
        if CT[q] == 1:
            d = max(d, -_prim(px, py, pz, q, T, A, B, R, M))
        elif CT[q] == 2:
            d = max(d, _prim(px, py, pz, q, T, A, B, R, M))
    return d


@nb.njit(fastmath=True, cache=True)
def _evalp(P, T, A, B, R, K, M, C, CT):
    o = np.empty(len(P))
    for i in range(len(P)):
        o[i] = _pt(P[i, 0], P[i, 1], P[i, 2], T, A, B, R, K, M, C, CT)
    return o


V = lambda *a: np.array(a, float)


def norm(v):
    v = np.asarray(v, float)
    return v / (np.linalg.norm(v) + 1e-12)


def rot(axis, deg):
    a = norm(axis)
    t = np.radians(deg)
    K = np.array([[0, -a[2], a[1]], [a[2], 0, -a[0]], [-a[1], a[0], 0]])
    return np.eye(3) + np.sin(t) * K + (1 - np.cos(t)) * K @ K


def eul(x=0, y=0, z=0):
    return rot((0, 0, 1), z) @ rot((0, 1, 0), y) @ rot((1, 0, 0), x)


def frame(z, x=(1, 0, 0)):
    z = norm(z)
    x = np.asarray(x, float)
    x = norm(x - z * (x @ z))
    return np.stack([x, np.cross(z, x), z], 1)


def lerp(a, b, t):
    return np.asarray(a, float) * (1 - t) + np.asarray(b, float) * t


class Body:
    def __init__(s, k=0.03):
        s.p = []
        s.k = k

    def cap(s, a, b, r1, r2=None, k=None, op=0):
        s.p.append((0, a, b, (r1, r1 if r2 is None else r2, 0), k or s.k, np.eye(3), op))
        return s

    def ell(s, c, r, M=np.eye(3), k=None, op=0):
        s.p.append((1, c, (0, 0, 0), r, k or s.k, M, op))
        return s

    def box(s, c, r, M=np.eye(3), rr=0.01, k=None, op=0):
        s.p.append((2, c, (rr, 0, 0), r, k or s.k, M, op))
        return s

    def arr(s):
        P = s.p
        f = lambda i: np.array([np.asarray(p[i], float) for p in P], float)
        return np.array([p[0] for p in P]), f(1), f(2), f(3), np.array([p[4] for p in P], float), f(5), np.zeros(1), np.array([p[6] for p in P])

    def at(s, P):
        return _evalp(np.atleast_2d(np.asarray(P, float)), *s.arr())

    _c = {}

    def mesh(s, h):
        a = s.arr()
        key = hash((h,) + tuple(np.round(x, 6).tobytes() for x in a))
        c = Body._c
        if key in c:
            return c[key]
        if len(c) > 60:
            c.pop(next(iter(c)))
        c[key] = s._mesh(h, a)
        return c[key]

    def _mesh(s, h, a):
        add = a[7] == 0
        lo = np.full(3, 1e9)
        hi = -lo
        for t, A, B, R in zip(a[0][add], a[1][add], a[2][add], a[3][add]):
            if t == 0:
                m = max(R[0], R[1])
                lo = np.minimum(lo, np.minimum(A, B) - m)
                hi = np.maximum(hi, np.maximum(A, B) + m)
            else:
                m = max(R) if t == 1 else np.linalg.norm(R)
                lo = np.minimum(lo, A - m)
                hi = np.maximum(hi, A + m)
        lo -= 3 * h + 0.01
        hi += 3 * h + 0.01
        n = np.ceil((hi - lo) / h).astype(int) + 1
        F = _eval(lo[0], lo[1], lo[2], h, n[0], n[1], n[2], *a)
        v, f, _, _ = marching_cubes(F, 0.0)
        return v * h + lo, f[:, ::-1]

    def project(s, o, d, far=1.0):
        """march points o along unit direction d to the surface"""
        o = np.array(np.atleast_2d(o), float)
        d = norm(d)
        t = np.zeros(len(o))
        for _ in range(60):
            e = s.at(o + d * t[:, None])
            t += np.clip(e * 0.8, -0.05, 0.05)
        return o + d * t[:, None]


def ik(a, c, l1, l2, pole):
    """elbow/knee position"""
    a = np.asarray(a, float)
    c = np.asarray(c, float)
    v = c - a
    d = np.linalg.norm(v)
    D = min(d, (l1 + l2) * 0.999)
    u = v / (d + 1e-9)
    x = (l1 * l1 - l2 * l2 + D * D) / (2 * D)
    y = np.sqrt(max(l1 * l1 - x * x, 0))
    p = np.asarray(pole, float)
    p = norm(p - u * (p @ u))
    end = a + u * D
    return a + u * x + p * y, end


def T(vf, c=(0, 0, 0), M=None, s=1):
    v, f = vf
    v = np.asarray(v, float) * np.asarray(s, float)
    v = v if M is None else v @ M.T
    return v + V(*c), f


def cube(sx, sy, sz, taper=1, jit=0, rng=None):
    x, y, z = sx / 2, sy / 2, sz / 2
    v = np.array(
        [
            [-x, -y, -z],
            [x, -y, -z],
            [x, y, -z],
            [-x, y, -z],
            [-x * taper, -y * taper, z],
            [x * taper, -y * taper, z],
            [x * taper, y * taper, z],
            [-x * taper, y * taper, z],
        ]
    )
    if jit:
        v = v + (rng or np.random.default_rng(0)).normal(0, jit, v.shape)
    return v, np.array([[0, 3, 2, 1], [4, 5, 6, 7], [0, 1, 5, 4], [1, 2, 6, 5], [2, 3, 7, 6], [3, 0, 4, 7]])


def lathe(prof, n=24, cap=True):
    v = []
    f = []
    for r, z in prof:
        for i in range(n):
            a = 2 * math.pi * i / n
            v.append((r * math.cos(a), r * math.sin(a), z))
    for j in range(len(prof) - 1):
        for i in range(n):
            f.append((j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i))
    if cap:
        f.append(tuple(range(n))[::-1])
        f.append(tuple(range((len(prof) - 1) * n, len(prof) * n)))
    return np.array(v, float), f


def tube(P, r, n=8, cap=True):
    P = np.asarray(P, float)
    R = np.broadcast_to(np.asarray(r, float), (len(P),))
    t = np.gradient(P, axis=0)
    up = V(0.13, 0.21, 0.97)
    v = []
    f = []
    x = None
    for p, d, q in zip(P, t, R):
        d = norm(d)
        x = norm(np.cross(up, d)) if x is None else norm(x - d * (x @ d))
        y = np.cross(d, x)
        for i in range(n):
            a = 2 * math.pi * i / n
            v.append(p + q * (x * math.cos(a) + y * math.sin(a)))
    for j in range(len(P) - 1):
        for i in range(n):
            f.append((j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i))
    if cap:
        f.append(tuple(range(n))[::-1])
        f.append(tuple(range((len(P) - 1) * n, len(P) * n)))
    return np.array(v), f


def grid(fn, nu, nv):
    u, vv = np.meshgrid(np.linspace(0, 1, nu), np.linspace(0, 1, nv), indexing="ij")
    P = np.stack(fn(u, vv), -1).reshape(-1, 3)
    i = np.arange(nu * nv).reshape(nu, nv)
    return P, np.stack([i[:-1, :-1], i[1:, :-1], i[1:, 1:], i[:-1, 1:]], -1).reshape(-1, 4)


def join(L):
    V_ = []
    F = []
    n = 0
    for v, f in L:
        V_.append(np.asarray(v, float))
        F += [tuple(int(i) + n for i in q) for q in f]
        n += len(v)
    return np.concatenate(V_), F


def bez(a, b, c, d, n=12):
    t = np.linspace(0, 1, n)[:, None]
    a, b, c, d = map(lambda q: np.asarray(q, float), (a, b, c, d))
    return a * (1 - t) ** 3 + 3 * b * t * (1 - t) ** 2 + 3 * c * t * t * (1 - t) + d * t**3


def smooth(P, n=20):
    """Catmull-Rom through points"""
    P = np.asarray(P, float)
    Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    o = []
    for i in range(len(P) - 1):
        for t in np.linspace(0, 1, max(2, n // (len(P) - 1)), endpoint=False):
            a, b, c, d = Q[i : i + 4]
            o.append(0.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (-a + 3 * b - 3 * c + d) * t**3))
    return np.array(o + [P[-1]])
