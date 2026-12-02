"""Car4Girl2 hero hatchback — fully procedural, headless:   blender -b -P build_car.py
Builds every part, exports ../../public/models/car.glb (Draco), saves car.blend and manifest.json.
Design frame (x lateral/left+, f forward, h up) -> Blender (x, -f, h) -> glTF/three.js (x, h, f)."""
import sys, os, math, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import numpy as np
import bpy, bmesh
from mathutils import Vector, Matrix
import cc_core as cc
from cc_core import Part, P, make_empty, get_mat
import cc_surface as cs
import cc_body as cb
import cc_panels as cp
import cc_shell as sh
import cc_wheel as cw
import cc_trim as ct
import cc_mech as cm
import cc_interior as ci

ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
GLB = os.path.join(ROOT, 'public', 'models', 'car.glb')
TRACK_X = 0.793
AXLE = cs.AXLE_F
WR = cw.R_TIRE

OBJS = {}      # name -> object
INFO = {}      # manifest data


def bbox_center(part):
    co = np.array([tuple(v.co) for v in part.bm.verts])
    return tuple((co.min(axis=0) + co.max(axis=0)) / 2)


def register(name, obj):
    OBJS[name] = obj
    return obj


def mirror_poly(poly):
    return [(-x, h) for x, h in poly]


