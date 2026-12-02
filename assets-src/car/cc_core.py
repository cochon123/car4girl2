"""Shared helpers: materials + a small bmesh-based Part builder (Blender frame; design->Blender via P())."""
import math
import bpy, bmesh
import numpy as np
from mathutils import Vector, Matrix, Euler


def P(x, f, h):
    """design coords (lateral, forward, height) -> Blender vector (x, -f, h)"""
    return Vector((x, -f, h))


# ------------------------------------------------------------------ materials
MAT_DEF = {
    'CarPaint':          dict(base=(0.46, 0.018, 0.022), metal=0.55, rough=0.20, coat=1.0, coat_rough=0.015),
    'Glass':             dict(base=(0.015, 0.025, 0.030), metal=0.0, rough=0.045, alpha=0.38, ior=1.5),
    'Chrome':            dict(base=(0.92, 0.92, 0.94), metal=1.0, rough=0.07),
    'TrimBlack':         dict(base=(0.008, 0.008, 0.010), metal=0.0, rough=0.12, coat=0.6, coat_rough=0.05),
    'PlasticMatte':      dict(base=(0.030, 0.030, 0.034), metal=0.0, rough=0.78),
    'Rubber':            dict(base=(0.018, 0.018, 0.020), metal=0.0, rough=0.92),
    'RimAlloy':          dict(base=(0.105, 0.112, 0.129), metal=1.0, rough=0.26),
    'BrakeDisc':         dict(base=(0.50, 0.50, 0.52), metal=1.0, rough=0.38),
    'BrakeCaliper':      dict(base=(0.90, 0.07, 0.33), metal=0.0, rough=0.32, coat=0.5, coat_rough=0.08),
    'Interior':          dict(base=(0.052, 0.054, 0.064), metal=0.0, rough=0.88),
    'InteriorAccent':    dict(base=(0.162, 0.119, 0.113), metal=0.0, rough=0.62),
    'HeadlightEmissive': dict(base=(0.92, 0.96, 1.0), metal=0.0, rough=0.10, emit=(0.86, 0.93, 1.0), emit_s=1.2),
    'TaillightEmissive': dict(base=(0.55, 0.0, 0.02), metal=0.0, rough=0.10, emit=(1.0, 0.02, 0.05), emit_s=0.55),
    'EngineMetal':       dict(base=(0.56, 0.57, 0.60), metal=1.0, rough=0.42),
    'EngineAccent':      dict(base=(0.86, 0.10, 0.17), metal=0.15, rough=0.38),
}


def get_mat(name):
    m = bpy.data.materials.get(name)
    if m:
        return m
    d = MAT_DEF[name]
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = nt.nodes.get('Principled BSDF')
    def setin(k, v):
        if k in bsdf.inputs:
            bsdf.inputs[k].default_value = v
    setin('Base Color', (*d['base'], 1.0))
    setin('Metallic', d.get('metal', 0.0))
    setin('Roughness', d.get('rough', 0.5))
    if 'alpha' in d:
        setin('Alpha', d['alpha'])
        m.surface_render_method = 'BLENDED'
    if 'ior' in d:
        setin('IOR', d['ior'])
    if 'coat' in d:
        setin('Coat Weight', d['coat']); setin('Coat Roughness', d.get('coat_rough', 0.05))
    if 'emit' in d:
        setin('Emission Color', (*d['emit'], 1.0)); setin('Emission Strength', d['emit_s'])
    return m


