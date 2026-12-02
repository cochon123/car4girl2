"""Under-the-skin parts: engine, battery, radiator, exhaust, fuel tank, suspension, chassis (design coords via P)."""
import math
import numpy as np
from mathutils import Vector, Matrix
from cc_core import Part, P
from cc_surface import AXLE_F, F_END, WHEEL_R


def helix(c, R, h0, h1, turns, n_per=14, axis_tilt=(0, 0)):
    pts = []
    N = int(turns * n_per)
    for i in range(N + 1):
        t = i / N
        a = 2 * math.pi * turns * t
        pts.append(Vector((c[0] + R * math.cos(a), c[1] + R * math.sin(a), h0 + (h1 - h0) * t)))
    return pts


def hull2d(pts):
    pts = sorted(set(map(tuple, pts)))
    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lo = []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0: lo.pop()
        lo.append(p)
    up = []
    for p in reversed(pts):
        while len(up) >= 2 and cross(up[-2], up[-1], p) <= 0: up.pop()
        up.append(p)
    return lo[:-1] + up[:-1]


def pulley(part, x, f, h, r, mat='EngineMetal', w=0.022):
    part.cyl(P(x, f, h), P(x + w, f, h), r, r, seg=24, mat=mat, caps=True, bevel=0.002)
    part.cyl(P(x + w, f, h), P(x + w + 0.004, f, h), r * 0.45, r * 0.45, seg=16, mat='Chrome', caps=True)


