import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, math
import cc_wheel as cw
from cc_core import *
bpy.ops.wm.read_factory_settings(use_empty=True)
em = make_empty('Wheel', (0.78, 0, 0.3287))
for fn, nm in ((cw.build_tire,'Tire'),(cw.build_rim,'Rim'),(cw.build_disc,'BrakeDisc'),(cw.build_caliper,'Caliper')):
    p = fn(); o = p.to_object(nm, parent=em, angle=0.7)
    print(nm, len(o.data.polygons), sum(len(q.vertices)-2 for q in o.data.polygons))
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.dirname(os.path.abspath(__file__)), '_dev_wheel.blend'))