# ------------------------------------------------------------------ Part builder
class Part:
    def __init__(self, name):
        self.name = name
        self.bm = bmesh.new()
        self.mats = []
        self.sharp_angle = math.radians(38)

    def mi(self, matname):
        if matname not in self.mats:
            self.mats.append(matname)
        return self.mats.index(matname)

    # ---- raw geometry
    def tris_quads(self, V, F, mat, flip=False, weld=True):
        """V: (n,3) Blender coords, F: list of index tuples (tri/quad/ngon). returns list of faces.
        Coincident points are welded; consecutive duplicate indices collapse (quad->tri)."""
        mi = self.mi(mat)
        bm = self.bm
        V = np.asarray(V, float)
        if weld:
            key = {}
            remap = []
            vs = []
            for p in V:
                k = (round(p[0] * 1e5), round(p[1] * 1e5), round(p[2] * 1e5))
                if k not in key:
                    key[k] = len(vs); vs.append(bm.verts.new(tuple(p)))
                remap.append(key[k])
        else:
            vs = [bm.verts.new(tuple(p)) for p in V]
            remap = list(range(len(vs)))
        out = []
        for f in F:
            ids = []
            for i in f:
                j = remap[i]
                if not ids or ids[-1] != j:
                    ids.append(j)
            if len(ids) > 1 and ids[0] == ids[-1]:
                ids.pop()
            if len(set(ids)) < 3:
                continue
            if flip:
                ids = ids[::-1]
            try:
                fc = bm.faces.new([vs[i] for i in ids])
            except ValueError:
                continue
            fc.material_index = mi
            out.append(fc)
        return out

    def grid(self, X, mat, flip=False, wrap_u=False, wrap_v=False):
        """X: (nu,nv,3) points -> quad grid"""
        nu, nv = X.shape[:2]
        V = X.reshape(-1, 3)
        F = []
        ru = nu if wrap_u else nu - 1
        rv = nv if wrap_v else nv - 1
        for i in range(ru):
            i1 = (i + 1) % nu
            for j in range(rv):
                j1 = (j + 1) % nv
                F.append((i * nv + j, i1 * nv + j, i1 * nv + j1, i * nv + j1))
        return self.tris_quads(V, F, mat, flip)

    def _created(self, ret_verts):
        vs = set(ret_verts)
        fs = {f for v in vs for f in v.link_faces}
        es = {e for f in fs for e in f.edges}
        return list(vs), list(es), list(fs)

    def xform(self, verts, M):
        bmesh.ops.transform(self.bm, matrix=M, verts=verts)

    def box(self, c, size, mat, bevel=0.0, seg=2, rot=None):
        ret = bmesh.ops.create_cube(self.bm, size=1.0)
        vs, es, fs = self._created(ret['verts'])
        M = Matrix.Translation(c)
        if rot is not None:
            M = M @ rot.to_4x4() if hasattr(rot, 'to_4x4') else M @ rot
        M = M @ Matrix.Diagonal((size[0], size[1], size[2], 1.0))
        self.xform(vs, M)
        mi = self.mi(mat)
        for f in fs: f.material_index = mi
        if bevel > 0:
            bmesh.ops.bevel(self.bm, geom=es, offset=bevel, segments=seg, profile=0.55, affect='EDGES')
            for v in vs:
                pass
        return fs

    def cyl(self, p0, p1, r0, r1=None, seg=24, mat='PlasticMatte', caps=True, bevel=0.0, bseg=2):
        p0 = Vector(p0); p1 = Vector(p1)
        r1 = r0 if r1 is None else r1
        d = p1 - p0
        L = d.length
        ret = bmesh.ops.create_cone(self.bm, cap_ends=caps, cap_tris=False, segments=seg,
                                    radius1=r0, radius2=r1, depth=L)
        vs, es, fs = self._created(ret['verts'])
        z = Vector((0, 0, 1))
        q = z.rotation_difference(d.normalized())
        M = Matrix.Translation((p0 + p1) / 2) @ q.to_matrix().to_4x4()
        self.xform(vs, M)
        mi = self.mi(mat)
        for f in fs: f.material_index = mi
        if bevel > 0:
            # bevel only the cap rim edges
            rim = [e for e in es if abs(e.verts[0].co.dot(d.normalized()) - e.verts[1].co.dot(d.normalized())) < 1e-6]
            bmesh.ops.bevel(self.bm, geom=rim, offset=bevel, segments=bseg, profile=0.6, affect='EDGES')
        return fs

    def sphere(self, c, r, mat, seg=16, rings=10, scale=(1, 1, 1)):
        ret = bmesh.ops.create_uvsphere(self.bm, u_segments=seg, v_segments=rings, radius=r)
        vs, es, fs = self._created(ret['verts'])
        M = Matrix.Translation(c) @ Matrix.Diagonal((scale[0], scale[1], scale[2], 1.0))
        self.xform(vs, M)
        mi = self.mi(mat)
        for f in fs: f.material_index = mi
        return fs

    def torus(self, c, R, r, mat, axis='X', seg=32, rseg=10, scale=None):
        pts = []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            ring = []
            for j in range(rseg):
                b = 2 * math.pi * j / rseg
                rr = R + r * math.cos(b)
                ring.append((rr * math.cos(a), rr * math.sin(a), r * math.sin(b)))
            pts.append(ring)
        X = np.array(pts)
        # axis of torus is local Z; rotate to requested axis
        M = Matrix.Identity(3)
        if axis == 'X':
            M = Matrix.Rotation(math.pi / 2, 3, 'Y')
        elif axis == 'Y':
            M = Matrix.Rotation(math.pi / 2, 3, 'X')
        X = (np.array(M) @ X.reshape(-1, 3).T).T.reshape(X.shape) + np.array(c)
        return self.grid(X, mat, wrap_u=True, wrap_v=True)

    def lathe(self, prof, mat, axis='X', seg=48, center=(0, 0, 0), flip=False, closed=False):
        """prof: list of (axial, radius).  axis X/Y/Z"""
        prof = np.array(prof, float)
        rows = []
        for i in range(seg):
            a = 2 * math.pi * i / seg
            ca, sa = math.cos(a), math.sin(a)
            row = []
            for ax, r in prof:
                if axis == 'X':
                    row.append((ax, r * ca, r * sa))
                elif axis == 'Y':
                    row.append((r * ca, ax, r * sa))
                else:
                    row.append((r * ca, r * sa, ax))
            rows.append(row)
        X = np.array(rows) + np.array(center)
        return self.grid(X, mat, wrap_u=True, flip=flip, wrap_v=closed)

    def tube(self, path, r, mat, seg=10, caps=True, up=(0, 0, 1), closed=False, rz=None, taper=None):
        """sweep a circle (radius r, or elliptical r,rz) along a polyline (list of Vectors)."""
        pts = [Vector(p) for p in path]
        n = len(pts)
        rings = []
        up = Vector(up)
        prev_n = None
        for i, p in enumerate(pts):
            if closed:
                t = (pts[(i + 1) % n] - pts[(i - 1) % n]).normalized()
            elif i == 0:
                t = (pts[1] - pts[0]).normalized()
            elif i == n - 1:
                t = (pts[-1] - pts[-2]).normalized()
            else:
                t = (pts[i + 1] - pts[i - 1]).normalized()
            u = up if abs(t.dot(up)) < 0.95 else Vector((1, 0, 0))
            if prev_n is not None:
                # parallel transport
                nrm = prev_n - t * prev_n.dot(t)
                if nrm.length < 1e-6:
                    nrm = t.cross(u)
                nrm.normalize()
            else:
                nrm = t.cross(u).normalized()
            b = t.cross(nrm).normalized()
            prev_n = nrm
            k = 1.0 if taper is None else taper(i / max(n - 1, 1))
            ring = []
            for j in range(seg):
                a = 2 * math.pi * j / seg
                ring.append(p + nrm * (r * k * math.cos(a)) + b * ((rz if rz else r) * k * math.sin(a)))
            rings.append(ring)
        X = np.array([[tuple(v) for v in ring] for ring in rings])
        fs = self.grid(X, mat, wrap_v=True, wrap_u=closed)
        if caps and not closed:
            for end in (0, -1):
                try:
                    vs = [self.bm.verts.new(tuple(v)) for v in X[end]]
                    f = self.bm.faces.new(vs[::-1] if end == 0 else vs)
                    f.material_index = self.mi(mat)
                except Exception:
                    pass
        return fs

    def absorb(self, other):
        """copy all faces of another Part into this one (materials remapped by name)"""
        bm = self.bm
        vmap = {}
        for f in other.bm.faces:
            vs = []
            for v in f.verts:
                if v.index not in vmap or True:
                    pass
            vs = [bm.verts.new(tuple(v.co)) for v in f.verts]
            try:
                nf = bm.faces.new(vs)
                nf.material_index = self.mi(other.mats[f.material_index])
            except ValueError:
                pass
        bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-6)

    # ---- finishing
    def merge(self, dist=1e-5):
        bmesh.ops.remove_doubles(self.bm, verts=self.bm.verts[:], dist=dist)

    def shade(self, angle=None):
        ang = self.sharp_angle if angle is None else angle
        bm = self.bm
        for f in bm.faces:
            f.smooth = True
        for e in bm.edges:
            if len(e.link_faces) == 2:
                try:
                    a = e.calc_face_angle()
                except Exception:
                    a = 0
                e.smooth = a < ang
            else:
                e.smooth = True

    def to_object(self, name=None, origin=(0, 0, 0), coll=None, shade=True, angle=None, parent=None):
        name = name or self.name
        if shade:
            self.shade(angle)
        bm = self.bm
        o = Vector(origin)
        if o.length > 0:
            bmesh.ops.translate(bm, vec=-o, verts=bm.verts[:])
        mesh = bpy.data.meshes.new(name)
        bm.to_mesh(mesh)
        bm.free()
        for mn in self.mats:
            mesh.materials.append(get_mat(mn))
        obj = bpy.data.objects.new(name, mesh)
        obj.location = o
        (coll or bpy.context.scene.collection).objects.link(obj)
        if parent is not None:
            obj.parent = parent
        return obj


def make_empty(name, loc, coll=None, display='PLAIN_AXES', size=0.05, parent=None):
    e = bpy.data.objects.new(name, None)
    e.empty_display_type = display
    e.empty_display_size = size
    e.location = Vector(loc)
    (coll or bpy.context.scene.collection).objects.link(e)
    if parent is not None:
        e.parent = parent
    return e


def poly_area_xy(pts):
    pts = np.asarray(pts)
    x, y = pts[:, 0], pts[:, 1]
    return 0.5 * np.sum(x * np.roll(y, -1) - np.roll(x, -1) * y)


def smoothstep(a, b, x):
    t = np.clip((np.asarray(x, float) - a) / (b - a), 0, 1)
    return t * t * (3 - 2 * t)
