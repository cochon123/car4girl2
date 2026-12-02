"""Body shell, panels, glass: assembles the painted skin parts as Part objects."""
import math
import numpy as np
import bmesh
from mathutils import Vector
from cc_surface import *
import cc_surface as cs
import cc_body as cb
import cc_panels as cp
from cc_core import Part, P
from mathutils import Vector

T_PANEL = 0.011      # sheet thickness shown at panel edges
T_LINER = 0.055      # liner offset inside the skin


def mirrored_copy(part, name=None):
    p = Part(name or part.name)
    p.bm = part.bm.copy()
    p.mats = list(part.mats)
    for v in p.bm.verts:
        v.co.x = -v.co.x
    bmesh.ops.reverse_faces(p.bm, faces=p.bm.faces[:])
    return p


def mirror_in_place(part, weld=True):
    bm = part.bm
    dup = bmesh.ops.duplicate(bm, geom=bm.faces[:])
    for e in dup['geom']:
        if isinstance(e, bmesh.types.BMVert):
            e.co.x = -e.co.x
    bmesh.ops.reverse_faces(bm, faces=[e for e in dup['geom'] if isinstance(e, bmesh.types.BMFace)])
    if weld:
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=2e-4)


def gap_f(f, v):
    return cb.metres_to_f(f, v, cb.GAP)


def gap_v(f, v):
    return cb.metres_to_v(f, v, cb.GAP)


# ------------------------------------------------------------------------------------------------ BODY
def build_body(step_f=0.038, step_v=0.030):
    fs, vr, V, X = cb.build_grid(step_f, step_v)
    nf, nv = X.shape[:2]
    part = Part('Body')
    mask = cb.cells_of(fs, vr, {'BODY'})
    Vs, F = cb.mesh_from_cells(X, mask)
    part.tris_quads(Vs, F, 'CarPaint')
    # ---- thickness rims along hole boundaries and along the bottom edge (not along centre line / tips)
    N = cp.grid_normals(X)
    bm = part.bm
    mi = part.mi('CarPaint')
    def rim_edge(a, b, cen):
        Pa, Pb = X[a], X[b]; Na, Nb = N[a], N[b]
        A = np.array([Pa, Pb]); B = np.array([Pa - Na * T_PANEL, Pb - Nb * T_PANEL])
        mid = (Pa + Pb) / 2
        cp.strip(part, A, B, 'CarPaint', np.tile(mid - cen, (2, 1)), closed=False)
    for i in range(1, nf - 2):
        for j in range(1, nv - 1):
            if not mask[i, j]:
                continue
            cen = X[i:i + 2, j:j + 2].reshape(-1, 3).mean(axis=0)
            if not mask[i - 1, j]:            # f- edge
                rim_edge((i, j), (i, j + 1), cen)
            if not mask[i + 1, j]:            # f+ edge
                rim_edge((i + 1, j), (i + 1, j + 1), cen)
            if j > 0 and not mask[i, j - 1]:  # v- edge
                rim_edge((i, j), (i + 1, j), cen)
            if j + 1 < nv - 1 and not mask[i, j + 1]:   # v+ edge
                rim_edge((i, j + 1), (i + 1, j + 1), cen)
    for i in range(1, nf - 2):
        j = nv - 2
        if mask[i, j]:
            cen = X[i:i + 2, j:j + 2].reshape(-1, 3).mean(axis=0)
            rim_edge((i, j + 1), (i + 1, j + 1), cen)
    # ---- liner (inner offset shell, coarse)
    fb = set(round(b, 6) for b in cb.BREAK_F)
    ci = [k for k in range(nf) if k % 3 == 0 or round(fs[k], 6) in fb or k == nf - 1]
    vbs = set(round(b, 6) for b in cb.BREAK_V)
    cj = [k for k in range(nv) if round(vr[k], 6) in vbs or k % 2 == 0 or k == nv - 1]
    Xc = X[np.ix_(ci, cj)]
    Nc = cp.grid_normals(Xc)
    Xl = Xc - Nc * T_LINER
    fsc, vrc = fs[ci], vr[cj]
    lm = np.zeros((len(ci) - 1, len(cj) - 1), bool)
    for i in range(len(ci) - 1):
        for j in range(len(cj) - 1):
            fc = 0.5 * (fsc[i] + fsc[i + 1]); vc = 0.5 * (vrc[j] + vrc[j + 1])
            lab = cb.cell_label(fc, vc)
            lm[i, j] = lab == 'BODY' or (lab in ('DOOR_F', 'DOOR_R') and vc > 0.50)
    Vl, Fl = cb.mesh_from_cells(Xl, lm, flip=True)
    part.tris_quads(Vl, Fl, 'Interior')
    # ---- wheel arch liners: strip along the arch lip, running inward in x
    for ax in (cs.AXLE_F, -cs.AXLE_F):
        idx = [i for i in range(nf) if abs(fs[i] - ax) < cs.ARCH_R * 0.999]
        if len(idx) < 3:
            continue
        lip = X[idx, nv - 1]                      # (k,3)
        # extend lip down the arch to include the steep ends: use the squeezed rows' last point
        inner_x = 0.585
        A = lip.copy(); B = lip.copy(); B[:, 0] = inner_x
        ref = np.array([[-1.0, 0, 0]] * len(lip))
        cp.strip(part, A, B, 'PlasticMatte', np.array([[1.0, 0, 0]] * len(lip)), closed=False, flip=True)
        # inboard wall: fan from arch centre
        c = np.array([inner_x, -ax, cs.WHEEL_R])
        Vw = np.vstack([B, c[None]])
        k = len(B)
        Fw = [(i, i + 1, k) for i in range(k - 1)]
        part.tris_quads(Vw, Fw, 'PlasticMatte', flip=False)
    # black rocker cladding (overlay) between the wheel arches
    rocker_end = cs.AXLE_F - cs.ARCH_R - 0.040
    fr = np.linspace(-rocker_end, rocker_end, 56)
    d = rocker_end - np.abs(fr)
    ss = np.clip(d / 0.12, 0, 1); ss = ss * ss * (3 - 2 * ss)
    vtop = 0.955 + 0.032 * (1 - ss)
    Vr = vtop[:, None] + (0.9985 - vtop)[:, None] * np.linspace(0, 1, 4)[None, :]
    Xr = cs.S(fr, Vr)
    Xr = Xr + cp.grid_normals(Xr) * 0.0035
    part.grid(Xr, 'PlasticMatte')
    # thin chrome-free highlight line along the top of the cladding
    part.tube([Vector(Xr[i, 0]) for i in range(len(fr))], 0.0022, 'TrimBlack', seg=5)
    mirror_in_place(part)
    return part, (fs, vr, V, X)


