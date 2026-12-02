import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math
import studio
argv = sys.argv[sys.argv.index('--') + 1:]
blend, outdir = argv[0], argv[1]
views = argv[2].split(',') if len(argv) > 2 else ['f34']
W, H, S = (int(argv[3]), int(argv[4]), int(argv[5])) if len(argv) > 5 else (960, 540, 48)
bpy.ops.wm.open_mainfile(filepath=blend)
studio.setup(W, H, S, bg=(0.30,0.31,0.34))
HIDE={'side':['LeftStrip'],'side_in':['LeftStrip'],'front':['FrontFill'],'f34':[],'rear':['BackStrip'],'top':['Top'],'ex34':[],'exside':['LeftStrip'],'wheel':['LeftStrip'],'wheel34':[]}
cams = {
 'f34': ((3.5, -4.0, 1.25), (0, 0, 0.62), 50),
 'r34': ((-4.2, 5.0, 1.45), (0, 0, 0.62), 50),
 'side': ((9.5, 0.0, 0.75), (0, 0, 0.70), 50),
 'front': ((0.0, -8.5, 0.9), (0, 0, 0.7), 50),
 'top': ((0.0, 0.01, 8.0), (0, 0, 0.5), 60),
 'rear': ((0.0, 8.5, 1.0), (0, 0, 0.7), 50),
 'ex34': ((7.5, -9.0, 4.2), (0, 0.3, 1.0), 40),
 'exside': ((13.0, 0.0, 2.0), (0, 0, 1.2), 40),
 'wheel': ((3.2, -0.4, 0.55), (0.78, 0, 0.33), 60),
 'wheel34': ((2.2, -1.6, 0.8), (0.78, 0, 0.33), 60),
 'f34low': ((3.6, -4.6, 0.55), (0, 0, 0.55), 50),
 'side_in': ((6.5, 0.3, 2.0), (0, 0, 0.8), 60),
}
EXPL = {'Wheel_FL':(1.3,0,0.35),'Wheel_FR':(-1.3,0,0.35),'Wheel_RL':(1.3,0,-0.35),'Wheel_RR':(-1.3,0,-0.35),
 'Door_FL':(1.1,0.6,0.15),'Door_RL':(1.1,0.6,-0.25),'Door_FR':(-1.1,0.6,0.15),'Door_RR':(-1.1,0.6,-0.25),
 'Hood':(0,2.35,0.75),'Hatch':(0,1.95,-1.25),'Body':(0,1.65,0),'Glass':(0,2.0,0),'Headlights':(0,1.6,1.1),'Taillights':(0,1.6,-1.1),
 'Interior':(0,0.62,-0.15),'Engine':(0,0.6,1.5),'Battery':(0.95,0.9,1.4),'Radiator':(0,0.4,2.35),'Exhaust':(-0.95,0.12,-1.3),
 'FuelTank':(0.9,0.28,-1.05),'Suspension':(0,0.04,0)}
from mathutils import Vector
def explode():
    for n,(x,y,z) in EXPL.items():
        o = bpy.data.objects.get(n)
        if o: o.location += Vector((x,-z,y))
for v in views:
    if v.endswith('_x'):
        explode(); v = v[:-2]
    loc, tgt, lens = cams[v]
    for n in ['LeftStrip','FrontFill','BackStrip','Top']:
        bpy.data.objects[n].hide_render = n in HIDE.get(v, [])
    studio.camera(loc, tgt, lens, 'Cam_' + v)
    studio.render(os.path.join(outdir, f'dev_{v}.png'))