# ------------------------------------------------------------------------------------------ lamps / trim
def build_front_trim(body_proj, body):
    """Recessed cross-mesh grille, separate LED blades and louvred corner ducts."""
    head = Part('Headlights')
    trim = Part('BodyTrim')

    def mirrored(poly, sign):
        return np.asarray(poly) if sign > 0 else np.asarray(mirror_poly(poly))[::-1]

    def line(part, points, depth, radius, material, rz=None):
        path = ct.project_line(body_proj, points, +1, depth, along_ray=True)
        part.tube(path, radius, material, seg=6, caps=True, rz=rz)

    # Wide, low trapezoid opening (wider at the top, corners rounded) filled with vertical metal slats.
    grille = ct.smooth_poly([(-0.395, 0.655), (0.395, 0.655), (0.452, 0.628), (0.438, 0.560),
                             (0.392, 0.492), (0.350, 0.476), (-0.350, 0.476), (-0.392, 0.492),
                             (-0.438, 0.560), (-0.452, 0.628)], 4)
    ct.cut_opening(body, body_proj, grille, depth=0.073, inset=0.016)
    ct.bezel(trim, body_proj, ct.offset_poly(grille, -0.003), +1, 0.001, 0.0034, 'TrimBlack', step=0.014)
    slat_border = ct.offset_poly(grille, 0.014)
    for x in np.arange(-0.43, 0.4301, 0.0265):
        # Clip each slat to the opening: intersect the vertical line with the inset outline.
        hs = []
        for i, j in zip(range(len(slat_border)), np.roll(np.arange(len(slat_border)), -1)):
            xa, ha = slat_border[i]; xb, hb = slat_border[j]
            if (xa - x) * (xb - x) < 0:
                hs.append(ha + (hb - ha) * (x - xa) / (xb - xa))
        if len(hs) >= 2:
            h = np.linspace(min(hs), max(hs), 1 + max(2, int((max(hs) - min(hs)) / 0.02)))
            line(trim, zip(np.full_like(h, x), h), -0.032, 0.0034, 'Chrome')
    # a dark cross-bar behind the slats keeps them readable against the cavity
    for h in (0.528, 0.600):
        line(trim, [(x, h) for x in np.linspace(-0.405, 0.405, 24)], -0.040, 0.0042, 'TrimBlack')

    # No centre light bar. Dark jewel pockets rise into the fenders and taper at both tips.
    # Long swept lamps: a pointed inner corner by the grille, a lower edge that dips and a tip that
    # climbs into the fender crown.
    lamp = ct.smooth_poly([(0.478, 0.672), (0.560, 0.702), (0.700, 0.728), (0.815, 0.752),
                           (0.868, 0.764), (0.846, 0.722), (0.780, 0.672), (0.690, 0.634),
                           (0.590, 0.628), (0.510, 0.640)], 4)
    duct = ct.smooth_poly([(0.520, 0.468), (0.650, 0.520), (0.765, 0.548), (0.800, 0.520),
                           (0.784, 0.388), (0.752, 0.318), (0.660, 0.312), (0.570, 0.340)], 5)
    for sign in (1, -1):
        poly = mirrored(lamp, sign)
        ct.cut_opening(body, body_proj, poly, depth=0.064, inset=0.006)
        # The dark reflector makes the lenses and stepped LED blade legible at hero scale.
        ct.decal(head, body_proj, ct.offset_poly(poly, 0.006), +1, -0.041, 'TrimBlack',
                 res=0.012, along_ray=True)
        for x, h in ((0.640, 0.676), (0.735, 0.695)):
            a = np.linspace(0, 2 * np.pi, 20, endpoint=False)
            ring = [(sign * (x + 0.028 * np.cos(t)), h + 0.017 * np.sin(t)) for t in a]
            lens = [(sign * (x + 0.022 * np.cos(t)), h + 0.012 * np.sin(t)) for t in a]
            ct.decal(head, body_proj, ring, +1, -0.033, 'Chrome', res=0.005, along_ray=True)
            ct.decal(head, body_proj, lens, +1, -0.027, 'Glass', res=0.005, along_ray=True)
        led = ct.smooth_poly([(0.490, 0.673), (0.568, 0.700), (0.700, 0.722),
                              (0.800, 0.742), (0.850, 0.754)], 5, closed=False)
        line(head, [(sign * x, h) for x, h in led], -0.019, 0.0033, 'HeadlightEmissive', rz=0.0024)
        ct.decal(head, body_proj, ct.offset_poly(poly, 0.0025), +1, -0.005, 'Glass',
                 res=0.010, along_ray=True)
        ct.bezel(head, body_proj, poly, +1, 0.001, 0.0018, 'TrimBlack', step=0.011)

        vent = mirrored(duct, sign)
        ct.cut_opening(body, body_proj, vent, depth=0.057, inset=0.008)
        # The painted vane rolls from a raised edge into the pocket.
        vane = [(0.566, 0.462), (0.642, 0.479), (0.725, 0.499), (0.790, 0.524)]
        vane = ct.smooth_poly(vane, 6, closed=False)
        leading = ct.project_line(body_proj, [(sign * x, h) for x, h in vane], +1, -0.007, along_ray=True)
        trailing = ct.project_line(body_proj, [(sign * x, h - 0.018) for x, h in vane], +1, -0.029, along_ray=True)
        trim.grid(np.stack((np.array(leading), np.array(trailing)), axis=1), 'CarPaint', flip=sign < 0)
        for pts in ([(0.603, 0.416), (0.687, 0.429), (0.778, 0.461)],
                    [(0.635, 0.373), (0.704, 0.385), (0.770, 0.411)]):
            blade_path = ct.smooth_poly(pts, 7, closed=False)
            line(trim, [(sign * x, h) for x, h in blade_path], -0.030, 0.004, 'TrimBlack', rz=0.005)

    lower = ct.rrect_xh(0.0, 0.320, 0.99, 0.058, 0.023, taper=0.035)
    ct.cut_opening(body, body_proj, lower, depth=0.034, inset=0.009)
    # Low splitter with a rounded forward edge and an underside that returns into the bumper.
    x = np.linspace(-0.80, 0.80, 89)
    profile = 0.265 + 0.026 * (x / 0.80) ** 4
    root = np.array(ct.project_line(body_proj, zip(x, profile), +1, 0.002, along_ray=True))
    span = np.clip(1 - (x / 0.80) ** 6, 0.04, 1.0)
    edge = root + span[:, None] * np.array([0.0, -0.023, -0.012])
    underside = edge + span[:, None] * np.array([0.0, 0.005, -0.007])
    back = root + span[:, None] * np.array([0.0, 0.028, -0.019])
    trim.grid(np.stack((root, edge, underside, back), axis=1), 'TrimBlack')

    # A small plain plate, with simple monoline lettering in the existing metal material.
    plate_h = 0.402
    plate = ct.rrect_xh(0.0, plate_h, 0.108, 0.024, 0.004)
    ct.decal(trim, body_proj, plate, +1, -0.014, 'TrimBlack', res=0.005, along_ray=True)
    glyphs = [[(1, 1), (0, 1), (0, 0), (1, 0)],
              [(0, 1), (0, 0.46), (1, 0.46), (0.76, 0.46), (0.76, 1), (0.76, 0)],
              [(1, 1), (0, 1), (0, 0), (1, 0), (1, 0.46), (0.55, 0.46)],
              [(0, 1), (1, 1), (1, 0.52), (0, 0.52), (0, 0), (1, 0)]]
    for k, glyph in enumerate(glyphs):
        points = [((k - 1.5) * 0.020 + (x - 0.5) * 0.010, plate_h + (h - 0.5) * 0.011)
                  for x, h in glyph]
        line(trim, points, -0.012, 0.00085, 'Chrome')
    return head, trim


