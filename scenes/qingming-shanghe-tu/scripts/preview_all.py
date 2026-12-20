"""Render one preview still per shot in a single Blender session."""
import sys
import os
import time
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
res = (960, 540)
samples = 8
frames = None
for i, a in enumerate(argv):
    if a == "--res":
        res = tuple(int(x) for x in argv[i + 1].split("x"))
    if a == "--samples":
        samples = int(argv[i + 1])
    if a == "--frames":
        frames = [int(x) for x in argv[i + 1].split(",")]

scene = bpy.context.scene
scene.render.resolution_x, scene.render.resolution_y = res
scene.render.resolution_percentage = 100
scene.eevee.taa_render_samples = samples
scene.render.image_settings.file_format = 'JPEG'
scene.render.image_settings.quality = 90
markers = sorted([m for m in scene.timeline_markers if m.camera], key=lambda m: m.frame)
outdir = os.path.join(ROOT, "renders", "preview")
os.makedirs(outdir, exist_ok=True)
t0 = time.time()
if frames is None:
    frames = []
    for i, m in enumerate(markers):
        nxt = markers[i + 1].frame if i + 1 < len(markers) else scene.frame_end + 1
        frames.append((m.frame + nxt - 1) // 2)
elif isinstance(frames[0], int):
    pass
for f in frames:
    cam = None
    for m in markers:
        if m.frame <= f:
            cam = m.camera
    scene.camera = cam
    scene.frame_set(f)
    path = os.path.join(outdir, f"shot_f{f:04d}.jpg")
    scene.render.filepath = path
    tf = time.time()
    bpy.ops.render.render(write_still=True)
    print(f"[preview] f={f} cam={cam.name} took {time.time()-tf:.1f}s total {time.time()-t0:.1f}s", flush=True)
