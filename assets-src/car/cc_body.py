"""Body shell grid on the analytic surface: stations x rows, holes for panels, wheel-arch conformal bottom edge."""
import math
import numpy as np
from cc_surface import *
import cc_surface as cs

GAP = 0.006   # panel gap (m)

# panel layout in (f, v); all cell-aligned
LAY = dict(
    wsh=(0.645, -0.210, 0.0, 0.264),
    hood=(1.975, 0.730, 0.0, 0.281),
    hatch=(-1.255, -2.030, 0.0, 0.345),
    door_f=(0.487, -0.405, 0.30, 0.93),
    door_r=(-0.405, -1.029, 0.30, 0.93),
    qtr=(-1.077, -1.625, 0.32, 0.49),
)

BREAK_F = sorted({-F_END, -CL_REAR[0], CL_FRONT[0], F_END,
                  *(f for rect in LAY.values() for f in rect[:2])})
BREAK_V = sorted({0.0, 0.15, 0.50, 0.528, 0.64, 0.80, 1.0,
                  *(v for rect in LAY.values() for v in rect[2:])})


def _alpha_of_t(t, p):
    return math.asin(min(1.0, max(0.0, t)) ** (p / 2.0))


def _t_of_alpha(a, p):
    return math.sin(a) ** (2.0 / p)


def stations(step=0.038, nose_n=20):
    out = [BREAK_F[0]]
    for a, b in zip(BREAK_F[:-1], BREAK_F[1:]):
        sg = 1 if (a + b) > 0 else -1
        fc, p = cl_params(sg)
        if abs(a) >= fc - 1e-9 and abs(b) >= fc - 1e-9:
            L = F_END - fc
            ta = (abs(a) - fc) / L; tb = (abs(b) - fc) / L
            lo, hi = sorted([ta, tb])
            al, ah = _alpha_of_t(lo, p), _alpha_of_t(hi, p)
            n = max(1, int(math.ceil((ah - al) / (math.pi / 2 / nose_n))))
            ts = [_t_of_alpha(al + (ah - al) * k / n, p) for k in range(n + 1)]
            fs = sorted(sg * (fc + L * t) for t in ts)
            fs[0] = min(a, b); fs[-1] = max(a, b)
            out += fs[1:]
        else:
            n = max(1, int(math.ceil((b - a) / step)))
            out += [a + (b - a) * k / n for k in range(1, n + 1)]
    # Keep the panel stations, adding samples where the arch turns down towards the sill.
    for axle in (-AXLE_F, AXLE_F):
        for a in np.linspace(0.40, math.pi - 0.40, 23):
            f = axle + ARCH_R * math.cos(a)
            if all(abs(f - existing) > 0.009 for existing in out):
                out.append(f)
    out = sorted(set(round(z, 6) for z in out))
    return np.array(out)


def rows(step=0.025):
    out = [BREAK_V[0]]
    for a, b in zip(BREAK_V[:-1], BREAK_V[1:]):
        n = max(1, int(math.ceil((b - a) / step)))
        out += [a + (b - a) * k / n for k in range(1, n + 1)]
    return np.array(out)


def in_rect(fc, vc, r):
    f0, f1, v0, v1 = r
    lo, hi = min(f0, f1), max(f0, f1)
    return lo < fc < hi and v0 < vc < v1


def cell_label(fc, vc):
    for key, tag in (('wsh', 'WSH'), ('hood', 'HOOD'), ('hatch', 'HATCH'), ('door_f', 'DOOR_F'),
                     ('door_r', 'DOOR_R'), ('qtr', 'QTR')):
        if in_rect(fc, vc, LAY[key]):
            return tag
    return 'BODY'


def squeezed_rows(fs, vr):
    """per-station row positions V (n,m): rows below v0 are squeezed up to the wheel arch edge."""
    V = np.tile(vr[None, :], (len(fs), 1))
    va = np.ones(len(fs))
    for ax in (AXLE_F, -AXLE_F):
        va = np.minimum(va, cs.arch_v(fs, ax))
    v0 = 0.505
    k = np.clip((va - v0) / (1.0 - v0), 0.025, 1.0)
    m = vr > v0
    V[:, m] = v0 + (vr[m][None, :] - v0) * k[:, None]
    return V, va


def build_grid(step_f=0.038, step_v=0.030, nose_n=20):
    fs = stations(step_f, nose_n)
    vr = rows(step_v)
    V, va = squeezed_rows(fs, vr)
    X = S(fs, V)          # (nf, nv, 3)
    return fs, vr, V, X


def cells_of(fs, vr, labels_in):
    """boolean (nf-1, nv-1) mask for cells whose label in labels_in"""
    nf, nv = len(fs), len(vr)
    m = np.zeros((nf - 1, nv - 1), bool)
    for i in range(nf - 1):
        fc = 0.5 * (fs[i] + fs[i + 1])
        for j in range(nv - 1):
            vc = 0.5 * (vr[j] + vr[j + 1])
            m[i, j] = cell_label(fc, vc) in labels_in
    return m


def mesh_from_cells(X, mask, flip=False):
    """returns verts (k,3) and faces (quads) for cells where mask True, welded by grid index."""
    nf, nv = X.shape[:2]
    idx = -np.ones((nf, nv), int)
    ii, jj = np.nonzero(mask)
    used = np.zeros((nf, nv), bool)
    for di in (0, 1):
        for dj in (0, 1):
            used[ii + di, jj + dj] = True
    n = used.sum()
    idx[used] = np.arange(n)
    V = X[used]
    F = []
    for i, j in zip(ii, jj):
        q = (idx[i, j], idx[i + 1, j], idx[i + 1, j + 1], idx[i, j + 1])
        F.append(q[::-1] if flip else q)
    return V, F


def patch_grid(f0, f1, v0, v1, nf, nv, inset=(0, 0, 0, 0)):
    """regular param patch sampled at nf x nv (inclusive), inset in metres converted to param by local scale"""
    fs = np.linspace(f0, f1, nf)
    vs = np.linspace(v0, v1, nv)
    return fs, vs


def metres_to_v(f, v, m):
    v = abs(v)
    a = S([f], [v])[0, 0]; b = S([f], [min(v + 0.01, 1.0)])[0, 0]
    return m / (np.linalg.norm(b - a) / 0.01)


def metres_to_f(f, v, m):
    v = abs(v)
    a = S([f], [v])[0, 0]; b = S([f + 0.01], [v])[0, 0]
    return m / (np.linalg.norm(b - a) / 0.01)
