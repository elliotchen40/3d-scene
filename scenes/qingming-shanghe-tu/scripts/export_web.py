"""Bake the full scene into a compact web GLB for the Three.js realtime viewer.

Run on the built .blend (does NOT modify it):
  blender -b blend/qingming-shanghe-tu.blend -P scripts/export_web.py -- [--out web/qingming-shanghe-tu.glb] [--draco]

What it does
  1. drop lights / cameras / smoke cards (the viewer re-creates sun+sky+smoke in JS)
  2. apply bevel/solidify modifiers, convert Chinese sign FONT objects to meshes
  3. rewrite every procedural material as a flat Principled BSDF (colour = mean of its ramps)
  4. merge all static geometry into one mesh, merge each boat into one mesh parented to its
     root empty, keep the 14 wind-flag cloths separate (animated in JS), keep water + far terrain
  5. export GLB (optionally Draco-compressed)
"""
import bpy
import sys
import os
import time
from mathutils import Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

T0 = time.time()


def log(msg):
    print(f"[webbake {time.time()-T0:6.1f}s] {msg}", flush=True)


GLOW_MATS = {"window_glow", "lantern_glow", "hearth_glow"}
SPECIAL_MATS = {"water", "smoke_mat"}


def avg_material_color(mat):
    """Mean colour of the colour sources in a procedural material."""
    cols = []
    nt = mat.node_tree
    for n in nt.nodes:
        if n.type == 'VALTORGB':
            for e in n.color_ramp.elements:
                c = e.color
                if c[3] > 0.05:
                    cols.append((c[0], c[1], c[2]))
        elif n.type == 'TEX_BRICK':
            for k in ('Color1', 'Color2'):
                c = n.inputs[k].default_value
                cols.append((c[0], c[1], c[2]))
    if cols:
        k = len(cols)
        return (sum(c[0] for c in cols) / k, sum(c[1] for c in cols) / k, sum(c[2] for c in cols) / k)
    bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
    if bsdf is not None:
        c = bsdf.inputs['Base Color'].default_value
        return (c[0], c[1], c[2])
    return (0.5, 0.5, 0.5)


