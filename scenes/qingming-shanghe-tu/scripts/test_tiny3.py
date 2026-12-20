import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from lib import util, materials, consolidate
util.reset_scene()
mats = materials.build_all()
coll = util.get_coll("Town")
for i in range(40):
    util.box(f"TestBox_{i}", (1,1,1), (i*2, 0, 0), mat=mats["wood_plank"], coll=coll)
bpy.context.view_layer.update()
print("built", flush=True)
n = consolidate.consolidate(verbose=True)
print("merged; objs:", [(o.name, o.type, len(o.data.polygons) if o.type=='MESH' else 0) for o in bpy.data.objects][:5], "count", len(bpy.data.objects), flush=True)
print("new coll objs:", [o.name for o in bpy.data.collections['World_Merged'].objects], flush=True)
bpy.context.view_layer.update()
print("update ok", flush=True)