# ------------------------------------------------------------------------------------------------ ENGINE
def build_engine():
    p = Part('Engine')
    CF, CH = 1.20, 0.42        # crank axis (f, h)
    px = [-0.1455, -0.0485, 0.0485, 0.1455]
    # block, oil pan, head, cam cover
    p.box(P(0, CF, CH), (0.44, 0.31, 0.27), 'EngineMetal', bevel=0.014, seg=2)
    p.box(P(0, CF, CH - 0.20), (0.38, 0.27, 0.115), 'EngineMetal', bevel=0.012, seg=2)
    p.box(P(0, CF, CH + 0.185), (0.44, 0.29, 0.105), 'EngineMetal', bevel=0.012, seg=2)
    p.box(P(0, CF, CH + 0.282), (0.40, 0.22, 0.060), 'EngineAccent', bevel=0.014, seg=3)
    for k in range(5):
        p.box(P(-0.18 + 0.09 * k, CF, CH + 0.318), (0.012, 0.19, 0.012), 'EngineAccent', bevel=0.003, seg=1)
    # cylinder wall ribs on the exposed block faces
    for xx in px:
        p.box(P(xx, CF + 0.159, CH + 0.02), (0.07, 0.006, 0.2), 'EngineMetal', bevel=0.002, seg=1)
        p.box(P(xx, CF - 0.159, CH + 0.02), (0.07, 0.006, 0.2), 'EngineMetal', bevel=0.002, seg=1)
    # coils + filler cap
    for xx in px:
        p.cyl(P(xx, CF, CH + 0.312), P(xx, CF, CH + 0.385), 0.016, 0.016, seg=12, mat='PlasticMatte', bevel=0.003)
        p.cyl(P(xx, CF, CH + 0.385), P(xx, CF, CH + 0.402), 0.011, 0.011, seg=10, mat='EngineMetal')
    p.cyl(P(0.15, CF + 0.06, CH + 0.312), P(0.15, CF + 0.06, CH + 0.34), 0.026, 0.026, seg=18, mat='Chrome', bevel=0.004)
    # bell housing / transmission on the right (-x) side
    p.cyl(P(-0.22, CF, CH), P(-0.46, CF, CH), 0.17, 0.15, seg=32, mat='EngineMetal', bevel=0.01)
    p.box(P(-0.40, CF + 0.02, CH - 0.15), (0.22, 0.24, 0.16), 'EngineMetal', bevel=0.012, seg=2)
    p.cyl(P(-0.46, CF, CH), P(-0.55, CF, CH), 0.06, 0.05, seg=20, mat='EngineMetal')
    # intake: plenum + runners + throttle body + hose
    PF, PH = CF + 0.33, CH + 0.24
    p.cyl(P(-0.17, PF, PH), P(0.17, PF, PH), 0.050, 0.050, seg=24, mat='PlasticMatte', bevel=0.008)
    for xx in px:
        path = [P(xx, PF - 0.02, PH - 0.02), P(xx, PF - 0.07, PH - 0.05), P(xx, CF + 0.17, CH + 0.20), P(xx, CF + 0.12, CH + 0.20)]
        p.tube(path, 0.020, 'PlasticMatte', seg=10)
    p.cyl(P(0.17, PF, PH), P(0.27, PF, PH), 0.040, 0.040, seg=20, mat='EngineMetal', bevel=0.004)
    hose = [P(0.27, PF, PH), P(0.36, PF + 0.05, PH + 0.04), P(0.34, PF + 0.14, PH + 0.06), P(0.12, PF + 0.20, PH + 0.04), P(-0.18, PF + 0.20, PH + 0.02)]
    p.tube(hose, 0.032, 'Rubber', seg=12)
    # air-box (front-right of bay)
    p.box(P(-0.46, 1.50, 0.56), (0.24, 0.20, 0.17), 'PlasticMatte', bevel=0.014, seg=2)
    for dz in (-0.07, 0.07):
        p.box(P(-0.46, 1.50 + dz * 1.2, 0.64), (0.05, 0.012, 0.03), 'EngineMetal', bevel=0.002, seg=1)
    p.tube([P(-0.34, 1.50, 0.56), P(-0.24, 1.52, 0.60), P(-0.18, PF + 0.20, PH + 0.02)], 0.032, 'Rubber', seg=12)
    # exhaust manifold + collector (rear / firewall side)
    EF, EH = CF - 0.18, CH + 0.19
    for xx in px:
        path = [P(xx, EF + 0.02, EH), P(xx, EF - 0.06, EH - 0.01), P(xx * 0.55 + 0.06, EF - 0.12, EH - 0.12), P(0.06, EF - 0.13, EH - 0.22)]
        p.tube(path, 0.019, 'EngineMetal', seg=10)
    p.cyl(P(0.06, EF - 0.13, EH - 0.22), P(0.08, EF - 0.14, EH - 0.40), 0.040, 0.034, seg=16, mat='EngineMetal', bevel=0.004)
    p.box(P(0.0, EF - 0.045, EH + 0.0), (0.42, 0.012, 0.050), 'EngineMetal', bevel=0.003, seg=1)
    # heat shield
    p.box(P(0.02, EF - 0.19, EH - 0.06), (0.34, 0.006, 0.22), 'PlasticMatte', bevel=0.003, seg=1)
    # accessory drive on the +x (left) end
    XB = 0.225
    pul = [(CF, CH - 0.04, 0.060), (1.52, 0.46, 0.042), (1.38, 0.26, 0.046), (1.06, 0.62, 0.040), (1.22, 0.62, 0.036)]
    for f, h, r in pul:
        pulley(p, XB, f, h, r)
    # alternator body, AC compressor body
    p.cyl(P(XB - 0.10, 1.52, 0.46), P(XB, 1.52, 0.46), 0.048, 0.048, seg=20, mat='EngineMetal', bevel=0.004)
    p.cyl(P(XB - 0.12, 1.38, 0.26), P(XB, 1.38, 0.26), 0.052, 0.052, seg=20, mat='EngineMetal', bevel=0.004)
    p.box(P(XB - 0.06, 1.38, 0.26), (0.10, 0.12, 0.12), 'EngineMetal', bevel=0.01, seg=2)
    # tensioner + oil filter
    pulley(p, XB, 1.30, 0.30, 0.026, mat='EngineAccent', w=0.018)
    p.cyl(P(0.03, CF + 0.20, CH - 0.22), P(0.03, CF + 0.29, CH - 0.22), 0.038, 0.038, seg=18, mat='EngineAccent', bevel=0.004)
    # belt: convex hull of the main pulleys
    pts = []
    for f, h, r in (pul[0], pul[1], pul[2], pul[3], pul[4]):
        for a in np.linspace(0, 2 * math.pi, 60, endpoint=False):
            pts.append((f + (r + 0.004) * math.cos(a), h + (r + 0.004) * math.sin(a)))
    hl = hull2d(pts)
    path = [P(XB + 0.009, f, h) for f, h in hl]
    p.tube(path, 0.012, 'Rubber', seg=8, closed=True, rz=0.0035, up=(1, 0, 0))
    # engine mount arms
    p.box(P(0.25, CF, CH + 0.22), (0.07, 0.16, 0.035), 'EngineMetal', bevel=0.006, seg=1)
    # dipstick handle
    p.tube([P(-0.12, CF + 0.17, CH + 0.12), P(-0.12, CF + 0.19, CH + 0.25), P(-0.12, CF + 0.17, CH + 0.28)], 0.004, 'EngineAccent', seg=6)
    return p


