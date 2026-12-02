"""C4G2 hero hatchback: analytic body surface S(f, v).

Design frame used everywhere: x = lateral (car LEFT = +x), f = forward (three.js +Z),
h = height.  Blender frame is (x, -f, h) so the car's nose points to Blender -Y, which the
glTF exporter turns into three.js +Z.
v in [0,1] runs round the half cross-section: 0 = top centre-line, 1 = sill bottom edge.
"""
import numpy as np

F_END = 2.20          # nose / tail tip (vertical segment)
# plan-view closure per end:  (start |f|, exponent)
CL_FRONT = (1.75, 2.7)
CL_REAR = (1.92, 3.0)
F_C = min(CL_FRONT[0], CL_REAR[0])

VK = np.array([0.0, 0.15, 0.30, 0.50, 0.64, 0.84, 1.0])   # v of the 7 section knots

WHEEL_R = 0.350
AXLE_F = 1.445
ARCH_R = 0.370


def pchip(xs, ys, xq):
    xs = np.asarray(xs, float); ys = np.asarray(ys, float)
    h = np.diff(xs); d = np.diff(ys) / h
    n = len(xs); m = np.zeros(n)
    m[0] = d[0]; m[-1] = d[-1]
    for k in range(1, n - 1):
        if d[k - 1] * d[k] <= 0:
            m[k] = 0
        else:
            w1 = 2 * h[k] + h[k - 1]; w2 = h[k] + 2 * h[k - 1]
            m[k] = (w1 + w2) / (w1 / d[k - 1] + w2 / d[k])
    xq = np.clip(xq, xs[0], xs[-1])
    idx = np.clip(np.searchsorted(xs, xq) - 1, 0, n - 2)
    t = (xq - xs[idx]) / h[idx]
    h00 = 2 * t**3 - 3 * t**2 + 1; h10 = t**3 - 2 * t**2 + t
    h01 = -2 * t**3 + 3 * t**2; h11 = t**3 - t**2
    return h00 * ys[idx] + h10 * h[idx] * m[idx] + h01 * ys[idx + 1] + h11 * h[idx] * m[idx + 1]


FG = np.arange(-2.28, 2.28001, 0.004)


def _gauss(a, sigma_m):
    s = sigma_m / (FG[1] - FG[0])
    if s < 0.5:
        return a
    k = np.arange(-int(4 * s), int(4 * s) + 1)
    w = np.exp(-0.5 * (k / s) ** 2); w /= w.sum()
    pad = len(k) // 2
    ap = np.concatenate([np.full(pad, a[0]), a, np.full(pad, a[-1])])
    return np.convolve(ap, w, mode='valid')


def _mk(tab, sigma):
    xs, ys = zip(*tab)
    return _gauss(pchip(xs, ys, FG), sigma)


# ---------------------------------------------------------------- control tables (metres)
HT = _mk([(-2.28, 0.77), (-2.20, 0.850), (-2.12, 0.899), (-2.03, 0.914),
          (-1.92, 0.926), (-1.80, 0.983), (-1.62, 1.124), (-1.43, 1.256),
          (-1.21, 1.338), (-0.94, 1.387), (-0.63, 1.410), (-0.42, 1.403),
          (-0.22, 1.373), (-0.08, 1.323), (0.10, 1.236), (0.30, 1.109),
          (0.50, 0.988), (0.65, 0.926), (0.76, 0.901), (0.99, 0.880),
          (1.26, 0.859), (1.59, 0.837), (1.88, 0.817), (2.05, 0.803),
          (2.20, 0.760), (2.28, 0.69)], 0.035)


def _fair_hood(arr, fa=0.76, fb=1.92):
    """Fair the hood between the cowl and nose, matching height and slope at both ends."""
    d1 = np.gradient(arr, FG); d2 = np.gradient(d1, FG)
    ia = int(np.searchsorted(FG, fa)); ib = int(np.searchsorted(FG, fb))
    ha, va, hb, vb = arr[ia], d1[ia], arr[ib], d1[ib]
    aa = d2[ia - 5:ia + 6].mean()
    X = FG[ia:ib + 1] - FG[ia]; Lx = X[-1]
    best = None
    for L in np.linspace(0.04, 1.5, 400):
        E = 1.0 - np.exp(-Lx / L)
        M = np.array([[L * E, Lx], [L * (Lx - L * E), Lx * Lx / 2]])
        A, C = np.linalg.solve(M, np.array([vb - va, hb - ha - va * Lx]))
        err = abs(A + C - aa)
        if best is None or err < best[0]:
            best = (err, A, C, L)
    _, A, C, L = best
    out = arr.copy()
    out[ia:ib + 1] = ha + va * X + A * L * (X - L * (1 - np.exp(-X / L))) + C * X * X / 2
    return out


