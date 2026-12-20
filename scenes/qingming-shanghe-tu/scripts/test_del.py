import sys, os, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy
from lib import util, materials, terrain, bridge, consolidate, env
util.reset_scene()
mats = materials.build_all()
terrain.build_terrain(); bridge.build_bridge()
bpy.context.view_layer.update()
t=time.time(); consolidate.consolidate(verbose=True); print("consolidated", time.time()-t, flush=True)
t=time.time(); bpy.context.view_layer.update(); print("update ok", time.time()-t, flush=True)
env.setup_world(); env.setup_render(320,180,4); env.setup_compositor()
print("env ok", flush=True)
bpy.context.scene.frame_set(1)
print("frame ok", flush=True)
