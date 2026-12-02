"""Cabin: seats, dashboard, steering wheel, console, floor (design coords via P)."""
import math
import numpy as np
from mathutils import Vector, Matrix
from cc_core import Part, P


def _rotx(deg):
    return Matrix.Rotation(math.radians(deg), 3, 'X')


def seat(p, x, f, front=True, lean=17):
    base_h = 0.355
    p.box(P(x, f, base_h - 0.005), (0.40, 0.42, 0.035), 'PlasticMatte', bevel=0.008, seg=1)               # rails
    p.box(P(x, f, base_h + 0.075), (0.50, 0.50, 0.12), 'Interior', bevel=0.040, seg=3)                  # cushion
    p.box(P(x, f - 0.005, base_h + 0.140), (0.33, 0.40, 0.025), 'InteriorAccent', bevel=0.010, seg=2)   # insert
    for sx in (-1, 1):
        p.box(P(x + sx * 0.215, f, base_h + 0.125), (0.075, 0.46, 0.070), 'Interior', bevel=0.025, seg=2)
    # backrest (leans toward the rear = +Blender y)
    R = _rotx(-lean)
    c = Vector(P(x, f - 0.255, base_h + 0.40))
    p.box(c, (0.50, 0.105, 0.60), 'Interior', bevel=0.040, seg=3, rot=R)
    ins = c + R @ Vector((0, -0.054, 0.02))
    p.box(ins, (0.33, 0.014, 0.40), 'InteriorAccent', bevel=0.007, seg=2, rot=R)
    for sx in (-1, 1):
        p.box(c + R @ Vector((sx * 0.215, -0.02, 0.0)), (0.075, 0.095, 0.56), 'Interior', bevel=0.025, seg=2, rot=R)
    if front:
        hr = c + R @ Vector((0, 0.0, 0.385))
        p.box(hr, (0.22, 0.085, 0.15), 'Interior', bevel=0.032, seg=3, rot=R)
        p.box(hr + R @ Vector((0, -0.044, 0.0)), (0.16, 0.010, 0.09), 'InteriorAccent', bevel=0.005, seg=1, rot=R)
        for sx in (-0.05, 0.05):
            p.cyl(hr + R @ Vector((sx, 0, -0.07)), hr + R @ Vector((sx, 0, -0.14)), 0.006, 0.006, seg=8, mat='Chrome')