# ------------------------------------------------------------------------------------------------ BATTERY
def build_battery():
    p = Part('Battery')
    bx, bf, bh = 0.455, 1.47, 0.52
    p.box(P(bx, bf, bh - 0.115), (0.30, 0.24, 0.016), 'EngineMetal', bevel=0.004, seg=1)       # tray
    p.box(P(bx, bf, bh), (0.22, 0.17, 0.19), 'PlasticMatte', bevel=0.012, seg=3)                # case
    p.box(P(bx, bf, bh + 0.098), (0.205, 0.155, 0.018), 'PlasticMatte', bevel=0.006, seg=2)     # lid
    p.box(P(bx, bf + 0.0865, bh + 0.0), (0.12, 0.002, 0.07), 'InteriorAccent', bevel=0.001, seg=1)   # label
    # terminals: + red (front-left), - black
    for sx, mat, name in ((1, 'EngineAccent', '+'), (-1, 'TrimBlack', '-')):
        tx = bx + sx * 0.068
        p.cyl(P(tx, bf - 0.045, bh + 0.105), P(tx, bf - 0.045, bh + 0.140), 0.0135, 0.0105, seg=14, mat='Chrome', bevel=0.002)
        p.box(P(tx, bf - 0.045, bh + 0.132), (0.040, 0.034, 0.030), mat, bevel=0.007, seg=2)   # cover
        p.cyl(P(tx, bf - 0.045, bh + 0.147), P(tx, bf - 0.045, bh + 0.152), 0.017, 0.017, seg=12, mat=mat)
    # cables
    p.tube([P(bx + 0.068, bf - 0.045, bh + 0.12), P(bx - 0.02, bf - 0.20, bh + 0.15), P(0.30, 1.20, 0.62)], 0.009, 'EngineAccent', seg=8)
    p.tube([P(bx - 0.068, bf - 0.045, bh + 0.12), P(bx - 0.03, bf - 0.10, bh + 0.0), P(0.50, 1.42, 0.36)], 0.009, 'TrimBlack', seg=8)
    # hold-down
    p.box(P(bx, bf, bh + 0.113), (0.026, 0.205, 0.012), 'EngineMetal', bevel=0.003, seg=1)
    p.tube([P(bx, bf + 0.10, bh + 0.11), P(bx, bf + 0.125, bh - 0.04), P(bx, bf + 0.12, bh - 0.115)], 0.0045, 'EngineMetal', seg=6)
    return p


