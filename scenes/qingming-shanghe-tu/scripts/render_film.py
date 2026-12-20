"""Render the 60 s film frame range with Cycles (CPU) + OpenImageDenoise.

Usage (single process, amortises kernel/BVH warm-up over all frames):
  blender -b blend/qingming-shanghe-tu.blend -P scripts/render_film.py -- \
      --start 1 --end 1440 --res 1280x720 --samples 2 --out "renders/film/f_####.png" --resume
"""
import sys
import os
import time
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def parse():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    o = {"start": 1, "end": 1440, "step": 1, "res": "1280x720", "samples": 2,
         "out": "renders/film/f_####.png", "resume": False, "denoise": True,
         "bounces": 3, "fmt": None}
    i = 0
    while i < len(argv):
        a = argv[i]
        if a == "--resume":
            o["resume"] = True
            i += 1
        elif a == "--no-denoise":
            o["denoise"] = False
            i += 1
        elif a.startswith("--"):
            k, v = a[2:], argv[i + 1]
            i += 2
            if k in ("start", "end", "step", "samples", "bounces"):
                o[k] = int(v)
            else:
                o[k] = v
        else:
            i += 1
    return o


def main():
    o = parse()
    scene = bpy.context.scene
    w, h = [int(x) for x in o["res"].split("x")]
    r = scene.render
    r.engine = 'CYCLES'
    r.resolution_x, r.resolution_y = w, h
    r.resolution_percentage = 100
    r.fps = 24
    cy = scene.cycles
    cy.device = 'CPU'
    cy.samples = o["samples"]
    cy.use_adaptive_sampling = False
    cy.use_denoising = o["denoise"]
    try:
        cy.denoiser = 'OPENIMAGEDENOISE'
        cy.denoising_input_passes = 'RGB_ALBEDO_NORMAL'
        cy.denoising_prefilter = 'FAST'
    except Exception as e:
        print("[film] denoise cfg:", e, flush=True)
    cy.max_bounces = o["bounces"]
    cy.diffuse_bounces = 1
    cy.glossy_bounces = 1
    cy.transmission_bounces = 1
    cy.transparent_max_bounces = 4
    cy.volume_bounces = 0
    cy.caustics_reflective = False
    cy.caustics_refractive = False
    cy.sample_clamp_indirect = 3.0
    cy.use_light_tree = True
    cy.pixel_filter_type = 'BLACKMAN_HARRIS'
    cy.filter_width = 1.5
    r.use_motion_blur = False
    r.use_persistent_data = True
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGB'
    r.image_settings.compression = 20
    scene.view_settings.view_transform = 'AgX'
    try:
        scene.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        pass

    markers = sorted([m for m in scene.timeline_markers if m.camera], key=lambda m: m.frame)

    def cam_for(f):
        c = None
        for m in markers:
            if m.frame <= f:
                c = m.camera
        return c

    # displacement/DOF: keep camera DOF settings authored in the .blend
    out = o["out"]
    if not os.path.isabs(out):
        out = os.path.join(ROOT, out)
    os.makedirs(os.path.dirname(out), exist_ok=True)

    # compositor is authored in the blend (haze + bloom + vignette)
    scene.use_nodes = True

    t0 = time.time()
    done = 0
    for f in range(o["start"], o["end"] + 1, o["step"]):
        path = out.replace("####", f"{f:04d}")
        if o["resume"] and os.path.exists(path) and os.path.getsize(path) > 5000:
            continue
        cam = cam_for(f)
        if cam:
            scene.camera = cam
        scene.frame_set(f)
        r.filepath = path
        tf = time.time()
        bpy.ops.render.render(write_still=True)
        done += 1
        print(f"[film] frame {f}/{o['end']} cam={cam.name if cam else None} {time.time()-tf:.1f}s total={(time.time()-t0)/3600:.2f}h", flush=True)
    print(f"[film] finished {done} frames in {(time.time()-t0)/3600:.2f}h", flush=True)


if __name__ == "__main__":
    main()
