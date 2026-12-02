"""Render the preview PNGs from the exported GLB (what the website sees).  blender -b -P render_previews.py [-- names...]"""
import sys, os, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import bpy
from mathutils import Vector
import studio

ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
GLB = os.path.join(ROOT, 'public', 'models', 'car.glb')
argv = [a for a in (sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []) if not a.startswith('hide=')]
W, H, SAMPLES = 1280, 720, 112
OUT = HERE
names = argv or ['front34', 'rear34', 'side', 'exploded']
for a in list(names):
    if a.startswith('out='):
        OUT = a[4:]; names.remove(a)
    if a.startswith('spp='):
        SAMPLES = int(a[4:]); names.remove(a)

EXPL = {'Wheel_FL': (1.3, 0, 0.35), 'Wheel_FR': (-1.3, 0, 0.35), 'Wheel_RL': (1.3, 0, -0.35), 'Wheel_RR': (-1.3, 0, -0.35),
        'Door_FL': (1.1, 0.6, 0.15), 'Door_RL': (1.1, 0.6, -0.25), 'Door_FR': (-1.1, 0.6, 0.15), 'Door_RR': (-1.1, 0.6, -0.25),
        'Hood': (0, 2.35, 0.75), 'Hatch': (0, 1.95, -1.25), 'Body': (0, 1.65, 0), 'Glass': (0, 2.0, 0),
        'Headlights': (0, 1.6, 1.1), 'Taillights': (0, 1.6, -1.1), 'Interior': (0, 0.62, -0.15),
        'Engine': (0, 0.6, 1.5), 'Battery': (0.95, 0.9, 1.4), 'Radiator': (0, 0.4, 2.35), 'Exhaust': (-0.95, 0.12, -1.3),
        'FuelTank': (0.9, 0.28, -1.05), 'Suspension': (0, 0.04, 0)}
EXPL_ROT = {'Door_FL': (0, -0.35, 0), 'Door_RL': (0, -0.25, 0), 'Door_FR': (0, 0.35, 0), 'Door_RR': (0, 0.25, 0),
            'Hood': (-0.3, 0, 0), 'Hatch': (0.35, 0, 0)}

import ctypes, glob
for d in (os.path.join(os.path.dirname(os.path.realpath(bpy.app.binary_path)), 'lib'),):
    for lib in sorted(glob.glob(os.path.join(d, 'libdraco.so*'))):
        try:
            ctypes.CDLL(lib, mode=ctypes.RTLD_GLOBAL); break
        except OSError:
            pass
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=GLB)
studio.setup(W, H, SAMPLES, bg=(0.60, 0.62, 0.67), floor=0.52)
# hide HS empties
for o in bpy.data.objects:
    if o.name.startswith('HS_'):
        o.hide_render = True
        o.hide_viewport = True

# the car faces -Y in Blender; the cyclorama wall is behind (+Y). Camera presets (front = -Y, left = +X)
CAMS = {
    'front34': ((4.35, -5.25, 1.30), (0.0, 0.0, 0.66), 50),
    'rear34': ((-4.45, 5.4, 1.35), (0.0, 0.0, 0.66), 50),
    'side': ((8.4, 0.0, 0.80), (0.0, 0.0, 0.70), 50),
    'ref': ((6.3, -7.6, 0.60), (0.0, -0.15, 0.60), 85),   # low, long-lens 3/4 like the reference photo
    'front': ((0.0, -8.5, 0.85), (0.0, 0.0, 0.70), 50),
    'nose34': ((2.6, -4.3, 0.95), (0.2, -1.8, 0.55), 50),
    'fender': ((2.3, -3.0, 1.25), (0.7, -1.3, 0.72), 45),
    'hoodfront': ((0.9, -2.9, 1.05), (0.25, -1.95, 0.76), 40),
    'hl_side': ((3.0, -2.6, 0.85), (0.8, -1.9, 0.66), 35),
    'dbg_nose': ((2.4, -4.0, 1.0), (0.2, -1.9, 0.55), 50),
    'dbg_front': ((0.0, -4.6, 0.75), (0.0, -2.0, 0.6), 50),
    'dbg_top': ((0.0, -2.2, 3.2), (0.0, -1.6, 0.6), 50),
    'dbg_wheel': ((3.6, -2.6, 0.6), (0.8, -1.3, 0.35), 50),
    'dbg_rear': ((-2.4, 4.4, 1.2), (-0.1, 1.9, 0.7), 50),
    'dbg_bay': ((0.0, -4.5, 3.8), (0.0, -1.3, 0.4), 50),
    'side_r': ((-8.4, 0.0, 0.80), (0.0, 0.0, 0.70), 50),
    'dbg_fender': ((3.4, -2.2, 1.35), (0.7, -0.5, 0.8), 55),
    'hood_open': ((3.6, -5.2, 2.6), (0.0, -1.0, 0.8), 50),
    'doors_open': ((6.2, -6.0, 3.0), (0.0, 0.0, 0.8), 50),
    'exploded': ((8.6, -9.6, 5.0), (0.0, -0.2, 1.35), 55),
    'exploded_rear': ((-3.5, 11.5, 6.0), (0.0, 0.3, 1.25), 50),
}
EXPLODED_YAW = -0.32


def apply_explode():
    for n, (x, y, z) in EXPL.items():
        o = bpy.data.objects.get(n)
        if o:
            o.location += Vector((x, -z, y))
        if n in EXPL_ROT:
            o = bpy.data.objects[n]
            o.rotation_mode = 'XYZ'
            rx, ry, rz = EXPL_ROT[n]
            # three (x,y,z) rotation -> Blender: x stays, three-y -> Blender z, three-z -> Blender -y
            o.rotation_euler = (rx, -rz, ry)


def only_explode(keys):
    for n in keys:
        o = bpy.data.objects.get(n)
        x, y, z = EXPL[n]
        o.location += Vector((x, -z, y))


HIDE = [a[5:] for a in sys.argv if a.startswith('hide=')]
for h in HIDE:
    for hn in h.split(','):
        o = bpy.data.objects.get(hn)
        if o:
            o.hide_render = True
for nm in names:
    if nm.startswith('exploded'):
        apply_explode()
    if nm in ('hood_open', 'doors_open'):
        def rot(n, x=0.0, y=0.0, z=0.0):
            o = bpy.data.objects[n]; o.rotation_mode = 'XYZ'; o.rotation_euler = (x, y, z)
        rot('Hood', -math.radians(62))
        if nm == 'doors_open':
            for n, s in (('Door_FL', -1), ('Door_RL', -1), ('Door_FR', 1), ('Door_RR', 1)):
                rot(n, z=s * math.radians(58))
            rot('Hatch', math.radians(66))
    if nm == 'dbg_bay':
        only_explode(['Hood', 'Body', 'Glass', 'Headlights', 'Interior'])
    loc, tgt, lens = CAMS[nm]
    studio.camera(loc, tgt, lens, 'Cam_' + nm)
    studio.hide_near(loc)
    studio.render(os.path.join(OUT, f'preview_{nm}.png'))
    print('rendered', nm)