# ------------------------------------------------------------------------------------------------ RADIATOR
def build_radiator():
    p = Part('Radiator')
    RF, RH = F_END - 0.25, 0.510
    W, H, T = 0.80, 0.34, 0.050
    p.box(P(0, RF, RH), (W, T, H), 'EngineMetal', bevel=0.004, seg=1)                                  # core
    for k in range(34):                                                                              # fins
        xx = -W / 2 + (k + 0.5) * W / 34
        p.box(P(xx, RF + T / 2 + 0.0006, RH), (0.0035, 0.0016, H - 0.01), 'TrimBlack', bevel=0, seg=1)
    for k in range(9):
        p.box(P(0, RF + T / 2 + 0.002, RH - H / 2 + (k + 0.5) * H / 9), (W - 0.01, 0.0012, 0.003), 'PlasticMatte', bevel=0, seg=1)
    for sx in (1, -1):                                                                               # side tanks
        p.box(P(sx * (W / 2 + 0.028), RF, RH), (0.055, 0.062, H + 0.02), 'PlasticMatte', bevel=0.012, seg=3)
    p.box(P(0, RF, RH + H / 2 + 0.012), (W, 0.050, 0.024), 'PlasticMatte', bevel=0.006, seg=2)       # top rail
    p.box(P(0, RF, RH - H / 2 - 0.012), (W, 0.050, 0.024), 'PlasticMatte', bevel=0.006, seg=2)
    # cap + hoses
    # low cap, a little inboard: the nose skin rolls down over the radiator top, a taller cap poked through it
    p.cyl(P(0.24, RF, RH + H / 2 + 0.024), P(0.24, RF, RH + H / 2 + 0.040), 0.022, 0.022, seg=16, mat='EngineAccent', bevel=0.003)
    p.tube([P(0.43, RF - 0.03, RH + 0.12), P(0.40, RF - 0.24, RH + 0.20), P(0.26, 1.10, 0.62)], 0.026, 'Rubber', seg=12)
    p.tube([P(-0.43, RF - 0.03, RH - 0.10), P(-0.38, RF - 0.22, RH - 0.14), P(-0.2, 1.10, 0.30)], 0.026, 'Rubber', seg=12)
    # fan shroud + fan
    FF = RF - 0.075
    p.box(P(0, FF, RH), (0.74, 0.060, 0.32), 'PlasticMatte', bevel=0.012, seg=2)
    p.lathe([(FF - 0.03, 0.172), (FF + 0.025, 0.172), (FF + 0.025, 0.165), (FF - 0.03, 0.165)], 'PlasticMatte', axis='Y', seg=32, center=P(0, 0, RH)[:0] or (0, 0, 0)) if False else None
    ring = []
    p.cyl(P(0, FF + 0.036, RH), P(0, FF - 0.036, RH), 0.168, 0.168, seg=40, mat='TrimBlack', caps=False)
    p.cyl(P(0, FF - 0.02, RH), P(0, FF + 0.03, RH), 0.045, 0.045, seg=20, mat='EngineMetal', bevel=0.004)
    for k in range(9):
        a = 2 * math.pi * k / 9
        c = P(0.07 * math.cos(a) * 0, FF, RH)
        # blade = flattened wedge
        u = Vector((math.cos(a), 0, math.sin(a)))
        base = Vector(P(0, FF, RH))
        t = Vector((-math.sin(a), 0, math.cos(a)))
        pts = []
        sec = []
        for i in range(8):
            r = 0.05 + i * (0.115 / 7)
            w = 0.034 + 0.012 * math.sin(i / 7 * math.pi)
            ctr = base + u * r
            tw = 0.35
            sec.append([ctr + t * (-w / 2) + Vector((0, 1, 0)) * (0.006 * (-1) * (1 - i / 7)),
                        ctr + t * (w / 2) + Vector((0, 1, 0)) * (0.006 * (1 - i / 7)),
                        ctr + t * (w / 2) + Vector((0, 1, 0)) * (0.006 * (1 - i / 7) + 0.004),
                        ctr + t * (-w / 2) + Vector((0, 1, 0)) * (-0.006 * (1 - i / 7) + 0.004)])
        X = np.array([[tuple(v) for v in s] for s in sec])
        p.grid(X, 'PlasticMatte', wrap_v=True)
    # support frame
    p.box(P(0, RF - 0.11, RH + 0.20), (0.95, 0.04, 0.035), 'EngineMetal', bevel=0.006, seg=1)
    return p


