"""Render stills or frame ranges from the saved .blend.

Examples:
  blender -b blend/qingming-shanghe-tu.blend -P scripts/render.py -- --frame 520 --shot Shot03_OverBridge --res 960x540 --samples 8 --out renders/preview/shot3.png
  blender -b blend/qingming-shanghe-tu.blend -P scripts/render.py -- --shot Shot05_StreetDolly --start 864 --end 1080 --res 1920x1080 --samples 12 --out "renders/frames/shot05/f_####.png" --resume
"""
import sys
import os
import time
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def parse():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    opts = {
        "shot": None, "frame": None, "start": None, "end": None, "step": 1,
        "res": "1920x1080", "samples": 16, "out": None, "resume": False,
        "rays": False, "jpeg": False, "fstop": None, "exposure": None, "percent": 100,
    }
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--resume":
            opts["resume"] = True
            i += 1
        elif a == "--rays":
            opts["rays"] = True
            i += 1
        elif a == "--jpeg":
            opts["jpeg"] = True
            i += 1
        elif a.startswith("--"):
            key = a[2:]
            val = argv[i + 1]
            i += 2
            if key in ("frame", "start", "end", "step", "samples", "percent"):
                opts[key] = int(val)
            elif key == "res":
                opts[key] = val
            else:
                opts[key] = val
        else:
            i += 1
    return opts


def main():
    o = parse()
    scene = bpy.context.scene
    w, h = [int(x) for x in o["res"].split("x")]
    scene.render.resolution_x = w
    scene.render.resolution_y = h
    scene.render.resolution_percentage = o["percent"]
    scene.eevee.taa_render_samples = o["samples"]
    scene.eevee.use_raytracing = o["rays"]
    if o["exposure"] is not None:
        scene.view_settings.exposure = float(o["exposure"])
    if o["jpeg"] or (o["out"] and o["out"].lower().endswith((".jpg", ".jpeg"))):
        scene.render.image_settings.file_format = 'JPEG'
        scene.render.image_settings.quality = 92
    else:
        scene.render.image_settings.file_format = 'PNG'
        scene.render.image_settings.color_mode = 'RGB'
        scene.render.image_settings.compression = 30

    if o["shot"]:
        cam = bpy.data.objects.get("CAM_" + o["shot"]) or bpy.data.objects.get(o["shot"])
        if cam is None:
            raise SystemExit("camera not found for shot " + o["shot"])
        scene.camera = cam
        if o["fstop"] is not None and cam.data.dof.use_dof:
            cam.data.dof.aperture_fstop = float(o["fstop"])
    elif o["frame"] is not None:
        # pick camera bound by timeline marker
        f = o["frame"]
        best = None
        for m in scene.timeline_markers:
            if m.camera and m.frame <= f:
                if best is None or m.frame > best.frame:
                    best = m
        if best:
            scene.camera = best.camera

    t0 = time.time()
    if o["frame"] is not None and o["start"] is None:
        scene.frame_set(o["frame"])
        out = o["out"]
        if not os.path.isabs(out):
            out = os.path.join(ROOT, out)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        scene.render.filepath = out
        bpy.ops.render.render(write_still=True)
        print(f"[render] single frame {o['frame']} -> {out} in {time.time()-t0:.1f}s")
        return

    start = o["start"] or 1
    end = o["end"] or scene.frame_end
    step = o["step"] or 1
    out = o["out"] or "renders/frames/f_####.png"
    if not os.path.isabs(out):
        out = os.path.join(ROOT, out)
    os.makedirs(os.path.dirname(out), exist_ok=True)
    done = 0
    for f in range(start, end + 1, step):
        path = out.replace("####", f"{f:04d}")
        if o["resume"] and os.path.exists(path) and os.path.getsize(path) > 1000:
            continue
        scene.frame_set(f)
        scene.render.filepath = path
        tf = time.time()
        bpy.ops.render.render(write_still=True)
        done += 1
        print(f"[render] frame {f}/{end} took {time.time()-tf:.1f}s (total {time.time()-t0:.1f}s)", flush=True)
    print(f"[render] done {done} frames in {time.time()-t0:.1f}s")


if __name__ == "__main__":
    main()
