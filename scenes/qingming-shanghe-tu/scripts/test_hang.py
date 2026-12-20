import sys, os, time, faulthandler
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
faulthandler.dump_traceback_later(25, repeat=True)
from lib import util, materials, architecture as A, consolidate
util.reset_scene()
mats = materials.build_all()
coll = util.get_coll("Town")
t=time.time()
e, top = A.build_house("ZhaoTaicheng", 136.8, 21.4, 3.14159, 10.4, 7.8, mats, coll,
                       floor_h=3.3, two_story=True, door_open=0.45, has_sign="赵太丞家",
                       seed=503, plaster_mat=mats["plaster_white"])
print("built", time.time()-t, len(e.children_recursive), flush=True)
bpy.context.view_layer.update()
print("updated", flush=True)
consolidate.consolidate(min_group=2)
print("merged", time.time()-t, flush=True)