# ------------------------------------------------------------------------------------------------ EXHAUST
def build_exhaust():
    p = Part('Exhaust')
    X0 = -0.12
    # downpipe + cat + pipe
    pipe = [P(0.08, 1.04, 0.28), P(0.06, 0.96, 0.22), P(0.0, 0.80, 0.215), P(-0.10, 0.45, 0.215), P(-0.16, -0.10, 0.215),
            P(-0.18, -0.70, 0.22), P(-0.20, -1.00, 0.235)]
    p.tube(pipe, 0.030, 'EngineMetal', seg=14)
    # catalytic converter
    p.cyl(P(0.03, 0.92, 0.22), P(-0.03, 0.62, 0.215), 0.052, 0.052, seg=24, mat='EngineMetal', bevel=0.006)
    p.box(P(0.0, 0.77, 0.275), (0.12, 0.30, 0.012), 'PlasticMatte', bevel=0.003, seg=1)     # heat shield
    # resonator
    p.cyl(P(-0.19, -0.90, 0.24), P(-0.20, -1.25, 0.245), 0.058, 0.058, seg=24, mat='EngineMetal', bevel=0.008)
    mid = [P(-0.20, -1.25, 0.245), P(-0.24, -1.38, 0.255), P(-0.30, -1.44, 0.31)]
    p.tube(mid, 0.030, 'EngineMetal', seg=14)
    # muffler (oval)
    mc = P(-0.32, -1.65, 0.315)
    p.lathe([(-0.25, 0.0), (-0.229, 0.070), (-0.18, 0.082), (0.18, 0.082), (0.229, 0.070), (0.25, 0.0)], 'EngineMetal', axis='Y', seg=24, center=tuple(mc))
    for k in range(3):
        p.torus(tuple(mc + Vector((0, -0.1 + 0.1 * k, 0))), 0.082, 0.004, 'EngineMetal', axis='Y', seg=24, rseg=6)
    # Tailpipe, with the muffler tucked above the bumper's lower edge.
    p.tube([P(-0.32, -1.88, 0.315), P(-0.32, -2.07, 0.29)], 0.030, 'EngineMetal', seg=14)
    p.tube([P(-0.32, -2.07, 0.29), P(-0.32, -2.190, 0.293)], 0.033, 'Chrome', seg=24, caps=False)
    p.torus(tuple(P(-0.32, -2.190, 0.293)), 0.033, 0.004, 'Chrome', axis='Y', seg=24, rseg=6)
    p.tube([P(-0.32, -2.07, 0.29), P(-0.32, -2.189, 0.293)], 0.026, 'TrimBlack', seg=16, caps=False)
    # hangers
    for f in (0.2, -0.45, -1.10):
        p.box(P(-0.14, f, 0.255), (0.04, 0.03, 0.06), 'Rubber', bevel=0.005, seg=1)
    return p


# ------------------------------------------------------------------------------------------------ FUEL TANK
def build_fuel_tank():
    p = Part('FuelTank')
    c = (0.0, -0.58, 0.31)
    p.box(P(0, -0.58, 0.31), (0.94, 0.56, 0.17), 'PlasticMatte', bevel=0.04, seg=4)
    p.box(P(0, -0.58, 0.40), (0.46, 0.42, 0.055), 'PlasticMatte', bevel=0.02, seg=3)           # saddle hump
    p.box(P(0.0, -0.58, 0.435), (0.20, 0.16, 0.016), 'EngineMetal', bevel=0.004, seg=1)
    p.cyl(P(0.25, -0.58, 0.427), P(0.25, -0.58, 0.447), 0.045, 0.045, seg=24, mat='Chrome', bevel=0.004)  # pump flange
    for sx in (-0.30, 0.30):
        p.box(P(sx, -0.58, 0.305), (0.040, 0.60, 0.20), 'EngineMetal', bevel=0.006, seg=1)   # straps
    for i in range(3):
        p.box(P(-0.30 + i * 0.3, -0.85, 0.30), (0.2, 0.008, 0.09), 'PlasticMatte', bevel=0.002, seg=1)
    # filler neck up to the right rear quarter
    neck = [P(-0.40, -0.45, 0.33), P(-0.55, -0.60, 0.38), P(-0.72, -0.95, 0.50), P(-0.80, -1.25, 0.70), P(-0.846, -1.49, 0.81)]
    p.tube(neck, 0.032, 'PlasticMatte', seg=12)
    p.cyl(P(-0.85, -1.49, 0.81), P(-0.82, -1.49, 0.81), 0.030, 0.045, seg=16, mat='Chrome')
    p.tube([P(-0.30, -0.45, 0.36), P(-0.22, -0.20, 0.30), P(-0.14, 0.05, 0.25)], 0.007, 'Rubber', seg=6)   # fuel line
    return p


