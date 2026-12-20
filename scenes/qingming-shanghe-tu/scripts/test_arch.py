import sys, os, time, traceback
sys.path.insert(0, os.path.dirname(__file__))
import bpy
from lib import util, materials, terrain, architecture as A, props, vegetation
util.reset_scene()
mats = materials.build_all()
coll = util.get_coll("Test")
for nm, fn in [
  ("shop", lambda: A.build_shop("T_Shop", 0, 0, 0, 9, 7.5, mats, coll, sign_text="十千脚店", banner_text="新酒", awning_mat=mats["cloth_cream"])),
  ("shop2", lambda: A.build_shop("T_Shop2", 14, 0, 0, 8, 7, mats, coll, two_story=True, roof_style='hip', sign_text="孙羊店", banner_text="正店", banner_cloth=mats["banner_red"], awning_mat=mats["awning_stripe"])),
  ("house", lambda: A.build_house("T_House", 28, 0, 0, 9, 7, mats, coll, two_story=True, has_sign="赵太丞家")),
  ("cai", lambda: A.cai_lou_huan_men("T_Cai", 40, 0, 0, 5.0, 6.2, mats, coll)),
  ("wall", lambda: A.build_city_wall(mats, coll)),
]:
    t=time.time()
    try:
        fn()
        print("OK", nm, round(time.time()-t,2))
    except Exception as e:
        print("FAIL", nm, e)
        traceback.print_exc()
print("OBJECTS", len(bpy.data.objects))
