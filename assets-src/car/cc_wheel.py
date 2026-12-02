"""Wheel assembly (left-side orientation: outer face at +X, axle = X axis through origin)."""
import math
import numpy as np
from mathutils import Vector, Matrix
from cc_core import Part, smoothstep
from cc_surface import WHEEL_R

R_TIRE = WHEEL_R
R_RIM = 0.2570          # 20-inch rim: a low-profile tyre like the reference
W_TIRE = 0.225
BRAKE_SCALE = 1.08
TREAD_W = 0.170
GROOVE_D = 0.0075


def _catmull(pts, n=6, closed=False):
    pts = [np.array(p, float) for p in pts]
    out = []
    for i in range(len(pts) - 1):
        p0 = pts[i - 1] if i > 0 else pts[i]
        p1, p2 = pts[i], pts[i + 1]
        p3 = pts[i + 2] if i + 2 < len(pts) else pts[i + 1]
        for k in range(n):
            t = k / n
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    out.append(pts[-1])
    return out


def build_tire(seg=68, pitch=36):
    part = Part('Tire')
    part.sharp_angle = math.radians(26)
    # sidewall + tread-floor profile (axial x, radius r): outer side (+x) from bead to tread edge
    side = [(0.078, R_RIM + 0.0018), (0.090, R_RIM + 0.007), (0.0985, R_RIM + 0.022),
            (0.1025, R_RIM + 0.046), (0.1010, R_TIRE - 0.028),
            (0.0950, R_TIRE - 0.011), (0.0865, R_TIRE - 0.003)]
    half = _catmull(side, 2)
    Rg = R_TIRE - GROOVE_D
    # Inside bead to tread floor to outside bead.
    neg = [(-x, r) for x, r in half]                 # from bead(-x) up to tread edge(-x)
    pos = list(half)[::-1]                            # from tread edge(+x) down to bead(+x)
    prof_full = neg + [(-0.0840, Rg), (-0.042, Rg), (0.0, Rg), (0.042, Rg), (0.0840, Rg)] + pos
    part.lathe(prof_full, 'Rubber', axis='X', seg=seg)
    # raised sidewall details on the OUTER (+x) side: two thin rings
    for r_ring, h in ((R_RIM + 0.026, 0.0016), (R_TIRE - 0.028, 0.0012)):
        # find sidewall x at r
        xs = np.array([p[0] for p in half]); rs = np.array([p[1] for p in half])
        xr = np.interp(r_ring, rs, xs)
        part.torus((xr, 0, 0), r_ring, h, 'Rubber', axis='X', seg=seg, rseg=6)
    # tread: continuous centre rib + 4 rows of slanted blocks
    rows = 5
    gw = 0.0050
    bw = (TREAD_W - (rows - 1) * gw) / rows
    ins = 0.0016
    rid = part.mi('Rubber')
    kslant = 1.5
    for row in range(rows):
        w0 = -TREAD_W / 2 + row * (bw + gw)
        w1 = w0 + bw
        wc = 0.5 * (w0 + w1)
        if row == 2:
            ring = [(w0, Rg), (w0 + ins, _rtop(w0 + ins)), (w1 - ins, _rtop(w1 - ins)), (w1, Rg)]
            part.lathe(ring, 'Rubber', axis='X', seg=seg)
            continue
        sg = 1 if wc > 0 else -1
        for n in range(pitch):
            th0 = (n + 0.5 * (row % 2)) * 2 * math.pi / pitch
            L = 2 * math.pi / pitch * 0.78
            _block(part, w0, w1, th0 - L / 2, th0 + L / 2, ins, rid, sg * kslant)
    for v in part.bm.verts:
        v.co.x *= W_TIRE / 0.205
    return part


def _rtop(w):
    return R_TIRE - 0.0045 * (w / 0.085) ** 2


def _pt(w, r, th):
    return np.array([w, r * math.cos(th), r * math.sin(th)])