def _nose_roll(arr, fs=1.99, fe=None, he=0.739, n=2.5):
    """Roll the hood lip into the fascia with a superellipse quarter."""
    fe = F_END if fe is None else fe
    i = int(np.searchsorted(FG, fs)); fs = FG[i]
    s0 = np.gradient(arr, FG)[i - 3:i + 4].mean(); hs = arr[i]
    L = fe - fs; A = hs + s0 * L - he
    f = FG[i:]
    t = np.clip((f - fs) / L, 0.0, 1.0)
    g = 1.0 - (1.0 - t ** n) ** (1.0 / n)
    out = arr.copy()
    out[i:] = hs + s0 * (np.minimum(f, fe) - fs) - A * g
    return out


HT = _nose_roll(_fair_hood(HT))

HB = _mk([(-2.28, 0.39), (-2.20, 0.337), (-2.05, 0.290), (-1.84, 0.255),
          (-1.60, 0.210), (-1.04, 0.162), (-0.45, 0.147), (0.42, 0.148),
          (1.04, 0.163), (1.56, 0.205), (1.84, 0.234), (2.05, 0.238),
          (2.20, 0.252), (2.28, 0.29)], 0.043)
XS = _mk([(-2.20, 0.775), (-1.70, 0.810), (-1.10, 0.838), (-0.50, 0.827),
          (0.50, 0.821), (1.10, 0.836), (1.72, 0.832), (2.20, 0.780)], 0.078)
XW = _mk([(-2.23, 0.875), (-1.81, 0.898), (-1.49, 0.915), (-1.15, 0.905),
          (-0.52, 0.881), (0.36, 0.878), (0.97, 0.892), (1.44, 0.914),
          (1.78, 0.903), (2.21, 0.870)], 0.07)
XBELT = _mk([(-2.22, 0.847), (-1.73, 0.887), (-1.33, 0.890), (-0.70, 0.853),
             (0.06, 0.850), (0.59, 0.863), (1.05, 0.885), (1.47, 0.893),
             (2.20, 0.850)], 0.07)
XR = _mk([(-2.23, 0.741), (-1.98, 0.725), (-1.70, 0.685), (-1.43, 0.620),
          (-1.07, 0.590), (-0.60, 0.603), (-0.23, 0.610), (0.00, 0.641),
          (0.30, 0.701), (0.65, 0.755), (1.05, 0.765), (1.70, 0.770),
          (2.24, 0.752)], 0.055)
HBELT = _mk([(-2.25, 0.813), (-1.98, 0.858), (-1.61, 0.890), (-1.15, 0.915),
             (-0.67, 0.911), (-0.21, 0.897), (0.28, 0.864), (0.53, 0.825),
             (0.72, 0.788), (1.10, 0.753), (1.50, 0.738), (2.23, 0.673)], 0.069)
DROP = _mk([(-2.22, 0.032), (-1.83, 0.036), (-1.39, 0.062), (-0.80, 0.071),
            (-0.28, 0.070), (0.20, 0.058), (0.62, 0.046), (1.06, 0.026),
            (1.55, 0.022), (2.24, 0.032)], 0.075)

# Blend the cabin belt into a shallow clearance below the hood and fender crown.
BELT_FA, BELT_FB = 0.57, 0.88
BELT_CLEAR = 0.063


def _belt_front():
    hr = HT - DROP
    c_old = hr - HBELT
    d1 = np.gradient(c_old, FG); d2 = np.gradient(d1, FG)
    ia = int(np.searchsorted(FG, BELT_FA)); ib = int(np.searchsorted(FG, BELT_FB))
    ca, va, aa = c_old[ia], d1[ia], d2[ia - 3:ia + 4].mean()
    L = FG[ib] - FG[ia]
    t = np.clip((FG - FG[ia]) / L, 0.0, 1.0)
    h00 = 1 - 10 * t**3 + 15 * t**4 - 6 * t**5; h10 = t - 6 * t**3 + 8 * t**4 - 3 * t**5
    h20 = 0.5 * t**2 - 1.5 * t**3 + 1.5 * t**4 - 0.5 * t**5; h01 = 10 * t**3 - 15 * t**4 + 6 * t**5
    c = h00 * ca + h10 * L * va + h20 * L * L * aa + h01 * BELT_CLEAR
    return hr - np.where(FG < FG[ia], c_old, c)