def build_rear_trim(body_proj):
    tail = Part('Taillights')
    trim = Part('BodyTrimRear')
    # A narrow linking line with wider blades on the fixed rear quarters, below the hatch.
    bar = ct.smooth_poly([(-0.85, 0.805), (-0.71, 0.812), (-0.49, 0.788), (-0.35, 0.776),
                          (0.35, 0.776), (0.49, 0.788), (0.71, 0.812), (0.85, 0.805),
                          (0.82, 0.755), (0.57, 0.735), (0.40, 0.746), (-0.40, 0.746),
                          (-0.57, 0.735), (-0.82, 0.755)], 4)
    ct.decal(tail, body_proj, bar, -1, 0.0045, 'TrimBlack', res=0.011)
    for sign in (-1, 1):
        pts = ct.smooth_poly([(0.33, 0.762), (0.54, 0.779), (0.71, 0.793), (0.834, 0.791)],
                             9, closed=False)
        path = ct.project_line(body_proj, [(sign * x, h) for x, h in pts], -1, 0.009)
        tail.tube(path, 0.0043, 'TaillightEmissive', seg=6, caps=True, rz=0.003)
        pts = ct.smooth_poly([(0.45, 0.756), (0.59, 0.751), (0.74, 0.759), (0.809, 0.774)],
                             7, closed=False)
        path = ct.project_line(body_proj, [(sign * x, h) for x, h in pts], -1, 0.009)
        tail.tube(path, 0.0038, 'TaillightEmissive', seg=6, caps=True, rz=0.0025)
    path = ct.project_line(body_proj, [(x, 0.762) for x in np.linspace(-0.33, 0.33, 32)], -1, 0.009)
    tail.tube(path, 0.0031, 'TaillightEmissive', seg=6)
    # A shaped lower valance, with a physical return under the sheet metal.
    x = np.linspace(-0.742, 0.742, 83)
    t = x / 0.742
    h = 0.450 - 0.063 * t ** 4
    upper = np.array(ct.project_line(body_proj, zip(x, h), -1, 0.005, along_ray=True))
    span = np.clip(1 - t ** 6, 0.045, 1.0)
    lower = upper + span[:, None] * np.array([0.0, 0.016, -0.109])
    under = lower + span[:, None] * np.array([0.0, -0.022, -0.017])
    back = under + span[:, None] * np.array([0.0, -0.125, 0.006])
    trim.grid(np.stack((upper, lower, under, back), axis=1), 'PlasticMatte', flip=True)
    for xx in (-0.55, -0.18, 0.18, 0.55):
        height = float(np.interp(xx, x, under[:, 2]))
        y = float(np.interp(xx, x, under[:, 1]))
        trim.box((xx, y - 0.054, height - 0.012), (0.018, 0.105, 0.036),
                 'PlasticMatte', bevel=0.004, seg=1)
    for sign in (-1, 1):
        reflector = [(sign * x, h) for x, h in [(0.56, 0.446), (0.76, 0.469), (0.748, 0.449), (0.57, 0.436)]]
        ct.decal(trim, body_proj, reflector, -1, 0.004, 'TrimBlack', res=0.010)
    return tail, trim


