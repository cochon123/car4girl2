"""Decal-style overlays (lamps, grille, vents) projected onto the body by ray-casting, plus small hardware."""
import math
import numpy as np
import bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from cc_core import Part, P


class Proj:
    def __init__(self, part, end_start):
        bm = part.bm
        bm.verts.index_update()
        paint = part.mats.index('CarPaint')
        self.bvh = BVHTree.FromPolygons([v.co for v in bm.verts],
                                        [[v.index for v in f.verts] for f in bm.faces
                                         if f.material_index == paint])
        self.end_start = end_start

    def hit(self, x, h, direction):
        """Cast only far enough to hit the fascia; ignore opposite and interior surfaces."""
        y0 = -4.0 * direction
        r = self.bvh.ray_cast(Vector((x, y0, h)), Vector((0, direction, 0)), 4.0 - self.end_start)
        if r[0] is None:
            return None
        return np.array(r[0]), np.array(r[1])


def point_in_poly(pts, poly):
    x, y = pts[:, 0], pts[:, 1]
    inside = np.zeros(len(pts), bool)
    n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % n]
        cond = ((y1 > y) != (y2 > y)) & (x < (x2 - x1) * (y - y1) / (y2 - y1 + 1e-15) + x1)
        inside ^= cond
    return inside


def nearest_on_poly(p, poly):
    best = None; bd = 1e9
    n = len(poly)
    for i in range(n):
        a = poly[i]; b = poly[(i + 1) % n]
        ab = b - a
        t = np.clip(np.dot(p - a, ab) / (np.dot(ab, ab) + 1e-15), 0, 1)
        q = a + ab * t
        d = np.linalg.norm(p - q)
        if d < bd:
            bd = d; best = q
    return best, bd


def smooth_poly(pts, n=8, closed=True):
    pts = [np.array(p, float) for p in pts]
    out = []
    N = len(pts)
    rng = range(N) if closed else range(N - 1)
    for i in rng:
        p0 = pts[(i - 1) % N] if closed or i > 0 else pts[i]
        p1 = pts[i]; p2 = pts[(i + 1) % N]
        p3 = pts[(i + 2) % N] if closed or i + 2 < N else pts[(i + 1) % N]
        for k in range(n):
            t = k / n
            out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t ** 3))
    if not closed:
        out.append(pts[-1])
    return np.array(out)


def decal(part, proj, poly, direction, off, mat, res=0.009, flip=False, extra_off=None, along_ray=False):
    """fill polygon (x,h) projected onto the body. returns list of faces"""
    poly = np.array(poly, float)
    x0, h0 = poly.min(axis=0) - res; x1, h1 = poly.max(axis=0) + res
    xs = np.arange(x0, x1 + res, res); hs = np.arange(h0, h1 + res, res)
    nx, nh = len(xs), len(hs)
    G = np.array([[(x, h) for h in hs] for x in xs])
    ins = point_in_poly(G.reshape(-1, 2), poly).reshape(nx, nh)
    cellok = ins[:-1, :-1] | ins[1:, :-1] | ins[:-1, 1:] | ins[1:, 1:]
    use = np.zeros((nx, nh), bool)
    for dx in (0, 1):
        for dh in (0, 1):
            use[dx:nx - 1 + dx, dh:nh - 1 + dh] |= cellok
    pos = {}
    for i in range(nx):
        for j in range(nh):
            if not use[i, j]:
                continue
            p = G[i, j].copy()
            if not ins[i, j]:
                q, d = nearest_on_poly(p, poly)
                p = q
            r = proj.hit(p[0], p[1], direction)
            if r is None:
                continue
            outward = np.array((0, -direction, 0)) if along_ray else r[1]
            pos[(i, j)] = (r[0] + outward * off, r[1])
    V = []; idx = {}
    for k, (v, n) in pos.items():
        idx[k] = len(V); V.append(v)
    F = []
    for i in range(nx - 1):
        for j in range(nh - 1):
            if not cellok[i, j]:
                continue
            ks = [(i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)]
            if all(k in idx for k in ks):
                F.append(tuple(idx[k] for k in ks))
    V = np.array(V)
    # orientation: normal should point away from car along the ray (toward the viewer)
    faces = part.tris_quads(V, F, mat, weld=False)
    part.bm.normal_update()
    sgn = 0
    for f in faces:
        sgn += -direction * f.normal.y if False else (-f.normal.y * direction)
    if sgn < 0:
        for f in faces:
            f.normal_flip()
    return faces