HBELT_EFF = _belt_front()


def cl_params(sign):
    return CL_FRONT if sign > 0 else CL_REAR


def closure(f):
    """plan-view width factor (1 in the middle, -> 0 at the tips)."""
    f = np.asarray(f, float)
    a = np.abs(f)
    fc = np.where(f > 0, CL_FRONT[0], CL_REAR[0]); p = np.where(f > 0, CL_FRONT[1], CL_REAR[1])
    t = np.clip((a - fc) / (F_END - fc), 0.0, 1.0)
    return np.power(np.clip(1.0 - t ** p, 0.0, 1.0), 1.0 / p)


def _I(arr, f):
    return np.interp(f, FG, arr)


def control_points(f):
    f = np.atleast_1d(np.asarray(f, float))
    ht = _I(HT, f); hb = _I(HB, f); drop = _I(DROP, f)
    xr = _I(XR, f); xbelt = _I(XBELT, f); xw = _I(XW, f); xs = _I(XS, f)
    hr = ht - drop
    hbelt = np.where(f > BELT_FA, _I(HBELT_EFF, f), np.minimum(_I(HBELT, f), hr - BELT_CLEAR))
    h4 = hb + 0.82 * (hbelt - hb)
    h5 = hb + 0.42 * (hbelt - hb)
    c = closure(f)
    P = np.zeros((len(f), 7, 2))
    P[:, 0] = np.stack([np.zeros_like(f), ht], -1)
    P[:, 1] = np.stack([0.55 * xr * c, ht - 0.30 * drop], -1)
    P[:, 2] = np.stack([xr * c, hr], -1)
    P[:, 3] = np.stack([xbelt * c, hbelt], -1)
    P[:, 4] = np.stack([xw * c, h4], -1)
    P[:, 5] = np.stack([(xw - 0.075) * c, h5], -1)
    P[:, 6] = np.stack([xs * c, hb], -1)
    return P


def _spline_coeffs(P):
    """P: (n,7,2).  Natural cubic spline on chord-length param with a mirrored ghost start so the
    top centre-line tangent is exactly horizontal.  Returns tau (n,9), vals (n,9,2), M (n,9,2)."""
    n = P.shape[0]
    ghost1 = P[:, 1] * np.array([-1.0, 1.0]); ghost2 = P[:, 2] * np.array([-1.0, 1.0])
    E = np.concatenate([ghost2[:, None], ghost1[:, None], P], axis=1)   # (n,9,2)
    ch = np.linalg.norm(np.diff(E, axis=1), axis=2)
    tau = np.concatenate([np.zeros((n, 1)), np.cumsum(ch, axis=1)], axis=1)
    N = E.shape[1]
    A = np.zeros((n, N, N)); rhs = np.zeros((n, N, 2))
    A[:, 0, 0] = 1; A[:, -1, -1] = 1
    hh = np.diff(tau, axis=1)
    for i in range(1, N - 1):
        A[:, i, i - 1] = hh[:, i - 1]
        A[:, i, i] = 2 * (hh[:, i - 1] + hh[:, i])
        A[:, i, i + 1] = hh[:, i]
        rhs[:, i] = 6 * ((E[:, i + 1] - E[:, i]) / hh[:, i, None] - (E[:, i] - E[:, i - 1]) / hh[:, i - 1, None])
    M = np.linalg.solve(A, rhs)
    return tau, E, M