# ------------------------------------------------------------------------------------------------ HOOD
def build_hood():
    f0, f1, _, v1 = cb.LAY['hood']
    gf = gap_f(1.2, 0.1); gv = gap_v(1.2, 0.2)
    fs = cp.subdivide([f1 + gf, f0 - gf], 0.03)
    vm = v1 - gv
    vs = np.concatenate([-cp.subdivide([0, vm], 0.022)[::-1][:-1], cp.subdivide([0, vm], 0.022)])
    X = cp.S_grid(fs, vs)
    part = Part('Hood')
    cp.solid_panel(part, X, T_PANEL, 'CarPaint', 'PlasticMatte', 'CarPaint')
    origin = np.array(cp.S_pts([f1 + gf], [0.0])[0])
    return part, origin


# ------------------------------------------------------------------------------------------------ DOORS
DOOR_VB = 0.505     # belt: paint below, black frame + glass above


def build_door(key):
    f0, f1, v0, v1 = cb.LAY[key]           # f0 front edge, f1 rear edge, v0 top, v1 bottom
    front_door = key == 'door_f'
    vc = 0.65
    gf = gap_f(0.2, vc); gv = gap_v(0.2, vc)
    fa = f0 - gf                                   # front edge (hole edge minus gap)
    fb = f1 + (gf * 0.5 if front_door else gf * 0.5 if True else gf)   # rear edge; doors share a seam => half gap each
    if not front_door:
        fa = f0 - gf * 0.5
        fb = f1 + gf
    vt = v0 + gv; vbot = v1 - gv
    part = Part('Door')
    fs = cp.subdivide([fb, fa], 0.036)
    vs = cp.subdivide([DOOR_VB, vbot], 0.030)
    X = cp.S_grid(fs, vs)
    cp.solid_panel(part, X, T_PANEL, 'CarPaint', 'PlasticMatte', 'CarPaint', rims=(True, True, False, True))
    # frame + glass
    inner = cp.loop_frame(part, fb, fa, vt, DOOR_VB, margin=(0.040 if front_door else 0.035, 0.030, 0.022, 0.013),
                          corner_r=0.045)
    # glass behind the frame
    fgl = inner[:, 0]; vgl = inner[:, 1]
    cc = (fgl.min() + fgl.max()) / 2
    f_lo, f_hi = fgl.min() - 0.004, fgl.max() + 0.004
    v_lo, v_hi = vgl.min() - 0.003, vgl.max() + 0.003
    gfs = np.linspace(f_lo, f_hi, 22); gvs = np.linspace(v_lo, v_hi, 7)
    GX = cp.S_grid(gfs, gvs)
    GX = GX - cp.grid_normals(GX) * 0.016
    part.grid(GX, 'Glass')
    part.grid(GX, 'Glass', flip=True)
    # Dark beltline moulding along the window sill.
    ft = np.linspace(fb + 0.012, fa - 0.012, 26)
    Pb = cp.S_pts(ft, np.full_like(ft, DOOR_VB + 0.004)); Nb = cp.normals_pts(ft, np.full_like(ft, DOOR_VB + 0.004))
    part.tube([Vector(Pb[i] + Nb[i] * 0.0022) for i in range(len(ft))], 0.0033, 'TrimBlack', seg=6)
    # door handle + pocket
    fh = fb + 0.17
    for v_h, mat_h in ((0.585, 'CarPaint'),):
        P0 = cp.S_pts([fh], [v_h])[0]; Nn = cp.normals_pts([fh], [v_h])[0]
        Tt = cp.S_pts([fh + 0.01], [v_h])[0] - cp.S_pts([fh - 0.01], [v_h])[0]
        Tt = Tt - Nn * np.dot(Tt, Nn); Tt /= np.linalg.norm(Tt)
        Uu = np.cross(Nn, Tt); Uu /= np.linalg.norm(Uu)
        Tt = np.cross(Uu, Nn)
        from mathutils import Matrix
        Mx = Matrix(((Nn[0], Tt[0], Uu[0]), (Nn[1], Tt[1], Uu[1]), (Nn[2], Tt[2], Uu[2])))
        if Mx.determinant() < 0:
            Mx = Matrix(((Nn[0], -Tt[0], Uu[0]), (Nn[1], -Tt[1], Uu[1]), (Nn[2], -Tt[2], Uu[2])))
        part.box(Vector(P0 - Nn * 0.002), (0.012, 0.150, 0.046), 'TrimBlack', bevel=0.004, seg=2, rot=Mx)
        part.box(Vector(P0 + Nn * 0.005), (0.012, 0.118, 0.022), mat_h, bevel=0.005, seg=3, rot=Mx)
    # liner (door card) -> closed box
    Xl = X - cp.grid_normals(X) * 0.050
    part.grid(Xl, 'Interior', flip=True)
    nn = cp.grid_normals(X)
    for A, B, Bn in ((X[0, :], Xl[0, :], 0), (X[-1, :], Xl[-1, :], 0), (X[:, -1], Xl[:, -1], 0), (X[:, 0], Xl[:, 0], 0)):
        mid = A.mean(axis=0); cen = X.reshape(-1, 3).mean(axis=0)
        cp.strip(part, A - nn[0, 0] * 0.0, B, 'PlasticMatte', np.tile(mid - cen, (len(A), 1)), closed=False)
    hinge = np.array(cp.S_pts([fa], [0.62])[0])
    return part, hinge, (fa, fb, vt, vbot)