# ------------------------------------------------------------------------------------------ assembly
def build_shell():
    body, grid = sh.build_body()
    proj = ct.Proj(body, end_start=cs.AXLE_F + cs.ARCH_R)
    head, ftrim = build_front_trim(proj, body)
    tail, rtrim = build_rear_trim(proj)
    body.absorb(ftrim); body.absorb(rtrim)
    INFO['body_width'] = 2 * max(abs(v.co.x) for v in body.bm.verts)
    body.absorb(build_body_hardware())
    register('Body', body.to_object('Body', origin=bbox_center(body), angle=0.62))
    # hood
    hood, ho = sh.build_hood()
    register('Hood', hood.to_object('Hood', origin=tuple(ho), angle=0.62))
    # doors
    for key, nm in (('door_f', 'F'), ('door_r', 'R')):
        d, hinge, rect = sh.build_door(key)
        dm = sh.mirrored_copy(d)
        register(f'Door_{nm}L', d.to_object(f'Door_{nm}L', origin=tuple(hinge), angle=0.62))
        h2 = hinge.copy(); h2[0] = -h2[0]
        register(f'Door_{nm}R', dm.to_object(f'Door_{nm}R', origin=tuple(h2), angle=0.62))
    hatch, hh = sh.build_hatch()
    register('Hatch', hatch.to_object('Hatch', origin=tuple(hh), angle=0.62))
    g = sh.build_fixed_glass()
    register('Glass', g.to_object('Glass', origin=bbox_center(g), angle=0.62))
    register('Headlights', head.to_object('Headlights', origin=bbox_center(head), angle=0.62))
    register('Taillights', tail.to_object('Taillights', origin=bbox_center(tail), angle=0.62))
    return proj


def build_wheels():
    tire = cw.build_tire(); rim = cw.build_rim(); disc = cw.build_disc(); cal = cw.build_caliper()
    parts = {'Tire': tire, 'Rim': rim, 'BrakeDisc': disc, 'Caliper': cal}
    for nm, (sx, f) in {'FL': (1, AXLE), 'FR': (-1, AXLE), 'RL': (1, -AXLE), 'RR': (-1, -AXLE)}.items():
        em = make_empty(f'Wheel_{nm}', (sx * TRACK_X, -f, WR), size=0.1)
        register(f'Wheel_{nm}', em)
        for pn, p in parts.items():
            q = Part(pn); q.bm = p.bm.copy(); q.mats = list(p.mats); q.sharp_angle = p.sharp_angle
            if sx < 0:
                q = sh.mirrored_copy(q); q.sharp_angle = p.sharp_angle
            q.to_object(pn, parent=em, angle=q.sharp_angle)


def mirror_absorb(part, other):
    part.absorb(other)
    part.absorb(sh.mirrored_copy(other))


def build_body_hardware(proj_unused=None):
    """mirrors, pinch-weld flanges, fuel flap — returned as a Part to be absorbed into Body."""
    p = Part('BodyHW')
    left = Part('hw')
    # wing mirror (left side)
    c = P(0.974, 0.460, 0.940)
    left.sphere(c, 1.0, 'RimAlloy', seg=24, rings=12, scale=(0.083, 0.069, 0.043))
    left.box(c + Vector((0.0, 0.048, 0.0)), (0.123, 0.023, 0.058), 'TrimBlack', bevel=0.010, seg=2)
    left.box(c + Vector((0.0, 0.061, 0.0)), (0.111, 0.009, 0.047), 'Chrome', bevel=0.006, seg=2)
    root = Vector(cs.S1(0.510, 0.420))
    left.tube([root, P(0.889, 0.479, 0.920), P(0.943, 0.462, 0.934)], 0.016, 'TrimBlack', seg=8)
    left.box(c + Vector((0.0, 0.0, -0.043)), (0.13, 0.10, 0.012), 'TrimBlack', bevel=0.004, seg=1)
    mirror_absorb(p, left)
    # pinch-weld flanges (jack points)
    for f in (0.78, -0.78):
        for sx in (1, -1):
            x = float(cp.S_pts([f], [1.0])[0][0])
            p.box(P(sx * (abs(x) + 0.012), f, cs.S1(f, 1.0)[2] + 0.007), (0.050, 0.15, 0.020), 'TrimBlack', bevel=0.004, seg=1)
    # fuel flap on the RIGHT rear quarter
    pts = []
    for a in np.linspace(0, 2 * math.pi, 36, endpoint=False):
        ff = -1.490 + 0.060 * math.cos(a); vv = 0.60 + 0.060 * math.sin(a) / 1.5
        pts.append((ff, vv))
    pts = np.array(pts)
    PP = cp.S_pts(pts[:, 0], pts[:, 1]); NN = cp.normals_pts(pts[:, 0], pts[:, 1])
    ring = [Vector((-(PP[i][0] + NN[i][0] * 0.001), PP[i][1] + NN[i][1] * 0.001, PP[i][2] + NN[i][2] * 0.001)) for i in range(len(PP))]
    p.tube(ring, 0.0022, 'TrimBlack', seg=6, closed=True)
    cen = cp.S_pts([-1.490], [0.60])[0]; ncen = cp.normals_pts([-1.490], [0.60])[0]
    INFO['fuel_flap'] = (-cen[0] - ncen[0] * 0.01, cen[1] + ncen[1] * 0.01, cen[2] + ncen[2] * 0.01)
    return p


