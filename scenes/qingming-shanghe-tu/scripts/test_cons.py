import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from lib import util, materials, terrain, bridge, consolidate
util.reset_scene()
mats = materials.build_all()
terrain.build_terrain()
bridge.build_bridge()
bpy.context.view_layer.update()
print("pre-consolidate ok", len(bpy.data.objects), flush=True)
consolidate.consolidate(verbose=True)
print("consolidated; merged objs:", [o.name for o in bpy.data.collections['World_Merged'].objects][:10], flush=True)
for o in bpy.data.collections['World_Merged'].objects:
    r = o.data.validate(verbose=False)
    if r: print("INVALID MESH:", o.name, flush=True)
print("validated", flush=True)
print("excluded?", [(c.name, c.exclude) for c in bpy.context.view_layer.layer_collection.children], flush=True)
# bisect: exclude only Terrain
for c in bpy.context.view_layer.layer_collection.children:
    if c.name in ("Terrain","Bridge","Town","Vegetation"):
        c.exclude = False
bpy.context.view_layer.update()
print("step visible ok", flush=True)
for nm in ("Terrain","Bridge"):
    lc = bpy.context.view_layer.layer_collection.children.get(nm)
    lc.exclude = True
    print("excluded", nm, flush=True)
    bpy.context.view_layer.update()
    print("update ok after excluding", nm, flush=True)
