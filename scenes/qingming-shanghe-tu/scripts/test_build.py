import sys, os, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'lib'))
sys.path.insert(0, os.path.dirname(__file__))
import bpy
from lib import util, materials, terrain, bridge, architecture, props, boats, vegetation
t0=time.time()
util.reset_scene()
mats = materials.build_all()
print("MATS", len(mats), time.time()-t0)
terrain.build_terrain()
print("TERRAIN", time.time()-t0)
bridge.build_bridge()
print("BRIDGE", time.time()-t0)
bpy.ops.wm.save_as_mainfile(filepath="/tmp/test_partial.blend")
print("SAVED", time.time()-t0)