def project_line(proj, pts2d, direction, off, along_ray=False):
    out = []
    for x, h in pts2d:
        r = proj.hit(x, h, direction)
        if r is not None:
            outward = np.array((0, -direction, 0)) if along_ray else r[1]
            out.append(Vector(r[0] + outward * off))
    return out


def bezel(part, proj, poly, direction, off, r, mat, step=0.010):
    poly = np.array(poly, float)
    pts = []
    n = len(poly)
    for i in range(n):
        a = poly[i]; b = poly[(i + 1) % n]
        L = np.linalg.norm(b - a); m = max(1, int(L / step))
        for k in range(m):
            pts.append(a + (b - a) * k / m)
    path = project_line(proj, pts, direction, off)
    if len(path) > 6:
        part.tube(path, r, mat, seg=6, closed=True)


# ------------------------------------------------------------------------------------------ real openings
def rrect_xh(cx, hc, w, h, r, taper=0.0, n=7):
    """rounded rectangle in (x, h): full width w, height h, corner radius r.  taper > 0 pulls the bottom edge in
    by `taper` per side (inverted-trapezoid opening).  Returns an (N,2) array, counter-clockwise."""
    pts = []
    hw, hh = w / 2, h / 2
    for (sx, sh, a0) in ((1, -1, -90), (1, 1, 0), (-1, 1, 90), (-1, -1, 180)):
        ccx = cx + sx * (hw - r); cch = hc + sh * (hh - r)
        for k in range(n + 1):
            a = math.radians(a0 + 90 * k / n)
            x = ccx + r * math.cos(a); y = cch + r * math.sin(a)
            if taper:
                x -= np.sign(x - cx) * taper * (1 - (y - (hc - hh)) / h)
            pts.append((x, y))
    return np.array(pts)


def offset_poly(poly, d):
    """move every vertex of a closed (x,h) polygon inwards by d (small d only; negative grows it)."""
    poly = np.asarray(poly, float)
    out = poly.copy()
    n = len(poly)
    for i in range(n):
        t = poly[(i + 1) % n] - poly[i - 1]
        L = np.linalg.norm(t)
        if L < 1e-12:
            continue
        nrm = np.array([-t[1], t[0]]) / L
        probe = poly[i] + nrm * 1e-4
        if not point_in_poly(probe[None, :], poly)[0]:
            nrm = -nrm
        out[i] = poly[i] + nrm * d
    return out


def _inward_normals(poly):
    poly = np.asarray(poly, float)
    n = len(poly)
    out = np.zeros_like(poly)
    for i in range(n):
        t = poly[(i + 1) % n] - poly[i - 1]
        L = np.linalg.norm(t)
        nrm = np.array([-t[1], t[0]]) / max(L, 1e-12)
        if not point_in_poly((poly[i] + nrm * 1e-4)[None, :], poly)[0]:
            nrm = -nrm
        out[i] = nrm
    return out