def _block(part, w0, w1, a0, a1, ins, mi, k=0.0):
    bm = part.bm
    ctr_th = 0.5 * (a0 + a1); ctr_w = 0.5 * (w0 + w1)
    cb = []   # bottom corners
    ct = []
    for (w, a) in ((w0, a0), (w1, a0), (w1, a1), (w0, a1)):
        cb.append(_pt(w, R_TIRE - GROOVE_D, a + k * (w - ctr_w)))
    ds = ins / (R_TIRE * 0.5)
    for (w, a, sw, sa) in ((w0, a0, 1, 1), (w1, a0, -1, 1), (w1, a1, -1, -1), (w0, a1, 1, -1)):
        ww = w + sw * ins; aa = a + sa * ds + k * (ww - ctr_w)
        ct.append(_pt(ww, _rtop(ww), aa))
    V = cb + ct
    vs = [bm.verts.new(tuple(p)) for p in V]
    cen = np.mean(V, axis=0)
    faces = [(0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)]
    for f in faces:
        pts = [V[i] for i in f]
        n = np.cross(pts[1] - pts[0], pts[3] - pts[0])
        fc = np.mean(pts, axis=0)
        ids = list(f)
        if np.dot(n, fc - cen) < 0:
            ids = ids[::-1]
        try:
            fobj = bm.faces.new([vs[i] for i in ids]); fobj.material_index = mi
        except ValueError:
            pass


def _sweep_spoke(part, path, widths, depths, mat='RimAlloy'):
    """path: list of (x, r, theta); widths/depths per sample. Section in (tangential, axial)."""
    sec = [(-0.5, -0.55), (-0.5, 0.50), (-0.34, 1.0), (0.34, 1.0), (0.5, 0.50), (0.5, -0.55)]
    rings = []
    for (x, r, th), w, d in zip(path, widths, depths):
        c = np.array([x, r * math.cos(th), r * math.sin(th)])
        u = np.array([0, -math.sin(th), math.cos(th)])
        ring = [c + u * (su * w) + np.array([1.0, 0, 0]) * (sz * d - 0.5 * d) for su, sz in sec]
        rings.append(ring)
    X = np.array(rings)
    part.grid(X, mat, wrap_v=True)
    # end caps
    for end in (0, -1):
        vs = [part.bm.verts.new(tuple(p)) for p in X[end]]
        try:
            f = part.bm.faces.new(vs if end == -1 else vs[::-1]); f.material_index = part.mi(mat)
        except ValueError:
            pass


def build_rim(seg=68, n_spokes=8):
    part = Part('Rim')
    # barrel: lip + tire seat + well (axial x, radius r)
    prof = [(0.0955, 0.1985), (0.0955, 0.2175), (0.0925, 0.2215), (0.0865, 0.2205), (0.0795, 0.2172),
            (0.0740, 0.2159), (-0.0740, 0.2159), (-0.0795, 0.2172), (-0.0865, 0.2205), (-0.0925, 0.2215),
            (-0.0955, 0.2175), (-0.0955, 0.1985), (-0.075, 0.1925), (0.0, 0.1905), (0.075, 0.1925), (0.0955, 0.1985)]
    part.lathe([(x, r * (R_RIM / 0.2159)) for x, r in prof], 'RimAlloy', axis='X', seg=seg)
    # Pairs of concave spokes, staggered for a subtle directional sweep.
    for k in range(n_spokes):
        angle = math.pi / 2 + k * 2 * math.pi / n_spokes
        for sign in (-1, 1):
            path, widths, depths = [], [], []
            for t in np.linspace(0.0, 1.0, 9):
                r = 0.055 + (0.916 * R_RIM - 0.055) * t
                x = 0.049 + 0.050 * t ** 1.6
                theta = angle + sign * (0.103 + 0.054 * t) + 0.095 * t * t
                path.append((x, r, theta))
                widths.append(1.3 * (0.018 - 0.006 * smoothstep(0, 0.76, t) + 0.003 * t ** 5))
                depths.append(0.022 - 0.009 * t)
            _sweep_spoke(part, path, widths, depths)
    # hub plate + centre cap + lug nuts
    part.lathe([(0.020, 0.0), (0.020, 0.066), (0.030, 0.071), (0.044, 0.069), (0.048, 0.062), (0.048, 0.0)], 'RimAlloy', axis='X', seg=48)
    part.lathe([(0.052, 0.0), (0.0545, 0.020), (0.054, 0.030), (0.047, 0.032), (0.046, 0.0)], 'RimAlloy', axis='X', seg=32)
    pcd = 0.1143 / 2
    for k in range(5):
        a = math.radians(90) + k * 2 * math.pi / 5
        c = Vector((0.049, pcd * math.cos(a), pcd * math.sin(a)))
        part.cyl(c, c + Vector((0.016, 0, 0)), 0.0105, 0.0105, seg=6, mat='Chrome', caps=True, bevel=0.002)
    for v in part.bm.verts:
        v.co.x *= W_TIRE / 0.205
    return part