# ------------------------------------------------------------------------------------------------ SUSPENSION
def _corner(p, sx, f, front):
    """one left-style corner at lateral sign sx (outer side +x * sx) – coords with x mirrored by sx."""
    X = lambda x: sx * x
    hubx = 0.69
    # knuckle
    p.box(P(X(hubx), f, WHEEL_R), (0.077, 0.085, 0.14), 'EngineMetal', bevel=0.008, seg=2)
    # strut: lower mount to top mount
    low = P(X(0.655), f + 0.03, 0.36); top = P(X(0.575), f + (0.03 if front else 0.0), 0.745)
    p.cyl(low, top, 0.026, 0.026, seg=16, mat='EngineMetal', bevel=0.003)           # damper body (lower tube)
    mid = low.lerp(top, 0.55)
    p.cyl(mid, top, 0.0115, 0.0115, seg=10, mat='Chrome')                              # rod
    p.cyl(low.lerp(top, 0.62), top, 0.040, 0.040, seg=14, mat='Rubber') if False else None
    d = (top - low).normalized()
    # spring
    base = low.lerp(top, 0.18); topc = low.lerp(top, 0.82)
    pts = []
    N = 6 * 10
    ax = d; ref = Vector((1, 0, 0)) if abs(ax.x) < 0.9 else Vector((0, 1, 0))
    u = ax.cross(ref).normalized(); v = ax.cross(u).normalized()
    for i in range(N + 1):
        t = i / N
        a = 2 * math.pi * 6 * t
        c = base.lerp(topc, t)
        pts.append(c + u * (0.060 * math.cos(a)) + v * (0.060 * math.sin(a)))
    p.tube(pts, 0.0058, 'EngineAccent', seg=5)
    p.cyl(base - d * 0.006, base + d * 0.008, 0.068, 0.068, seg=20, mat='EngineMetal')
    p.cyl(topc - d * 0.008, topc + d * 0.006, 0.068, 0.068, seg=20, mat='EngineMetal')
    p.cyl(topc + d * 0.06, topc + d * 0.2 + Vector((0, 0, 0)), 0.026, 0.020, seg=14, mat='Rubber') if False else None
    p.cyl(top - d * 0.03, top + d * 0.02, 0.05, 0.05, seg=20, mat='PlasticMatte', bevel=0.006)     # top mount
    p.cyl(low.lerp(top, 0.70), low.lerp(top, 0.94), 0.030, 0.030, seg=12, mat='Rubber', caps=True) if False else None
    # bump-stop bellows
    p.cyl(low.lerp(top, 0.88), low.lerp(top, 0.97), 0.028, 0.034, seg=12, mat='Rubber')
    if front:
        # lower A-arm: knuckle -> two subframe pivots
        k = P(X(0.655), f, 0.27)
        a1 = P(X(0.32), f + 0.20, 0.265); a2 = P(X(0.32), f - 0.18, 0.265)
        p.tube([a1, P(X(0.50), f + 0.07, 0.268), k], 0.016, 'EngineMetal', seg=10)
        p.tube([a2, P(X(0.50), f - 0.06, 0.268), k], 0.016, 'EngineMetal', seg=10)
        p.sphere(k, 0.024, 'EngineMetal', seg=12, rings=8)
        p.cyl(a1 - Vector((0, 0.0, 0.0)), a1 + Vector((0, 0, 0.0)), 0.001, 0.001) if False else None
        for a in (a1, a2):
            p.sphere(a, 0.022, 'Rubber', seg=10, rings=6)
        # tie-rod
        p.tube([P(X(0.64), f - 0.12, 0.30), P(X(0.40), f - 0.14, 0.31)], 0.0075, 'EngineMetal', seg=6)
    else:
        # trailing arm + cross-beam stub
        k = P(X(0.655), f, 0.27)
        p.tube([P(X(0.52), f + 0.45, 0.30), P(X(0.60), f + 0.2, 0.285), k], 0.020, 'EngineMetal', seg=10)
        p.sphere(P(X(0.52), f + 0.45, 0.30), 0.026, 'Rubber', seg=10, rings=6)
        p.tube([P(X(0.60), f - 0.0, 0.26), P(X(0.0), f - 0.02, 0.26)], 0.024, 'EngineMetal', seg=12)


def build_suspension():
    p = Part('Suspension')
    for sx in (1, -1):
        _corner(p, sx, AXLE_F, True)
        _corner(p, sx, -AXLE_F, False)
    # Front anti-roll bar and its end links sit behind the axle.
    end, mid = AXLE_F - 0.12, AXLE_F - 0.18
    bar = [P(0.62, end, 0.30), P(0.50, mid, 0.265), P(0.25, mid, 0.255),
           P(-0.25, mid, 0.255), P(-0.50, mid, 0.265), P(-0.62, end, 0.30)]
    p.tube(bar, 0.0095, 'EngineMetal', seg=10)
    for sx in (1, -1):
        p.tube([P(sx * 0.62, end, 0.30), P(sx * 0.655, end + 0.06, 0.42)], 0.005, 'EngineMetal', seg=6)
    return p