def cut_opening(part, proj, poly, depth, inset=0.010, lip=(0.0025, 0.0016), skin='CarPaint', wall='PlasticMatte',
                cells=3, floor=True):
    """Cut a real opening through the front skin of `part` (a Body Part) where the (x,h) polygon `poly`
    projects onto it, and line it with a drafted pocket (wall + floor) so it has depth.  The cut edge is snapped
    onto the polygon, so the outline is crisp regardless of the grid.  Returns the outline loop (list of 3D
    Vectors on the skin, ordered) and the floor ring."""
    bm = part.bm
    poly = np.asarray(poly, float)
    si = part.mats.index(skin)
    lo = poly.min(axis=0) - 0.06; hi = poly.max(axis=0) + 0.06

    def candidates():
        out = []
        for f in bm.faces:
            if f.material_index != si:
                continue
            c = f.calc_center_median()
            if c.y >= -proj.end_start or not (lo[0] < c.x < hi[0] and lo[1] < c.z < hi[1]):
                continue
            hit = proj.hit(c.x, c.z, +1)
            if hit is not None and abs(hit[0][1] - c.y) < 0.018:
                out.append(f)
        return out

    def vflags(faces):
        vs = list({v for f in faces for v in f.verts})
        ins = point_in_poly(np.array([(v.co.x, v.co.z) for v in vs]), poly)
        return {v: bool(i) for v, i in zip(vs, ins)}

    faces = candidates()
    fl = vflags(faces)
    mixed = [f for f in faces if len({fl[v] for v in f.verts}) > 1]
    edges = list({e for f in mixed for e in f.edges})
    if cells > 0 and edges:
        bmesh.ops.subdivide_edges(bm, edges=edges, cuts=cells, use_grid_fill=True)
    bm.faces.ensure_lookup_table()
    faces = candidates()
    cen = np.array([(f.calc_center_median().x, f.calc_center_median().z) for f in faces])
    inside = point_in_poly(cen, poly)
    kill = [f for f, i in zip(faces, inside) if i]
    touched = {v for f in kill for v in f.verts}
    bmesh.ops.delete(bm, geom=kill, context='FACES')
    touched = {v for v in touched if v.is_valid}
    bedges = [e for v in touched for e in v.link_edges if e.is_boundary and e.verts[0] in touched and e.verts[1] in touched]
    bedges = list(set(bedges))
    # ---- order the boundary into one loop
    nbr = {}
    for e in bedges:
        a, b = e.verts
        nbr.setdefault(a, []).append(b); nbr.setdefault(b, []).append(a)
    if not nbr or any(len(neighbors) != 2 for neighbors in nbr.values()):
        raise ValueError(f'Opening at {poly.mean(axis=0)} does not have a closed skin boundary')
    start = next(iter(nbr))
    loop = [start]
    previous, current = start, nbr[start][0]
    while current is not start:
        loop.append(current)
        a, b = nbr[current]
        previous, current = current, b if a is previous else a
    if len(loop) != len(nbr):
        raise ValueError(f'Opening at {poly.mean(axis=0)} cuts multiple surfaces')
    # ---- snap the loop onto the polygon outline, back on the true skin
    for v in loop:
        q, d = nearest_on_poly(np.array([v.co.x, v.co.z]), poly)
        r = proj.hit(q[0], q[1], +1)
        if r is not None:
            v.co = Vector(r[0])
    L2 = np.array([(v.co.x, v.co.z) for v in loop])
    nrm = _inward_normals(L2)
    base = np.array([tuple(v.co) for v in loop])
    mw = part.mi(wall)

    def ring(d, ins):
        out = []
        for p, n in zip(base, nrm):
            out.append(bm.verts.new((p[0] + n[0] * ins, p[1] + d, p[2] + n[1] * ins)))
        return out

    rings = [loop,
             ring(lip[0], lip[1]),
             ring(depth * 0.5, inset * 0.45),
             ring(depth, inset)]
    cx = L2.mean(axis=0)
    n = len(loop)
    for A, B in zip(rings[:-1], rings[1:]):
        quads = []
        sg = 0.0
        for i in range(n):
            j = (i + 1) % n
            quads.append((A[i], A[j], B[j], B[i]))
            a, b, c, d = (q.co for q in quads[-1])
            nn = (b - a).cross(d - a)
            mid = (a + b + c + d) / 4
            inward = Vector((cx[0] - mid.x, 0.0, cx[1] - mid.z))
            sg += nn.normalized().dot(inward.normalized()) if nn.length > 1e-12 and inward.length > 1e-12 else 0
        for q in quads:
            try:
                f = bm.faces.new(q[::-1] if sg < 0 else q)
                f.material_index = mw
            except ValueError:
                pass
    if floor:
        try:
            f = bm.faces.new(rings[-1])
            f.material_index = mw
            f.normal_update()
            if f.normal.y > 0:
                f.normal_flip()
            bmesh.ops.triangulate(bm, faces=[f])
        except ValueError:
            pass
    return [Vector(p) for p in base], rings[-1]