def section_xy(f, v):
    """f: (n,), v: (m,) or (n,m)  ->  x,h arrays (n,m)."""
    f = np.atleast_1d(np.asarray(f, float)); v = np.asarray(v, float)
    n = len(f)
    if v.ndim == 1:
        v = np.broadcast_to(v[None, :], (n, len(v)))
    P = control_points(f)
    tau, E, M = _spline_coeffs(P)
    seg = np.clip(np.searchsorted(VK, v, side='right') - 1, 0, 5)
    u = (v - VK[seg]) / (VK[seg + 1] - VK[seg])
    i = seg + 2
    g1 = lambda A, idx: np.take_along_axis(A, idx, axis=1)
    g2 = lambda A, idx: np.take_along_axis(A, np.repeat(idx[..., None], 2, axis=2), axis=1)
    t0 = g1(tau, i); t1 = g1(tau, i + 1)
    hseg = t1 - t0
    t = t0 + u * hseg
    y0 = g2(E, i); y1 = g2(E, i + 1); M0 = g2(M, i); M1 = g2(M, i + 1)
    a = (t1 - t)[..., None]; b = (t - t0)[..., None]; hs = hseg[..., None]
    out = M0 * a**3 / (6 * hs) + M1 * b**3 / (6 * hs) + (y0 / hs - M0 * hs / 6) * a + (y1 / hs - M1 * hs / 6) * b
    # A narrow shoulder catches light; the broad concave door section rolls into the sill.
    side = np.clip((1.83 - np.abs(f)) / 0.39, 0.0, 1.0)
    side = (side * side * (3.0 - 2.0 * side))[:, None]
    shoulder = 0.016 * np.exp(-0.5 * ((v - 0.528) / 0.030) ** 2)
    door_scoop = 0.024 * np.exp(-0.5 * ((v - 0.769) / 0.083) ** 2)
    sill = 0.018 * np.exp(-0.5 * ((v - 0.942) / 0.033) ** 2)
    return out[..., 0] + side * (shoulder - door_scoop + sill), out[..., 1]


# ------------------------------------------------------------------ final shaping warp
def warp(x, f, h):
    """Small global shape corrections (nose rake, tail tuck).  Smooth, applied to every surface point."""
    f = np.asarray(f, float); h = np.asarray(h, float)
    a = np.abs(f)
    rake_start = AXLE_F + ARCH_R
    w = np.clip((a - rake_start) / (F_END - rake_start), 0, 1)
    w = w * w * (3 - 2 * w)
    hh = np.clip((h - 0.28) / 0.55, 0, 1)
    sgn = np.sign(f)
    rake = np.where(sgn > 0, 0.044, 0.052)      # upper part of nose / tail sits further inboard
    f2 = f - sgn * rake * w * hh
    return x, f2, h


def S(f, v):
    """-> (n,m,3) Blender-space points (x, y=-f, z=h) for the LEFT half. v may be (m,) or (n,m)."""
    f = np.atleast_1d(np.asarray(f, float))
    x, h = section_xy(f, v)
    ff = np.broadcast_to(f[:, None], x.shape)
    x, ff, h = warp(x, ff, h)
    return np.stack([x, -ff, h], -1)


def S1(f, v):
    return S([f], [v])[0, 0]


def hsurf_normal(f, v, df=1e-3, dv=1e-3):
    p = S1(f, v)
    a = S1(f + df, v) - S1(f - df, v)
    b = S1(f, min(v + dv, 1.0)) - S1(f, max(v - dv, 0.0))
    n = np.cross(a, b); n /= np.linalg.norm(n) + 1e-12
    ref = np.array([0.0, p[1], 0.55])
    if np.dot(p - ref, n) < 0:
        n = -n
    return n


# ------------------------------------------------------------------ wheel arches
def arch_v(f, axle_f, r=ARCH_R, hc=WHEEL_R):
    """For each station f return the v where the arch circle crosses the body side (1.0 = no arch)."""
    f = np.atleast_1d(np.asarray(f, float))
    out = np.ones_like(f)
    d = np.abs(f - axle_f)
    vs = np.linspace(0.49, 1.0, 241)
    for i, fi in enumerate(f):
        if d[i] >= r:
            continue
        ha = hc + np.sqrt(r * r - d[i] ** 2)
        x, h = section_xy([fi], vs)
        _, _, h = warp(x[0], np.full_like(vs, fi), h[0])
        # h decreases with v along the side; find crossing
        idx = np.where(h <= ha)[0]
        if len(idx) == 0:
            out[i] = 1.0
        elif idx[0] == 0:
            out[i] = vs[0]
        else:
            j = idx[0]
            t = (h[j - 1] - ha) / (h[j - 1] - h[j] + 1e-12)
            out[i] = vs[j - 1] + t * (vs[j] - vs[j - 1])
    return out