# ------------------------------------------------------------------------------------------------ HATCH
def build_hatch():
    f0, f1, _, v1 = cb.LAY['hatch']
    gf = gap_f(-1.75, 0.1); gv = gap_v(-1.75, 0.2)
    fa = f0 - gf; fb = f1 + gf; vm = v1 - gv
    part = Part('Hatch')
    # window hole rect
    wf0, wf1, wv = f0 - 0.057, f1 + 0.160, 0.226
    fs = cp.subdivide([fb, wf1, wf0, fa], 0.03)
    vhalf = cp.subdivide([0, wv, vm], 0.022)
    vs = np.concatenate([-vhalf[::-1][:-1], vhalf])
    X = cp.S_grid(fs, vs)
    ni, nj = X.shape[:2]
    # skin cells outside the window hole
    mask = np.ones((ni - 1, nj - 1), bool)
    for i in range(ni - 1):
        fc = 0.5 * (fs[i] + fs[i + 1])
        for j in range(nj - 1):
            vc = 0.5 * (vs[j] + vs[j + 1])
            if wf1 < fc < wf0 and abs(vc) < wv:
                mask[i, j] = False
    n = cp.grid_normals(X)
    Vo, Fo = cb.mesh_from_cells(X, mask)
    part.tris_quads(Vo, Fo, 'CarPaint')
    Xin = X - n * T_PANEL
    Vi, Fi = cb.mesh_from_cells(Xin, mask, flip=True)
    part.tris_quads(Vi, Fi, 'PlasticMatte')
    # outer rims: border + hole border
    cen = X.reshape(-1, 3).mean(axis=0)
    for A, B in ((X[0, :], Xin[0, :]), (X[-1, :], Xin[-1, :]), (X[:, 0], Xin[:, 0]), (X[:, -1], Xin[:, -1])):
        cp.strip(part, A, B, 'CarPaint', np.tile(A.mean(axis=0) - cen, (len(A), 1)), closed=False)
    # window frame + glass
    inner = cp.loop_frame(part, wf1, wf0, -wv, wv, margin=(0.03, 0.03, 0.025, 0.025), corner_r=0.05)
    # (frame outer loop is the hole rect; hole in skin matches it exactly)
    gf_lo, gf_hi = inner[:, 0].min() - 0.004, inner[:, 0].max() + 0.004
    gv_hi = np.abs(inner[:, 1]).max() + 0.003
    gfs = np.linspace(gf_lo, gf_hi, 18)
    gvs = np.linspace(-gv_hi, gv_hi, 31)
    GX = cp.S_grid(gfs, gvs)
    GX = GX - cp.grid_normals(GX) * 0.010
    part.grid(GX, 'Glass'); part.grid(GX, 'Glass', flip=True)
    # Low painted ducktail on the hatch deck, below the rear glass.
    sf = np.linspace(fb + 0.080, fb + 0.002, 12)
    sv = np.linspace(-0.261, 0.261, 31)
    SX = cp.S_grid(sf, sv)
    t = np.linspace(0.0, 1.0, len(sf))
    taper = np.clip(1 - (np.abs(sv) / 0.261) ** 4, 0, 1)
    Xu = SX.copy()
    Xu[..., 2] += 0.028 * t[:, None] ** 2 * taper[None, :]
    cp.solid_panel(part, Xu, 0.008, 'CarPaint', 'TrimBlack', 'CarPaint', flip=True)
    hinge = np.array(cp.S_pts([fa], [0.0])[0])
    return part, hinge


