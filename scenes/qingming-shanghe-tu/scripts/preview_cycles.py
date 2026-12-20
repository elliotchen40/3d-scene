"""Render one still per camera shot with Cycles (one process, low samples)."""
import sys, os, time, bpy
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
argv = sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
res, spp, frames = "640x360", 4, None
for i,a in enumerate(argv):
    if a == "--res": res = argv[i+1]
    if a == "--samples": spp = int(argv[i+1])
    if a == "--frames": frames = [int(x) for x in argv[i+1].split(",")]
w,h = [int(x) for x in res.split("x")]
sc = bpy.context.scene
sc.render.engine = 'CYCLES'; sc.cycles.device='CPU'; sc.cycles.samples=spp
sc.cycles.use_denoising = True; sc.cycles.use_adaptive_sampling=False
try:
    sc.cycles.denoiser='OPENIMAGEDENOISE'; sc.cycles.denoising_prefilter='FAST'
except Exception as e: print(e, flush=True)
sc.cycles.max_bounces=4; sc.cycles.diffuse_bounces=2; sc.cycles.glossy_bounces=2
sc.cycles.transmission_bounces=2; sc.cycles.transparent_max_bounces=4; sc.cycles.volume_bounces=0
sc.cycles.sample_clamp_indirect=3.0; sc.cycles.use_light_tree=True
sc.render.resolution_x, sc.render.resolution_y = w, h
sc.render.image_settings.file_format='JPEG'; sc.render.image_settings.quality=90
sc.use_nodes = True
markers = sorted([m for m in sc.timeline_markers if m.camera], key=lambda m:m.frame)
if frames is None:
    frames=[]
    for i,m in enumerate(markers):
        nxt = markers[i+1].frame if i+1 < len(markers) else sc.frame_end+1
        frames.append((m.frame+nxt-1)//2)
outdir = os.path.join(ROOT,"renders","preview"); os.makedirs(outdir, exist_ok=True)
t0=time.time()
for f in frames:
    cam=None
    for m in markers:
        if m.frame<=f: cam=m.camera
    sc.camera=cam; sc.frame_set(f)
    sc.render.filepath=os.path.join(outdir, f"cy_f{f:04d}.jpg")
    t=time.time(); bpy.ops.render.render(write_still=True)
    print(f"[prevc] f={f} cam={cam.name} {time.time()-t:.1f}s total {time.time()-t0:.0f}s", flush=True)
