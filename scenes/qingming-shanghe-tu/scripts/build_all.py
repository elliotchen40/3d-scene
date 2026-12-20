"""Build the full Qingming Shanghe Tu scene and save the .blend.

Usage:  blender -b --factory-startup -P scripts/build_all.py -- [--samples 16] [--no-save]
"""
import sys
import os
import time
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if HERE not in sys.path:
    sys.path.insert(0, HERE)

from lib import util, materials, terrain, bridge, town, env, cinema, consolidate  # noqa: E402


def main():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    samples = 16
    if "--samples" in argv:
        samples = int(argv[argv.index("--samples") + 1])
    t0 = time.time()
    util.reset_scene()
    scene = bpy.context.scene
    scene.unit_settings.system = 'METRIC'

    mats = materials.build_all()
    print(f"[build] materials {time.time()-t0:.1f}s", flush=True)
    terrain.build_terrain()
    print(f"[build] terrain {time.time()-t0:.1f}s", flush=True)
    bridge.build_bridge()
    print(f"[build] bridge {time.time()-t0:.1f}s", flush=True)
    print(f"[build] starting town...", flush=True)
    data = town.build_town(mats)
    print(f"[build] town {time.time()-t0:.1f}s, objects={len(bpy.data.objects)}", flush=True)
    if "--no-merge" not in argv:
        bpy.context.view_layer.update()
        consolidate.consolidate(min_group=2)
        print(f"[build] consolidated {time.time()-t0:.1f}s, objects={len(bpy.data.objects)}", flush=True)

    sun, world = env.setup_world()
    env.setup_render(res_x=1920, res_y=1080, samples=samples)
    env.setup_compositor()
    print(f"[build] env {time.time()-t0:.1f}s", flush=True)

    cams = cinema.build_cameras(scene)
    scene.frame_start = 1
    scene.frame_end = cinema.TOTAL_FRAMES
    scene.render.fps = cinema.FPS
    scene.frame_set(1)
    print(f"[build] cameras {time.time()-t0:.1f}s", flush=True)

    cinema.animate_water(mats)
    cloths = [f[1] for f in data["flags"] if f[0] == "cloth"]
    cinema.animate_flags(cloths)
    cinema.animate_boats(data["boats"])
    smoke = [o for o in bpy.data.objects if o.type == 'EMPTY' and o.name.startswith("Smoke_")]
    cinema.animate_smoke(smoke)
    print(f"[build] animation {time.time()-t0:.1f}s, cloths={len(cloths)}, smoke={len(smoke)}", flush=True)

    # pack stats
    for o in bpy.data.objects:
        if o.type == 'LIGHT' and o.name != 'Sun':
            o.data.use_shadow = False
    n_mesh = sum(1 for o in bpy.data.objects if o.type == 'MESH')
    n_tris = sum(len(o.data.polygons) for o in bpy.data.objects if o.type == 'MESH')
    print(f"[build] meshes={n_mesh} polys={n_tris} lights={sum(1 for o in bpy.data.objects if o.type=='LIGHT')}", flush=True)

    if "--no-save" not in argv:
        out = os.path.join(ROOT, "blend", "qingming-shanghe-tu.blend")
        os.makedirs(os.path.dirname(out), exist_ok=True)
        bpy.ops.wm.save_as_mainfile(filepath=out)
        print(f"[build] saved {out} in {time.time()-t0:.1f}s", flush=True)


if __name__ == "__main__":
    main()