# ------------------------------------------------------------------------------------------------ FIXED GLASS
def build_fixed_glass():
    """windshield (full width) + left/right quarter windows, with black frames."""
    part = Part('Glass')
    f0, f1, _, v1 = cb.LAY['wsh']
    inner = cp.loop_frame(part, f1, f0, -v1, v1, margin=(0.020, 0.025, 0.020, 0.016), corner_r=0.06)
    gfs = np.linspace(inner[:, 0].min() - 0.004, inner[:, 0].max() + 0.004, 40)
    gv_hi = np.abs(inner[:, 1]).max() + 0.003
    gvs = np.linspace(-gv_hi, gv_hi, 41)
    GX = cp.S_grid(gfs, gvs)
    GX = GX - cp.grid_normals(GX) * 0.012
    part.grid(GX, 'Glass'); part.grid(GX, 'Glass', flip=True)
    pa = [(f0 - 0.025, 0.17), (f0 - 0.24, 0.115), (f0 - 0.45, 0.045)]
    pb = [(f0 - 0.025, -0.10), (f0 - 0.22, -0.085), (f0 - 0.41, -0.12)]
    for pts in (pa, pb):
        pp = np.array(pts)
        PP = cp.S_pts(pp[:, 0], pp[:, 1]); NN = cp.normals_pts(pp[:, 0], pp[:, 1])
        path = [Vector(PP[i] + NN[i] * 0.0 - NN[i] * 0.004) for i in range(len(PP))]
        part.tube(path, 0.0045, 'TrimBlack', seg=6)
    q = Part('q')
    for m in part.mats: q.mi(m)
    # quarter window (left), mirrored below
    qf0, qf1, qv0, qv1 = cb.LAY['qtr']      # qf0 = -0.98 (front), qf1 = -1.45
    qin = cp.loop_frame(q, qf1, qf0, qv0, qv1, margin=(0.022, 0.030, 0.018, 0.016), corner_r=0.04)
    gfs = np.linspace(qin[:, 0].min() - 0.004, qin[:, 0].max() + 0.004, 18)
    gvs = np.linspace(qin[:, 1].min() - 0.003, qin[:, 1].max() + 0.003, 7)
    GX = cp.S_grid(gfs, gvs)
    GX = GX - cp.grid_normals(GX) * 0.014
    q.grid(GX, 'Glass'); q.grid(GX, 'Glass', flip=True)
    qm = mirrored_copy(q)
    part.absorb(q); part.absorb(qm)
    return part