def build_mech():
    for name, fn in (('Engine', cm.build_engine), ('Battery', cm.build_battery), ('Radiator', cm.build_radiator),
                     ('Exhaust', cm.build_exhaust), ('FuelTank', cm.build_fuel_tank),
                     ('Suspension', cm.build_suspension), ('Chassis', cm.build_chassis)):
        p = fn()
        register(name, p.to_object(name, origin=bbox_center(p), angle=0.62))
    p = ci.build_interior()
    register('Interior', p.to_object('Interior', origin=bbox_center(p), angle=0.62))


def build_hotspots(proj):
    def hs(name, loc):
        register(name, make_empty(name, loc, display='SPHERE', size=0.03))
    hs('HS_Engine', tuple(P(0.0, 1.20, 0.830)))
    hs('HS_Battery', tuple(P(0.523, 1.425, 0.681)))
    M = Matrix.Rotation(math.radians(-35), 3, 'X')
    cal = Vector((TRACK_X + 0.056, 0, 0)) + Vector((0, -AXLE, WR)) + (M @ Vector((0, 0, 0.126 * cw.BRAKE_SCALE)))
    hs('HS_Brakes', (cal.x, cal.y, cal.z))
    th = math.radians(40)
    hs('HS_Tire', (TRACK_X + cw.W_TIRE / 2 + 0.006, -(AXLE + 0.27 * math.sin(th)), WR + 0.27 * math.cos(th)))
    r = proj.hit(0.70, 0.711, +1)
    hs('HS_Headlights', tuple(Vector(r[0] + r[1] * 0.010)) if r is not None else tuple(P(0.7, 2.05, 0.711)))
    hs('HS_Fuel', INFO['fuel_flap'])
    hs('HS_Exhaust', tuple(P(-0.32, -2.199, 0.293)))
    hs('HS_Suspension', tuple(P(0.615, AXLE + 0.03, 0.55)))
    for nm, sx, f in (('FL', 1, 0.78), ('FR', -1, 0.78), ('RL', 1, -0.78), ('RR', -1, -0.78)):
        x = float(cp.S_pts([f], [1.0])[0][0])
        hs(f'HS_JackPoint_{nm}', tuple(P(sx * (abs(x) + 0.012), f, cs.S1(f, 1.0)[2] - 0.004)))


def build_all():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    proj = build_shell()
    build_wheels()
    build_mech()
    build_hotspots(proj)
    return proj


def tri_count(objs=None):
    n = 0
    for o in bpy.data.objects:
        if o.type == 'MESH':
            n += sum(len(p.vertices) - 2 for p in o.data.polygons)
    return n


# ------------------------------------------------------------------------------------------ export + manifest
import re, struct


def fix_glb_names(path):
    """Blender needs unique names (Tire.001 ...); strip the numeric suffix in the exported node names so every
    Wheel_* has children called exactly Tire / Rim / BrakeDisc / Caliper."""
    b = open(path, 'rb').read()
    magic, ver, total = struct.unpack('<4sII', b[:12])
    clen, ctype = struct.unpack('<II', b[12:20])
    js = json.loads(b[20:20 + clen])
    for n in js.get('nodes', []):
        if 'name' in n:
            n['name'] = re.sub(r'\.\d{3}$', '', n['name'])
    raw = json.dumps(js, separators=(',', ':')).encode()
    raw += b' ' * ((4 - len(raw) % 4) % 4)
    rest = b[20 + clen:]
    out = struct.pack('<4sII', magic, ver, 12 + 8 + len(raw) + len(rest)) + struct.pack('<II', len(raw), ctype) + raw + rest
    open(path, 'wb').write(out)