def build_interior():
    p = Part('Interior')
    # floor mat + cargo floor
    p.box(P(0, -0.05, 0.340), (1.30, 1.90, 0.012), 'Interior', bevel=0.004, seg=1)
    p.box(P(0, -1.38, 0.555), (1.12, 0.62, 0.030), 'Interior', bevel=0.006, seg=1)
    p.box(P(0, -1.12, 0.470), (1.12, 0.020, 0.20), 'Interior', bevel=0.004, seg=1)
    # seats
    seat(p, 0.37, 0.14, True)
    seat(p, -0.37, 0.14, True)
    seat(p, 0.43, -0.58, False, 14)
    seat(p, -0.43, -0.58, False, 14)
    seat(p, 0.0, -0.58, False, 14) if False else None
    p.box(P(0, -0.58, 0.45), (0.28, 0.46, 0.10), 'Interior', bevel=0.03, seg=2)      # centre rear cushion
    R = _rotx(-14)
    p.box(Vector(P(0, -0.83, 0.74)), (0.28, 0.10, 0.50), 'Interior', bevel=0.03, seg=2, rot=R)
    # Lower, rearward dashboard and instruments follow the new cowl.
    def dash(x, f, h):
        return P(x, f - 0.148, h - 0.044)

    p.box(dash(0, 0.64, 0.775), (1.40, 0.36, 0.13), 'Interior', bevel=0.055, seg=3)
    p.box(dash(0, 0.56, 0.60), (1.40, 0.14, 0.30), 'PlasticMatte', bevel=0.020, seg=2)
    p.box(dash(0, 0.545, 0.735), (1.20, 0.018, 0.020), 'InteriorAccent', bevel=0.006, seg=1)
    p.box(dash(0, 0.52, 0.45), (1.0, 0.10, 0.20), 'PlasticMatte', bevel=0.02, seg=2)
    # instrument binnacle + screen + centre screen
    p.box(dash(0.37, 0.595, 0.865), (0.40, 0.16, 0.12), 'Interior', bevel=0.040, seg=3)
    p.box(dash(0.37, 0.514, 0.855), (0.30, 0.008, 0.085), 'TrimBlack', bevel=0.004, seg=1)
    p.box(dash(0.0, 0.60, 0.935), (0.30, 0.024, 0.17), 'TrimBlack', bevel=0.010, seg=2)
    p.tube([dash(0.0, 0.62, 0.84), dash(0.0, 0.61, 0.90)], 0.012, 'PlasticMatte', seg=8)
    # vents
    for x in (-0.55, -0.22, 0.0, 0.62):
        p.cyl(dash(x, 0.505, 0.755 if x else 0.72), dash(x, 0.498, 0.755 if x else 0.72), 0.036, 0.036, seg=20, mat='Chrome', bevel=0.003)
        p.cyl(dash(x, 0.498, 0.755 if x else 0.72), dash(x, 0.495, 0.755 if x else 0.72), 0.028, 0.028, seg=20, mat='TrimBlack')
    # steering wheel (driver = left = +x)
    SW = Vector(dash(0.37, 0.405, 0.86))
    tilt = _rotx(-18)
    p.torus(tuple(SW), 0.175, 0.0155, 'Interior', axis='Y', seg=36, rseg=10)
    for ang in (0, 120, 240):
        pass
    p.box(SW, (0.11, 0.05, 0.11), 'InteriorAccent', bevel=0.02, seg=2)
    p.box(SW + Vector((0, 0.0, -0.075)), (0.30, 0.016, 0.040), 'Interior', bevel=0.010, seg=1)
    p.box(SW + Vector((0.095, 0.0, 0.0)), (0.10, 0.016, 0.030), 'Interior', bevel=0.008, seg=1)
    p.box(SW + Vector((-0.095, 0.0, 0.0)), (0.10, 0.016, 0.030), 'Interior', bevel=0.008, seg=1)
    p.cyl(SW + Vector((0, 0.03, 0)), SW + Vector((0, -0.12, -0.02)), 0.032, 0.040, seg=14, mat='PlasticMatte')
    # centre console
    p.box(P(0, 0.12, 0.44), (0.24, 0.86, 0.22), 'Interior', bevel=0.040, seg=3)
    p.box(P(0, 0.12, 0.555), (0.20, 0.50, 0.020), 'InteriorAccent', bevel=0.006, seg=1)
    p.cyl(P(0, 0.30, 0.56), P(0, 0.30, 0.66), 0.011, 0.011, seg=10, mat='Chrome')
    p.sphere(P(0, 0.30, 0.675), 0.026, 'TrimBlack', seg=16, rings=8)
    for fy in (0.02, -0.08):
        p.cyl(P(0, fy, 0.560), P(0, fy, 0.548), 0.033, 0.033, seg=16, mat='TrimBlack')
    # handbrake + pedals + rear-view mirror
    p.box(P(0, -0.12, 0.60), (0.03, 0.18, 0.05), 'TrimBlack', bevel=0.008, seg=1)
    for x in (0.28, 0.37, 0.46):
        p.box(P(x, 0.47, 0.42), (0.06, 0.02, 0.08), 'Chrome', bevel=0.004, seg=1)
    p.box(P(0, -0.135, 1.245), (0.20, 0.035, 0.055), 'Interior', bevel=0.014, seg=2)
    p.cyl(P(0, -0.144, 1.270), P(0, -0.184, 1.322), 0.007, 0.007, seg=6, mat='PlasticMatte')
    # seat-belt anchors (B-pillar)
    for sx in (-1, 1):
        p.box(P(sx * 0.75, -0.405, 0.78), (0.03, 0.05, 0.30), 'PlasticMatte', bevel=0.006, seg=1)
    return p
