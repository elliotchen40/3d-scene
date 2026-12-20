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
consolidate.consolidate(verbose=False)
ob = bpy.data.objects["TestBox_Merged"] if "TestBox_Merged" in bpy.data.objects else list(bpy.data.objects)[0]
me = ob.data
print("verts", len(me.vertices), "edges", len(me.edges), "polys", len(me.polygons), "loops", len(me.loops), flush=True)
print("mats", [m.name if m else None for m in me.materials], flush=True)
print("uv", [l.name for l in me.uv_layers], "attrs", [a.name for a in me.attributes], flush=True)
print("poly0", tuple(me.polygons[0].vertices), "last", tuple(me.polygons[-1].vertices), "vlast", len(me.vertices)-1, flush=True)
print("validate:", me.validate(verbose=True), flush=True)
print("objs", [(o.name,o.type) for o in bpy.data.objects], flush=True)
