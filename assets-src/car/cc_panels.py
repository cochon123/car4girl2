"""Panels (skin sheets with thickness), rounded window loops, glass, gaps — all sampled from S(f, v)."""
import math
import numpy as np
from mathutils import Vector
from cc_surface import S
import cc_surface as cs
import cc_body as cb


def subdivide(breaks, step):
    breaks = sorted(set(round(b, 6) for b in breaks))
    out = [breaks[0]]
    for a, b in zip(breaks[:-1], breaks[1:]):
        n = max(1, int(math.ceil(abs(b - a) / step)))
        out += [a + (b - a) * k / n for k in range(1, n + 1)]
    return np.array(out)


def grid_normals(X):
    di = np.gradient(X, axis=0)
    dj = np.gradient(X, axis=1)
    n = np.cross(di, dj)
    return n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-12)


def mirror_full(X):
    """left-half grid (j: v 0..v1) -> full-width grid (j: -v1..+v1); centre column shared."""
    M = X[:, :0:-1].copy()
    M[..., 0] *= -1
    return np.concatenate([M, X], axis=1)


def S_pts(f, v):
    """points for arbitrary (f,v) pairs; v may be negative (mirror side)."""
    f = np.asarray(f, float); v = np.asarray(v, float)
    P = S(f, np.abs(v)[:, None])[:, 0, :]
    P[:, 0] = np.where(v < 0, -P[:, 0], P[:, 0])
    return P


def S_grid(fs, vs):
    """grid (len(fs), len(vs), 3) with v possibly signed (ascending)."""
    vs = np.asarray(vs, float)
    X = S(fs, np.abs(vs))
    X[:, vs < 0, 0] *= -1
    return X


def normals_pts(f, v, e=1e-3):
    f = np.asarray(f, float); v = np.asarray(v, float)
    a = S_pts(f + e, v) - S_pts(f - e, v)
    b = S_pts(f, v + e) - S_pts(f, v - e)
    n = np.cross(a, b)
    return n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)


def m2f(f, v, m):
    return cb.metres_to_f(f, v, m)


def m2v(f, v, m):
    return cb.metres_to_v(f, v, m)


def strip(part, A, B, mat, ref_n, closed=True, flip=False):
    """quad strip between two polylines A,B (N,3) whose normals should agree with ref_n (N,3)."""
    N = len(A)
    cnt = N if closed else N - 1
    V = np.concatenate([A, B])
    quads = [(k, (k + 1) % N, N + (k + 1) % N, N + k) for k in range(cnt)]
    sgn = 0.0
    for q in quads:
        a, b, c, d = V[q[0]], V[q[1]], V[q[2]], V[q[3]]
        n = np.cross(b - a, d - a)
        if np.linalg.norm(n) > 1e-12:
            sgn += np.dot(n, ref_n[q[0]]) / np.linalg.norm(n)
    fl = sgn < 0
    if flip:
        fl = not fl
    return part.tris_quads(V, quads, mat, flip=fl)


def solid_panel(part, X, t, mat_out='CarPaint', mat_in='PlasticMatte', mat_rim='CarPaint',
                rims=(True, True, True, True), flip=False):
    """X (ni,nj,3), natural orientation gives outward normals (flip=True reverses).  Adds outer sheet,
    inner sheet offset by -t, and thickness rims on the chosen borders (f-, f+, v-, v+)."""
    n = grid_normals(X)
    if flip:
        n = -n
    Xin = X - n * t
    part.grid(X, mat_out, flip=flip)
    part.grid(Xin, mat_in, flip=not flip)
    cen = X.reshape(-1, 3).mean(axis=0)
    sides = []
    if rims[0]: sides.append((X[0, :], Xin[0, :], n[0, :]))
    if rims[1]: sides.append((X[-1, :], Xin[-1, :], n[-1, :]))
    if rims[2]: sides.append((X[:, 0], Xin[:, 0], n[:, 0]))
    if rims[3]: sides.append((X[:, -1], Xin[:, -1], n[:, -1]))
    for A, B, nn in sides:
        mid = A.mean(axis=0)
        # outward = away from centre, perpendicular to surface normal
        out = mid - cen
        ref = np.tile(out, (len(A), 1))
        strip(part, A, B, mat_rim, ref, closed=False)


def rrect_loop(f0, f1, v0, v1, rf, rv, nside=6, narc=5):
    """rounded-rectangle loop in (f,v); returns (N,2). Same (nside,narc) => same N for any radius."""
    lo_f, hi_f = min(f0, f1), max(f0, f1)
    rf = max(rf, 1e-9); rv = max(rv, 1e-9)
    rf = min(rf, (hi_f - lo_f) / 2 * 0.98); rv = min(rv, (v1 - v0) / 2 * 0.98)
    pts = []

    def arc(cf, cv, a0, a1):
        for k in range(narc + 1):
            a = a0 + (a1 - a0) * k / narc
            pts.append((cf + rf * math.cos(a), cv + rv * math.sin(a)))

    def side(p0, p1):
        for k in range(1, nside + 1):
            t = k / (nside + 1)
            pts.append((p0[0] + (p1[0] - p0[0]) * t, p0[1] + (p1[1] - p0[1]) * t))

    arc(lo_f + rf, v0 + rv, math.pi, 1.5 * math.pi)
    side((lo_f + rf, v0), (hi_f - rf, v0))
    arc(hi_f - rf, v0 + rv, 1.5 * math.pi, 2 * math.pi)
    side((hi_f, v0 + rv), (hi_f, v1 - rv))
    arc(hi_f - rf, v1 - rv, 0, 0.5 * math.pi)
    side((hi_f - rf, v1), (lo_f + rf, v1))
    arc(lo_f + rf, v1 - rv, 0.5 * math.pi, math.pi)
    side((lo_f, v1 - rv), (lo_f, v0 + rv))
    return np.array(pts)


def loop_frame(part, f0, f1, v0, v1, margin, corner_r, mat='TrimBlack', thick=0.008, nside=6, narc=5):
    """Black frame sheet: outer loop = exact rect (f0..f1, v0..v1) in (f,v); inner loop = rounded rect inset by
    margin=(front,rear,top,bottom) metres.  Returns inner loop (f,v) for the glass.  v may be signed (full-width windows)."""
    fc, vc = (f0 + f1) / 2, (v0 + v1) / 2
    lo, hi = min(f0, f1), max(f0, f1)
    mf_front, mf_rear, mv_top, mv_bot = margin
    # f increases toward the front: front edge = hi
    fi0 = lo + m2f(fc, vc, mf_rear); fi1 = hi - m2f(fc, vc, mf_front)
    vi0 = v0 + m2v(fc, vc, mv_top); vi1 = v1 - m2v(fc, vc, mv_bot)
    outer = rrect_loop(lo, hi, v0, v1, 0, 0, nside, narc)
    inner = rrect_loop(fi0, fi1, vi0, vi1, m2f(fc, vc, corner_r), m2v(fc, vc, corner_r), nside, narc)
    Po = S_pts(outer[:, 0], outer[:, 1]); Pi = S_pts(inner[:, 0], inner[:, 1])
    no = normals_pts(outer[:, 0], outer[:, 1]); ni = normals_pts(inner[:, 0], inner[:, 1])
    strip(part, Po, Pi, mat, no)
    strip(part, Po - no * thick, Pi - ni * thick, 'PlasticMatte', -no)      # back
    strip(part, Pi, Pi - ni * thick, mat, -(Pi - Pi.mean(axis=0)))             # inner rim faces toward opening
    strip(part, Po, Po - no * thick, mat, (Po - Po.mean(axis=0)))              # outer rim faces away
    return inner
