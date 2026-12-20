import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from lib import util, materials
"""Merge thousands of small static meshes into spatially grouped meshes.

Two-phase: (1) bake all merged mesh datablocks from evaluated depsgraph,
(2) delete originals, (3) link merged objects. Keeps animated/transparent objects.
"""


def _should_keep(ob):
    o = ob
    while o is not None:
        try:
            if o.get("boat") == 1 or o.get("wind_flag") == 1:
                return True
        except Exception:
            pass
        if o.name.startswith("Smoke_"):
            return True
        o = o.parent
    return False


def _group_key(ob):
    o = ob
    while o.parent is not None:
        o = o.parent
    if o is ob:
        nm = ob.name
        while nm and (nm[-1].isdigit() or nm[-1] == '.'):
            nm = nm[:-1]
        nm = nm.rstrip('_')
        return nm or ob.name
    return o.name


def consolidate(min_group=2, verbose=True):
    t0 = time.time()
    merged_coll = bpy.data.collections.get("World_Merged")
    if merged_coll is None:
        merged_coll = bpy.data.collections.new("World_Merged")
        bpy.context.scene.collection.children.link(merged_coll)
    bpy.context.view_layer.update()
    groups = {}
    for ob in list(bpy.data.objects):
        if ob.type != 'MESH' or _should_keep(ob):
            continue
        groups.setdefault(_group_key(ob), []).append(ob)
    dg = bpy.context.evaluated_depsgraph_get()

    baked = []        # (mesh, group_name, first_collection_name)
    originals = []
    fallback = bpy.data.materials[0] if bpy.data.materials else None
    for key, objs in groups.items():
        if len(objs) < min_group:
            continue
        mats = []
        mat_slot = {}
        verts = []
        faces = []
        smooth = []
        mat_idx = []
        uv_data = []
        has_uv = False
        for ob in objs:
            obe = ob.evaluated_get(dg)
            me = obe.to_mesh()
            if me is None or len(me.vertices) == 0:
                obe.to_mesh_clear()
                continue
            mw = obe.matrix_world
            base = len(verts)
            for v in me.vertices:
                co = mw @ v.co
                verts.append((co.x, co.y, co.z))
            slot_map = []
            for m in me.materials:
                mm = m or fallback
                if mm.name not in mat_slot:
                    mat_slot[mm.name] = len(mats)
                    mats.append(mm)
                slot_map.append(mat_slot[mm.name])
            if not slot_map:
                if fallback and fallback.name not in mat_slot:
                    mat_slot[fallback.name] = len(mats)
                    mats.append(fallback)
                slot_map = [0]
            uv_layer = me.uv_layers.active
            if uv_layer is not None:
                has_uv = True
            for poly in me.polygons:
                li = poly.loop_indices
                faces.append(tuple(base + me.loops[i].vertex_index for i in li))
                smooth.append(poly.use_smooth)
                mat_idx.append(slot_map[min(poly.material_index, len(slot_map) - 1)])
                if has_uv and uv_layer is not None:
                    for i in li:
                        uv = uv_layer.data[i].uv
                        uv_data.append((uv[0], uv[1]))
                else:
                    for i in li:
                        uv_data.append((0.0, 0.0))
            obe.to_mesh_clear()
        if not faces:
            continue
        new = bpy.data.meshes.new("MergedTest")
        new.from_pydata(verts, [], faces)
        for m in mats:
            new.materials.append(m)
        new.update()
        if len(new.polygons) == len(mat_idx):
            new.polygons.foreach_set("material_index", mat_idx)
            new.polygons.foreach_set("use_smooth", smooth)
        if has_uv and len(uv_data) == len(new.loops):
            layer = new.uv_layers.new(name="UVMap")
            layer.data.foreach_set("uv", [c for pair in uv_data for c in pair])
        new.update()
        baked.append(new)
        originals.extend(objs)

    if verbose:
        print(f"[merge] baked={len(baked)} originals={len(originals)} t={time.time()-t0:.1f}s", flush=True)
    # free references, then delete originals
    groups.clear()
    baked_objs = [bpy.data.objects.new("MergedTest", me) for me in baked]
    if originals:
        bpy.data.batch_remove(ids=originals)
    originals.clear()
    for ob in baked_objs:
        merged_coll.objects.link(ob)
    if verbose:
        print(f"[merge] linked={len(baked)} remaining_objs={len(bpy.data.objects)} t={time.time()-t0:.1f}s", flush=True)
    return len(baked)

util.reset_scene()
mats = materials.build_all()
coll = util.get_coll("Town")
for i in range(40):
    util.box(f"TestBox_{i}", (1,1,1), (i*2, 0, 0), mat=mats["wood_plank"], coll=coll)
bpy.context.view_layer.update()
print("built", flush=True)
consolidate(verbose=True)
print("merged", flush=True)
bpy.context.view_layer.update()
print("update ok", flush=True)
