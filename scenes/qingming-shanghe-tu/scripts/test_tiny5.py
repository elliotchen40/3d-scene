import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from lib import util, materials
util.reset_scene()
mats = materials.build_all()
coll = util.get_coll("Town")
for i in range(40):
    util.box(f"TestBox_{i}", (1,1,1), (i*2, 0, 0), mat=mats["wood_plank"], coll=coll)
bpy.context.view_layer.update()
mc = bpy.data.collections.new("World_Merged")
bpy.context.scene.collection.children.link(mc)
new = bpy.data.meshes.new("MergedTest")
verts=[(i,0,0) for i in range(4)]; faces=[(0,1,2,3)]
new.from_pydata(verts, [], faces); new.update()
ob = bpy.data.objects.new("MergedTest", new)
originals = list(coll.objects)
bpy.data.batch_remove(ids=originals)
mc.objects.link(ob)
print("batch removed then linked; update...", flush=True)
bpy.context.view_layer.update()
print("update ok", flush=True)