def preload_draco():
    import ctypes, glob
    cands = [os.path.join(os.path.dirname(os.path.realpath(bpy.app.binary_path)), 'lib')]
    cands += [os.path.join(os.path.dirname(os.path.realpath(bpy.app.binary_path)), '..', 'lib')]
    for d in cands:
        for lib in sorted(glob.glob(os.path.join(d, 'libdraco.so*'))):
            try:
                ctypes.CDLL(lib, mode=ctypes.RTLD_GLOBAL)
                return
            except OSError:
                continue


def export_glb():
    preload_draco()
    os.makedirs(os.path.dirname(GLB), exist_ok=True)
    bpy.ops.object.select_all(action='DESELECT')
    for o in bpy.data.objects:
        o.select_set(True)
    bpy.ops.export_scene.gltf(
        filepath=GLB, export_format='GLB', use_selection=True, export_apply=True, export_yup=True,
        export_draco_mesh_compression_enable=True, export_draco_mesh_compression_level=6,
        export_draco_position_quantization=14, export_draco_normal_quantization=12,
        export_draco_texcoord_quantization=12, export_draco_color_quantization=10, export_draco_generic_quantization=12,
        export_cameras=False, export_lights=False, export_extras=False, export_texcoords=False,
        export_normals=True, export_tangents=False, export_materials='EXPORT', export_vertex_color='NONE',
        export_animations=False, export_skins=False, export_morph=False)
    fix_glb_names(GLB)


def three(v):
    return [round(float(v[0]), 5), round(float(v[2]), 5), round(float(-v[1]), 5)]


def write_manifest(tris):
    top = [o.name for o in bpy.data.objects if o.parent is None and not o.name.startswith('HS_')]
    nodes = {}
    for nm in top:
        o = bpy.data.objects[nm]
        nodes[nm] = {'pivot': three(o.location)}
    notes = {
        'Body': 'centre of the painted shell; mirrors, bumpers, grille, fuel-flap ring and pinch-weld flanges are part of it',
        'Hood': 'hinge line at the cowl; open = rotation about local -X',
        'Hatch': 'hinge at the roof; open = rotation about local +X (rear edge up)',
        'Glass': 'windshield + both quarter windows with black frames',
        'Interior': 'seats, dash, steering wheel, centre console, floor mats',
        'Headlights': 'both lamp units (dark lamp pockets, projector rings and glass; LED blades use HeadlightEmissive)',
        'Taillights': 'full-width linking LED and separate wraparound blades',
        'Engine': 'transverse inline-4 with intake manifold, exhaust manifold, belt + pulleys, gearbox bell housing',
        'Battery': '12 V battery with red + / black - terminals, cables and tray',
        'Radiator': 'radiator core, tanks, hoses, fan + shroud',
        'Exhaust': 'downpipe, catalytic converter, resonator, muffler, polished tailpipe (right of centre, rear)',
        'FuelTank': 'saddle tank under the rear seats + filler neck up to the right-rear fuel flap',
        'Suspension': '4 coil-over struts, front lower arms, rear trailing arms, anti-roll bar',
        'Chassis': 'floor pan, rails, cross-members, front subframe, steering rack, bumper beams',
    }
    for nm in nodes:
        if nm in notes:
            nodes[nm]['notes'] = notes[nm]
    for nm in ('Door_FL', 'Door_RL'):
        nodes[nm]['open'] = {'axis': 'y', 'sign': -1, 'maxDeg': 60}
    for nm in ('Door_FR', 'Door_RR'):
        nodes[nm]['open'] = {'axis': 'y', 'sign': 1, 'maxDeg': 60}
    nodes['Hood']['open'] = {'axis': 'x', 'sign': -1, 'maxDeg': 70}
    nodes['Hatch']['open'] = {'axis': 'x', 'sign': 1, 'maxDeg': 75}
    for nm in ('Wheel_FL', 'Wheel_FR', 'Wheel_RL', 'Wheel_RR'):
        nodes[nm]['notes'] = 'origin at the axle; rolls forward about local +X (positive angle); children Tire, Rim, BrakeDisc, Caliper'
        nodes[nm]['roll'] = {'axis': 'x', 'sign': 1}
    hotspots = {o.name: three(o.location) for o in bpy.data.objects if o.name.startswith('HS_')}
    # overall dimensions from the evaluated geometry (body + wheels only)
    pts = []
    for nm in ('Body', 'Wheel_FL', 'Wheel_FR', 'Wheel_RL', 'Wheel_RR'):
        o = bpy.data.objects[nm]
        objs = [o] + list(o.children)
        for q in objs:
            if q.type == 'MESH':
                for v in q.data.vertices:
                    pts.append(tuple(q.matrix_world @ v.co))
    pts = np.array(pts)
    mn, mx = pts.min(axis=0), pts.max(axis=0)
    manifest = {
        'file': 'public/models/car.glb',
        'triangles': tris,
        'bytes': os.path.getsize(GLB),
        'nodes': nodes,
        'hotspots': hotspots,
        'constants': {
            'wheelRadius': round(WR, 5), 'rimRadius': cw.R_RIM, 'tireWidth': cw.W_TIRE,
            'track': round(2 * TRACK_X, 4), 'wheelbase': round(2 * AXLE, 4),
            'frontAxleZ': AXLE, 'rearAxleZ': -AXLE, 'wheelX': TRACK_X,
            'length': round(float(mx[1] - mn[1]), 3), 'widthWithMirrors': round(float(mx[0] - mn[0]), 3), 'bodyWidth': round(INFO['body_width'], 3), 'height': round(float(mx[2] - mn[2]), 3),
            'gap': cb.GAP,
        },
        'deviations': DEVIATIONS,
    }
    json.dump(manifest, open(os.path.join(HERE, 'manifest.json'), 'w'), indent=2)
    return manifest


