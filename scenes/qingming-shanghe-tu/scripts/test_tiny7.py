import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from lib import util, materials, consolidate

def run(mode):
    util.reset_scene()
    mats = materials.build_all()
    coll = util.get_coll("Town")
    for i in range(40):
        util.box(f"TestBox_{i}", (1,1,1), (i*2, 0, 0), mat=mats["wood_plank"], coll=coll)
    bpy.context.view_layer.update()
    mc = bpy.data.collections.new("World_Merged")
    bpy.context.scene.collection.children.link(mc)
    dg = bpy.context.evaluated_depsgraph_get()
    verts=[]; faces=[]; smooth=[]; mat_idx=[]
    for ob in list(coll.objects):
        obe = ob.evaluated_get(dg); me = obe.to_mesh(); mw = obe.matrix_world
        base=len(verts)
        for v in me.vertices:
            c = mw @ v.co; verts.append((c.x,c.y,c.z))
        for p in me.polygons:
            faces.append(tuple(base+me.loops[i].vertex_index for i in p.loop_indices))
            smooth.append(p.use_smooth); mat_idx.append(0)
        obe.to_mesh_clear()
    new = bpy.data.meshes.new("MergedTest")
    new.from_pydata(verts, [], faces)
    new.materials.append(mats["wood_plank"])
    new.update()
    if "mat" in mode: new.polygons.foreach_set("material_index", mat_idx)
    if "smooth" in mode: new.polygons.foreach_set("use_smooth", smooth)
    new.update()
    nob = bpy.data.objects.new("MergedTest", new)
    originals = list(coll.objects)
    if "batchrm" in mode:
        bpy.data.batch_remove(ids=originals)
        mc.objects.link(nob)
    print("mode", mode, "linked; update...", flush=True)
    try:
        bpy.context.view_layer.update()
        print("mode", mode, "UPDATE OK", flush=True)
    except Exception as e:
        print("mode err", e)

mode = sys.argv[sys.argv.index("--")+1:] 
run(mode)
