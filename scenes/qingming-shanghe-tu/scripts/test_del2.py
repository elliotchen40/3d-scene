import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from lib import util, materials, terrain, bridge, consolidate
util.reset_scene()
mats = materials.build_all()
terrain.build_terrain(); bridge.build_bridge()
bpy.context.view_layer.update()
print("built", len(bpy.data.objects), flush=True)
# simple: delete half the objects then update
objs = [o for o in bpy.data.objects if o.type=='MESH'][:500]
t=time.time()
bpy.data.batch_remove(ids=objs)
print("removed", len(objs), time.time()-t, flush=True)
t=time.time()
bpy.context.view_layer.update()
print("update1 ok", time.time()-t, flush=True)
