import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh, numpy as np
from mathutils import Vector
from cc_core import *
import cc_body as cb

def clean():
    bpy.ops.wm.read_factory_settings(use_empty=True)
clean()
fs, vr, V, X = cb.build_grid()
print("stations", len(fs), "rows", len(vr))
mask = cb.cells_of(fs, vr, {'BODY'})
Vs, F = cb.mesh_from_cells(X, mask)
part = Part('Body')
# left + mirrored right
fl = part.tris_quads(Vs, F, 'CarPaint')
# fix orientation: check a roof face
f0 = fl[len(fl)//2]
bm = part.bm
bm.normal_update()
top = max(fl, key=lambda f: f.calc_center_median().z)
print("top normal z", top.normal.z)
if top.normal.z < 0:
    bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
# mirror
geom = bm.faces[:]
dup = bmesh.ops.duplicate(bm, geom=geom)
vs = [e for e in dup['geom'] if isinstance(e, bmesh.types.BMVert)]
for v in vs: v.co.x = -v.co.x
bmesh.ops.reverse_faces(bm, faces=[e for e in dup['geom'] if isinstance(e, bmesh.types.BMFace)])
bmesh.ops.remove_doubles(bm, verts=bm.verts[:], dist=1e-4)
obj = part.to_object('Body')
print("tris", sum(len(p.vertices)-2 for p in obj.data.polygons))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.dirname(os.path.abspath(__file__)), '_dev_body.blend'))