def simplify_materials():
    report = []
    for mat in list(bpy.data.materials):
        if mat.name == 'smoke_mat':
            continue
        nt = mat.node_tree
        if nt is None:
            continue
        bsdf = next((n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED'), None)
        rough = 0.8
        metal = 0.0
        emit_col = (0, 0, 0)
        emit_str = 0.0
        base = None
        if bsdf is not None:
            rough = float(bsdf.inputs['Roughness'].default_value)
            metal = float(bsdf.inputs['Metallic'].default_value)
            if 'Emission Color' in bsdf.inputs:
                ec = bsdf.inputs['Emission Color'].default_value
                emit_col = (ec[0], ec[1], ec[2])
                emit_str = float(bsdf.inputs['Emission Strength'].default_value)
            if not bsdf.inputs['Base Color'].is_linked:
                c = bsdf.inputs['Base Color'].default_value
                base = (c[0], c[1], c[2])
        if mat.name in SPECIAL_MATS:
            if mat.name == 'water':
                col, rough, metal, emit_str = (0.035, 0.045, 0.032), 0.06, 0.0, 0.0
            else:
                continue
        elif mat.name in GLOW_MATS:
            col = base or (0.3, 0.2, 0.1)
            emit_str = min(emit_str, 4.0) if emit_str > 0 else 2.0
        else:
            col = avg_material_color(mat)
            emit_str = 0.0
        # rebuild the tree: Output <- Principled
        for n in list(nt.nodes):
            nt.nodes.remove(n)
        out = nt.nodes.new('ShaderNodeOutputMaterial')
        out.location = (300, 0)
        b = nt.nodes.new('ShaderNodeBsdfPrincipled')
        b.location = (0, 0)
        b.inputs['Base Color'].default_value = (col[0], col[1], col[2], 1.0)
        b.inputs['Roughness'].default_value = max(0.02, min(1.0, rough))
        b.inputs['Metallic'].default_value = max(0.0, min(1.0, metal))
        if emit_str > 0:
            b.inputs['Emission Color'].default_value = (emit_col[0], emit_col[1], emit_col[2], 1.0)
            b.inputs['Emission Strength'].default_value = emit_str
        nt.links.new(b.outputs['BSDF'], out.inputs['Surface'])
        report.append((mat.name, tuple(round(c, 3) for c in col), round(rough, 2), round(metal, 2),
                       round(emit_str, 1), mat.use_backface_culling))
    for r in sorted(report):
        log(f"  mat {r[0]:16s} rgb={r[1]} rough={r[2]} metal={r[3]} emit={r[4]} backface_cull={r[5]}")


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    out = os.path.join(ROOT, "web", "qingming-shanghe-tu.glb")
    if "--out" in argv:
        out = os.path.abspath(argv[argv.index("--out") + 1])
    use_draco = "--draco" in argv
    no_export = "--no-export" in argv

    objs = list(bpy.data.objects)
    log(f"start objects={len(objs)} meshes={sum(1 for o in objs if o.type=='MESH')}")

    # ---- 1. remove lights / cameras / smoke -------------------------------------------
    n_rm = 0
    for o in list(bpy.data.objects):
        if o.type in {'LIGHT', 'CAMERA'} or o.name.startswith(('TGT_', 'CAM_', 'Smoke_')):
            bpy.data.objects.remove(o, do_unlink=True)
            n_rm += 1
    log(f"removed {n_rm} lights/cameras/smoke objects")

    # ---- 2. flags: strip wave modifier (animated in JS) --------------------------------
    flag_objs = [o for o in bpy.data.objects if o.type == 'MESH'
                 and any(m.type == 'WAVE' for m in o.modifiers)]
    for o in flag_objs:
        o.modifiers.clear()
    log(f"flags: {len(flag_objs)} cloth objects")

    # ---- 3. apply modifiers (bevel/solidify) via evaluated meshes ----------------------
    flagset = set(flag_objs)
    dg = bpy.context.evaluated_depsgraph_get()
    todo = [o for o in bpy.data.objects if o.type == 'MESH' and len(o.modifiers) > 0 and o not in flagset]
    baked = []
    for o in todo:
        ev = o.evaluated_get(dg)
        baked.append(bpy.data.meshes.new_from_object(ev))
    for o, me in zip(todo, baked):
        o.modifiers.clear()
        o.data = me
    log(f"applied modifiers on {len(todo)} objects")

    # ---- 4. fonts -> mesh ---------------------------------------------------------------
    fonts = [o for o in bpy.data.objects if o.type == 'FONT']
    if fonts:
        bpy.ops.object.select_all(action='DESELECT')
        for o in fonts:
            o.select_set(True)
        bpy.context.view_layer.objects.active = fonts[0]
        bpy.ops.object.convert(target='MESH')
        log(f"converted {len(fonts)} FONT objects to mesh")

    # ---- 4b. fix face orientation --------------------------------------------------------
    # Many builders (box() in util.py) emit inward-facing faces; Cycles renders both sides so
    # the film was fine, but the WebGL viewer culls back faces -> hollow/inside-out geometry.
    # Closed solids: flip when the signed volume is negative. Open shells: flip by the side
    # they are meant to show (roof tiles up, roof undersides down, shop interior backdrops
    # toward the shop front = parent local +Y). Cloth/leaves/reeds are DoubleSide in the viewer.
    import bmesh
    from mathutils import Vector as _V
    st = {"closed": 0, "roof": 0, "under": 0, "back": 0, "custom": 0}
    leftover = {}

    def _mean_nz(me, R):
        s = 0.0
        tot = 0.0
        for p in me.polygons:
            a = p.area
            s += a * (R @ p.normal).z
            tot += a
        return s / tot if tot > 0 else 0.0

    def _mean_n(me, R):
        v = _V((0.0, 0.0, 0.0))
        tot = 0.0
        for p in me.polygons:
            a = p.area
            v += (R @ p.normal) * a
            tot += a
        return (v / tot) if tot > 0 else v

    for o in bpy.data.objects:
        if o.type != 'MESH':
            continue
        me = o.data
        if len(me.polygons) == 0:
            continue
        mats = [m.name for m in me.materials if m]
        mat = mats[0] if mats else ''
        me.calc_loop_triangles()
        vs = me.vertices
        v6 = 0.0
        for t in me.loop_triangles:
            a = vs[t.vertices[0]].co
            b = vs[t.vertices[1]].co
            c = vs[t.vertices[2]].co
            v6 += a.dot(b.cross(c))
        R = o.matrix_world.to_3x3()
        vol = (v6 / 6.0) * o.matrix_world.determinant()
        bm = bmesh.new()
        bm.from_mesh(me)
        is_open = any(e.is_boundary for e in bm.edges)
        bm.free()
        flip = False
        if not is_open:
            if vol < -1e-5:
                flip = True
                st["closed"] += 1
        else:
            nm = o.name
            if mat == 'roof_tile':
                if _mean_nz(me, R) < 0:
                    flip = True
                    st["roof"] += 1
            elif mat == 'wood_dark' and ('_RU_' in nm or nm.endswith('HipUnder')):
                if _mean_nz(me, R) > 0:
                    flip = True
                    st["under"] += 1
            elif nm.endswith('_InteriorBack'):
                p = o.parent
                front = (p.matrix_world.to_3x3() @ _V((0.0, 1.0, 0.0))) if p else _V((0.0, 1.0, 0.0))
                if _mean_n(me, R).dot(front) < 0:
                    flip = True
                    st["back"] += 1
            if not flip:
                leftover[mat] = leftover.get(mat, 0) + 1
        if flip:
            if me.has_custom_normals:
                att = me.attributes.get('custom_normal')
                if att is not None:
                    me.attributes.remove(att)
                st["custom"] += 1
            me.flip_normals()
            me.update()
    log(f"orientation fix: closed={st['closed']} roof_tile={st['roof']} roof_under={st['under']} "
        f"interior_back={st['back']} custom_normals_cleared={st['custom']}")
    log(f"open meshes left as-is by material: {sorted(leftover.items(), key=lambda kv: -kv[1])}")

    # ---- 5. simplify materials ----------------------------------------------------------
    simplify_materials()
    log("materials simplified")

    # ---- 6. flags: join their text children, un-parent --------------------------------
    for cl in flag_objs:
        kids = [c for c in cl.children_recursive if c.type == 'MESH']
        if kids:
            bpy.ops.object.select_all(action='DESELECT')
            for k in kids:
                k.select_set(True)
            cl.select_set(True)
            bpy.context.view_layer.objects.active = cl
            bpy.ops.object.join()
        mw = cl.matrix_world.copy()
        cl.parent = None
        cl.matrix_world = mw
        cl.name = "FLAG_" + cl.name
    log("flags prepared")

    # ---- 7. boats: join descendants into one mesh under the root empty -----------------
    boat_roots = [o for o in bpy.data.objects if o.type == 'EMPTY' and o.name.startswith('Boat_') and o.parent is None]
    boat_meshes = []
    for root in boat_roots:
        meshes = [d for d in root.children_recursive if d.type == 'MESH']
        if not meshes:
            continue
        bpy.ops.object.select_all(action='DESELECT')
        for m in meshes:
            m.select_set(True)
        bpy.context.view_layer.objects.active = meshes[0]
        bpy.ops.object.join()
        j = bpy.context.view_layer.objects.active
        mw = j.matrix_world.copy()
        j.parent = root
        j.matrix_world = mw
        j.name = root.name + "_Mesh"
        boat_meshes.append(j)
        for d in list(root.children_recursive):
            if d.type == 'EMPTY':
                bpy.data.objects.remove(d, do_unlink=True)
    log(f"boats merged: {len(boat_meshes)} meshes under {len(boat_roots)} roots")

    # ---- 8. detach water / far terrain --------------------------------------------------
    water = bpy.data.objects.get('BianRiver_Water')
    farterr = bpy.data.objects.get('FarTerrain')
    for o in (water, farterr):
        if o is not None and o.parent:
            mw = o.matrix_world.copy()
            o.parent = None
            o.matrix_world = mw

    # ---- 9. merge all remaining static meshes ------------------------------------------
    keep = {o.name for o in boat_meshes} | {o.name for o in flag_objs} | {r.name for r in boat_roots}
    for o in (water, farterr):
        if o is not None:
            keep.add(o.name)
    statics = [o for o in bpy.data.objects if o.type == 'MESH' and o.name not in keep]
    log(f"static meshes to merge: {len(statics)}")
    for o in statics:
        if o.parent:
            mw = o.matrix_world.copy()
            o.parent = None
            o.matrix_world = mw
    acc = statics[0]
    rest = statics[1:]
    CH = 1500
    i = 0
    while i < len(rest):
        chunk = rest[i:i + CH]
        bpy.ops.object.select_all(action='DESELECT')
        acc.select_set(True)
        for o in chunk:
            o.select_set(True)
        bpy.context.view_layer.objects.active = acc
        bpy.ops.object.join()
        acc = bpy.context.view_layer.objects.active
        i += CH
        log(f"  joined {min(i, len(rest))}/{len(rest)}  verts={len(acc.data.vertices)} polys={len(acc.data.polygons)}")
    mw = acc.matrix_world.copy()
    acc.data.transform(mw)
    acc.matrix_world = Matrix.Identity(4)
    acc.name = "StaticWorld"
    acc.data.name = "StaticWorld"

    # ---- 10. drop leftover empties except boat roots ----------------------------------
    keep_empties = {r.name for r in boat_roots}
    for o in list(bpy.data.objects):
        if o.type == 'EMPTY' and o.name not in keep_empties:
            bpy.data.objects.remove(o, do_unlink=True)

    # ---- report ---------------------------------------------------------------------------
    log("--- final objects ---")
    for o in sorted(bpy.data.objects, key=lambda x: x.name):
        if o.type == 'MESH':
            log(f"  MESH {o.name:34s} verts={len(o.data.vertices):7d} polys={len(o.data.polygons):7d} "
                f"mats={len(o.data.materials)} loc=({o.matrix_world.translation.x:.1f},{o.matrix_world.translation.y:.1f},{o.matrix_world.translation.z:.1f})")
        else:
            log(f"  {o.type:4s} {o.name} children={len(o.children)}")
    nv = sum(len(o.data.vertices) for o in bpy.data.objects if o.type == 'MESH')
    np_ = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH')
    log(f"TOTAL verts={nv} polys={np_}")

    if no_export:
        return

    os.makedirs(os.path.dirname(out), exist_ok=True)
    kwargs = dict(
        filepath=out,
        export_format='GLB',
        export_apply=False,
        export_texcoords=False,
        export_normals=True,
        export_tangents=False,
        export_materials='EXPORT',
        export_image_format='NONE',
        export_cameras=False,
        export_lights=False,
        export_animations=False,
        export_skins=False,
        export_morph=False,
        export_yup=True,
        export_attributes=False,
        export_extras=False,
        export_vertex_color='NONE',
        export_draco_mesh_compression_enable=use_draco,
        export_draco_mesh_compression_level=6,
        export_draco_position_quantization=14,
        export_draco_normal_quantization=10,
        export_draco_texcoord_quantization=12,
        export_draco_color_quantization=10,
        export_draco_generic_quantization=12,
    )
    log(f"exporting -> {out} draco={use_draco}")
    bpy.ops.export_scene.gltf(**kwargs)
    sz = os.path.getsize(out)
    log(f"DONE {out} = {sz/1e6:.2f} MB in {time.time()-T0:.1f}s")


if __name__ == "__main__":
    main()