def build_disc(seg=56):
    part = Part('BrakeDisc')
    prof = [(0.030, 0.040), (0.030, 0.074), (0.020, 0.080), (0.0125, 0.086), (0.0125, 0.150), (0.0105, 0.1515),
            (-0.0105, 0.1515), (-0.0125, 0.150), (-0.0125, 0.092), (-0.004, 0.082), (0.004, 0.070), (0.021, 0.070), (0.021, 0.040), (0.030, 0.040)]
    part.lathe(prof, 'BrakeDisc', axis='X', seg=seg)
    # a few concentric machined rings on the friction face
    for r in (0.108, 0.1385):
        part.torus((0.0127, 0, 0), r, 0.0006, 'BrakeDisc', axis='X', seg=seg, rseg=4)
    # cross-drilled look: small dark pockets as shallow cylinders
    for k in range(20):
        a = 2 * math.pi * k / 20
        for r in (0.122,):
            c = Vector((0.0128, r * math.cos(a), r * math.sin(a)))
            part.cyl(c, c + Vector((0.0006, 0, 0)), 0.0042, 0.0042, seg=8, mat='PlasticMatte', caps=True)
    for v in part.bm.verts:
        v.co.y *= BRAKE_SCALE
        v.co.z *= BRAKE_SCALE
    return part


def build_caliper():
    part = Part('Caliper')
    ang = math.radians(-35)            # caliper sits behind the axle (rear = +Y in Blender), upper half
    rot = Matrix.Rotation(-ang, 3, 'X')   # rotate about X so local +Z (radial) points at angle
    def box(c, s, bev):
        ctr = Vector(c)
        M = Matrix.Rotation(ang, 3, 'X')
        part.box(M @ ctr, s, 'BrakeCaliper', bevel=bev, seg=3, rot=M)
    # local frame: radial = +Z? use radial along +Y'/Z' – simpler: place in local coordinates then rotate by M
    # local axes: X axial, Z radial(out), Y tangential
    box((0.027, 0.0, 0.126), (0.030, 0.118, 0.060), 0.007)       # outer body
    box((0.0, 0.0, 0.1585), (0.090, 0.108, 0.024), 0.006)         # bridge over disc edge
    box((-0.027, 0.0, 0.126), (0.030, 0.118, 0.056), 0.007)      # inner body
    M = Matrix.Rotation(ang, 3, 'X')
    for t in (-0.034, 0.034):
        c = M @ Vector((0.0435, t, 0.126))
        part.cyl(c, c + M @ Vector((0.003, 0, 0)), 0.0165, 0.0165, seg=16, mat='PlasticMatte', caps=True)
    for t in (-0.045, 0.045):
        c = M @ Vector((0.0432, t, 0.148))
        part.cyl(c, c + Vector((0.004, 0, 0)), 0.0045, 0.0045, seg=6, mat='Chrome', caps=True)
    for v in part.bm.verts:
        v.co.y *= BRAKE_SCALE
        v.co.z *= BRAKE_SCALE
    return part