# ------------------------------------------------------------------------------------------------ CHASSIS
def build_chassis():
    p = Part('Chassis')
    # floor pan: profile across x with centre tunnel, swept along f
    xs = [-0.80, -0.62, -0.20, -0.14, -0.10, 0.10, 0.14, 0.20, 0.62, 0.80]
    hs = [0.215, 0.205, 0.205, 0.255, 0.335, 0.335, 0.255, 0.205, 0.205, 0.215]
    fs = [-1.96, -1.65, -1.27, -1.09, -0.30, 0.20, 0.60, 1.00]
    rows = []
    for f in fs:
        rows.append([P(x * (0.81 if f < -1.09 else 1.0), f, h + (0.04 if f < -1.50 else 0) * (1 if abs(x) < 0.7 else 0)) for x, h in zip(xs, hs)])
    X = np.array([[tuple(v) for v in r] for r in rows])
    t = 0.012
    p.grid(X, 'PlasticMatte', flip=False)
    Xb = X.copy(); Xb[..., 2] -= t
    p.grid(Xb, 'PlasticMatte', flip=True)
    for A, B in ((X[0], Xb[0]), (X[-1], Xb[-1]), (X[:, 0], Xb[:, 0]), (X[:, -1], Xb[:, -1])):
        n = len(A)
        V = np.concatenate([A, B])
        F = [(k, k + 1, n + k + 1, n + k) for k in range(n - 1)]
        p.tris_quads(V, F, 'PlasticMatte')
    # longitudinal rails + sills
    for sx in (1, -1):
        p.box(P(sx * 0.66, -0.30, 0.20), (0.07, 2.20, 0.06), 'EngineMetal', bevel=0.012, seg=2)
        p.box(P(sx * 0.36, -1.40, 0.20), (0.06, 0.95, 0.07), 'PlasticMatte', bevel=0.010, seg=2)
        p.box(P(sx * 0.30, 1.35, 0.30), (0.07, 1.20, 0.09), 'EngineMetal', bevel=0.012, seg=2)      # front rails
    # cross members
    for f, w, h in ((0.55, 1.26, 0.20), (-0.20, 1.26, 0.20), (-0.95, 1.26, 0.20), (-1.30, 1.40, 0.26)):
        p.box(P(0, f, h - 0.005), (w, 0.07, 0.05), 'EngineMetal', bevel=0.010, seg=2)
    # front subframe cradle
    p.box(P(0, 1.10, 0.215), (0.82, 0.07, 0.07), 'EngineMetal', bevel=0.012, seg=2)
    p.box(P(0, AXLE_F + 0.18, 0.215), (0.82, 0.07, 0.07), 'EngineMetal', bevel=0.012, seg=2)
    for sx in (1, -1):
        p.box(P(sx * 0.38, AXLE_F - 0.08, 0.215), (0.06, 0.58, 0.07), 'EngineMetal', bevel=0.012, seg=2)
    # steering rack
    p.tube([P(-0.45, AXLE_F - 0.17, 0.30), P(0.45, AXLE_F - 0.17, 0.30)], 0.022, 'EngineMetal', seg=14)
    for sx in (1, -1):
        p.cyl(P(sx * 0.45, AXLE_F - 0.17, 0.30), P(sx * 0.58, AXLE_F - 0.17, 0.30), 0.016, 0.014, seg=10, mat='Rubber')
    # bumper beams
    p.box(P(0, F_END - 0.19, 0.43), (0.86, 0.07, 0.09), 'EngineMetal', bevel=0.014, seg=2)
    p.box(P(0, -F_END + 0.19, 0.52), (0.90, 0.07, 0.09), 'EngineMetal', bevel=0.014, seg=2)
    # firewall / dash support panel
    p.box(P(0, 0.765, 0.55), (1.20, 0.020, 0.54), 'PlasticMatte', bevel=0.006, seg=1)
    # rear spare-wheel well / cargo floor
    p.box(P(0, -1.52, 0.36), (1.0, 0.50, 0.020), 'PlasticMatte', bevel=0.005, seg=1)
    # strut towers
    for sx in (1, -1):
        for f in (AXLE_F + 0.03, -AXLE_F):
            p.cyl(P(sx * 0.575, f, 0.70), P(sx * 0.575, f, 0.775), 0.085, 0.085, seg=24, mat='PlasticMatte', bevel=0.008)
    return p
