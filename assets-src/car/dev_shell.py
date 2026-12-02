import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh, numpy as np
from mathutils import Vector
import importlib
import cc_core, cc_shell as sh, cc_body as cb
from cc_core import *
bpy.ops.wm.read_factory_settings(use_empty=True)
body, grid = sh.build_body()
bo = body.to_object('Body', angle=0.6)
hood, ho = sh.build_hood()
hood.to_object('Hood', origin=tuple(ho))
for key, nm, mir in (('door_f','Door_FL',False),('door_r','Door_RL',False)):
    d, hinge, info = sh.build_door(key)
    dm = sh.mirrored_copy(d)
    d.to_object(nm, origin=tuple(hinge))
    h2 = hinge.copy(); h2[0] = -h2[0]
    dm.to_object(nm.replace('L','R',1) if False else nm[:-1]+'R', origin=tuple(h2))
hatch, hh = sh.build_hatch()
hatch.to_object('Hatch', origin=tuple(hh))
g = sh.build_fixed_glass()
g.to_object('Glass')
n=0
for o in bpy.data.objects:
    n += sum(len(p.vertices)-2 for p in o.data.polygons)
    print(o.name, len(o.data.polygons))
print("TOTAL TRIS", n)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.dirname(os.path.abspath(__file__)), '_dev_shell.blend'))