DEVIATIONS = [
    "Blender needs unique object names, so the 4 wheels export children called Tire, Tire.001 ... ; build_car.py rewrites the GLB JSON afterwards and strips the numeric suffix, so every Wheel_* has children named exactly Tire, Rim, BrakeDisc, Caliper.",
    "Right-hand wheels (Wheel_FR, Wheel_RR) are mirrored geometry under an un-rotated node, so all four Wheel_* roll forward about local +X with a positive angle (as the contract asks). The right Rim spokes are therefore mirror images of the left ones.",
    "Mirrors, bumper trim, grille, rocker cladding, fuel-flap ring and the pinch-weld flanges at the jacking points are part of Body (not of the doors). Body also carries an inner liner shell (materials Interior / PlasticMatte) and the wheel-house liners, so the cabin and engine bay are not see-through.",
    "Node contents: Glass = windshield + both quarter windows + their black frames + wipers; door glass lives in Door_*; rear window and painted ducktail live in Hatch; Headlights = projectors, dark surrounds, glass covers and LED blades; Taillights = linked rear blades.",
    "Caliper is a child of the Wheel node as the contract asks, so it spins with the wheel when the wheel node is rotated (physically a caliper stays still).",
    "HS_Suspension sits on the front-left strut, which is inboard of the tyre inside the wheel arch. HS_Fuel is on the right-rear quarter (a flap outline only, no separate hinged node). HS_Brakes is on the outer face of the front-left caliper.",
    "All materials are exported with doubleSided=true (Blender's default glTF export); the open sheets (glass, panel skins) rely on it.",
    "Tyre sidewall lettering is not modelled on the car (the wheel-brake model carries it); the car tyre has a real tread (4 slanted block rows + centre rib) and two raised sidewall rings.",
    "Exploded preview uses the same offsets/spins as src/three/LandingScene.tsx (PARTS) so it shows what the site shows; the rear view (preview_exploded_rear.png) is an extra shot of exhaust / fuel tank / rear suspension.",
]


if __name__ == '__main__':
    build_all()
    tris = tri_count()
    print('TRIS', tris)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, 'car.blend'))
    export_glb()
    m = write_manifest(tris)
    print('GLB bytes', os.path.getsize(GLB))
