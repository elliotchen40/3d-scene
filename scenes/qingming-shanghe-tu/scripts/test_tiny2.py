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
dg = bpy.context.evaluated_depsgraph_get()
verts=[]; faces=[]; smooth=[]; mat_idx=[]; uv=[]
for ob in list(coll.objects):
    me = ob.evaluated_get(dg).to_mesh()
    mw = ob.matrix_world
    base=len(verts)
    for v in me.vertices:
        c = mw @ v.co; verts.append((c.x,c.y,c.z))
    for p in me.polygons:
        faces.append(tuple(base+me.loops[i].vertex_index for i in p.loop_indices))
        smooth.append(p.use_smooth); mat_idx.append(0)
        for i in p.loop_indices:
            uv.append((0.0,0.0))
print("collected", len(verts), len(faces), flush=True)
new = bpy.data.meshes.new("MergedTest")
new.from_pydata(verts, [], faces)
print("from_pydata ok", len(new.polygons), len(new.loops), flush=True)
new.update()
print("update mesh ok", flush=True)
mode = sys.argv[sys.argv.index("--")+1] if "--" in sys.argv else "full"
if mode in ("mat","full"):
    new.materials.append(mats["wood_plank"])
    new.polygons.foreach_set("material_index", mat_idx)
    print("mat set ok", flush=True)
if mode in ("smooth","full"):
    new.polygons.foreach_set("use_smooth", smooth)
    print("smooth set ok", flush=True)
if mode in ("uv","full"):
    layer = new.uv_layers.new(name="UVMap")
    layer.data.foreach_set("uv", [c for u in uv for c in u])
    print("uv set ok", flush=True)
new.update()
ob = bpy.data.objects.new("MergedTest", new)
coll.objects.link(ob)
for o in list(coll.objects):
    if o is not ob:
        bpy.data.objects.remove(o, do_unlink=True)
print("linked+removed", flush=True)
bpy.context.view_layer.update()
print("update ok", flush=True)
