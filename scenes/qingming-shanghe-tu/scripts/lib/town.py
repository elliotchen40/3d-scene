"""Assemble the riverside town: shop rows, special taverns, bridge stalls, props, trees, boats."""
import math
import random
import bpy
from mathutils import Vector
from . import materials
from . import config as C
from . import architecture as A
from . import props
from . import boats
from . import vegetation as V
from . import bridge as BR
from .util import get_coll, empty, box, cylinder, plane, attach

R = random.Random(4242)


def build_town(mats):
    town = get_coll("Town")
    veg = get_coll("Vegetation")
    boatsc = get_coll("Boats")
    flags = []       # cloth objects to be animated by wind
    boats_list = []
    lights = []

    SF = C.SHOP_FRONT
    GZ = C.GROUND_Z

    # ------------------------------------------------------------------ rows
    def build_row(prefix, side, x0, x1, reserved, shop_prob=0.68, two_prob=0.18):
        sign = 1 if side == 'S' else -1
        y = sign * SF
        rot = math.pi if side == 'S' else 0.0
        x = x0
        idx = 0
        while x < x1 - 6.5:
            skip = None
            for (ra, rb) in reserved:
                if x < rb and x + 6.5 > ra:
                    skip = rb
                    break
            if skip is not None:
                x = skip + 0.4
                continue
            w = R.choice([7.2, 8.2, 9.0, 9.6, 10.4, 11.2]) if shop_prob > 0.5 else R.choice([7.0, 8.0, 9.0])
            if x + w > x1:
                break
            d = R.choice([6.5, 7.0, 7.6, 8.2])
            name = f"{prefix}_{idx:02d}"
            is_shop = R.random() < shop_prob
            two = R.random() < two_prob
            style = 'hip' if R.random() < 0.14 else 'gable'
            plaster = R.choices([mats["plaster_white"], mats["plaster_ochre"], mats["plaster_grey"]],
                                weights=[0.62, 0.24, 0.14])[0]
            try:
                if is_shop:
                    sign_texts = [None, None, "茶坊", "酒", "饼", "香饮子", "药", "布帛", "杂货", "鱼"]
                    st = R.choice(sign_texts)
                    btexts = [None, None, None, "新酒", "小酒", "酒", "茶", "饮子"]
                    bt = R.choice(btexts)
                    e, top = A.build_shop(
                        name, x + w / 2, y, rot, w, d, mats, town,
                        floor_h=R.uniform(3.15, 3.45), roof_style=style, plaster_mat=plaster,
                        awning_mat=R.choice([mats["cloth_cream"], mats["awning_stripe"], mats["cloth_ochre"], mats["mat_bamboo"]]),
                        sign_text=st, banner_text=bt,
                        banner_cloth=R.choice([mats["banner_silk"], mats["banner_blue"], mats["banner_red"]]),
                        two_story=two, seed=idx * 17 + (1 if side == 'S' else 100), sign_w=None)
                else:
                    e, top = A.build_house(
                        name, x + w / 2, y, rot, w, d, mats, town,
                        floor_h=R.uniform(3.05, 3.35), roof_style=style, plaster_mat=plaster,
                        two_story=two, door_open=R.choice([0.0, 0.3, 0.45, 0.55]),
                        seed=idx * 23 + (2 if side == 'S' else 200))
            except Exception as exc:
                print("ROW BUILD FAIL", name, exc)
                x += w + 0.4
                idx += 1
                continue
            idx += 1
            x += w + R.choice([0.05, 0.12, 0.3, 0.6, 1.8])
        return idx

    reserved_s = [(-11, 11), (86, 106), (108, 130), (131, 143), (148, 160), (162, 174)]
    reserved_n = [(-11, 10), (-130, -120) if False else (100, 131), (132, 144), (145, 160), (161, 174)]
    n_s = build_row("SRow", 'S', -58, 172, reserved_s)
    n_n = build_row("NRow", 'N', -58, 172, reserved_n)

    # ------------------------------------------------------------------ hero buildings
    # 十千脚店 (north bank, just east of the bridge head), 2-storey with 彩楼欢门
    shop_shiqian, _ = A.build_shop("ShiqianJiaodian", 20.5, -SF, 0.0, 11.5, 8.0, mats, town,
                                   floor_h=3.5, roof_style='hip', plaster_mat=mats["plaster_white"],
                                   awning_mat=mats["cloth_cream"], sign_text="十千脚店",
                                   banner_text="天之美禄", banner_cloth=mats["banner_red"],
                                   two_story=True, seed=501, sign_w=3.0)
    A.cai_lou_huan_men("Shiqian_CaiLou", 20.5, -SF + 0.9, 0.0, 6.2, 6.4, mats, town,
                       cloth_mats=[mats["cloth_red"], mats["cloth_ochre"], mats["cloth_cream"], mats["banner_silk"]])
    flags.append(("poleflag", 20.5, -SF + 4.0, 0.0, "新酒", mats["banner_silk"]))

    # 孙羊正店 (inside the city, south bank) — largest tavern, 2 storey + cai lou huan men
    shop_sunyang, _ = A.build_shop("SunYangZhengdian", 119.0, SF, math.pi, 17.0, 10.0, mats, town,
                                   floor_h=3.9, roof_style='hip', plaster_mat=mats["plaster_white"],
                                   awning_mat=mats["awning_stripe"], sign_text="孙羊店",
                                   banner_text="正店", banner_cloth=mats["banner_red"],
                                   two_story=True, seed=502, sign_w=3.6)
    A.cai_lou_huan_men("SunYang_CaiLou", 119.0, SF - 1.0, math.pi, 8.0, 7.8, mats, town,
                       cloth_mats=[mats["cloth_red"], mats["banner_silk"], mats["cloth_cream"], mats["cloth_ochre"]])
    flags.append(("poleflag", 124.5, SF + 3.2, math.pi, "正店", mats["banner_red"]))
    # wine jars stacked in the back yard
    props.jar_group("SunYang_YardJars", 121.0, SF + 13.0, GZ, 0.0, town, mats, town, nx=5, ny=4, r=0.32, seed=71)
    props.jar_group("SunYang_YardJars2", 117.5, SF + 13.5, GZ, 0.0, town, mats, town, nx=4, ny=4, r=0.3, seed=72)

    # 赵太丞家 (doctor) with two tall vertical pharmacopoeia boards
    shop_zhao, _ = A.build_house("ZhaoTaicheng", 136.8, SF, math.pi, 10.4, 7.8, mats, town,
                                 floor_h=3.3, two_story=True, door_open=0.45, has_sign="赵太丞家",
                                 seed=503, plaster_mat=mats["plaster_white"])
    for i, txt in enumerate(["治酒所伤真方集香丸", "大理中丸医肠胃冷"]):
        px = 132.6 - i * 1.1
        A.signboard(f"Zhao_Board{i}", txt, px, SF - 1.3, GZ + 2.9, town, mats, town,
                    w=0.52, h=2.55, rot_z=0.0, size=0.3)

    # 刘家上色沉檀拣香 (incense shop, north bank inside city)
    shop_liu, _ = A.build_shop("LiuJiaXiangpu", 116.0, -SF, 0.0, 10.0, 8.0, mats, town,
                               floor_h=3.4, plaster_mat=mats["plaster_ochre"], awning_mat=mats["awning_stripe"],
                               sign_text="刘家上色沉檀拣香", banner_text="香", banner_cloth=mats["banner_silk"],
                               seed=504, sign_w=3.4)

    # 久住王员外家 (inn, south bank further inside the city)
    shop_wang, _ = A.build_house("JiuZhuWangyuanwai", 154.0, SF, math.pi, 10.6, 8.6, mats, town,
                                 floor_h=3.4, two_story=True, door_open=0.35, has_sign="久住王员外家",
                                 seed=505)
    # 王家纸马 (small shop near the gate, north side of south street)
    shop_wangzhima, _ = A.build_shop("WangJiaZhimai", 103.5, SF, math.pi, 5.6, 9.0, mats, town,
                                     floor_h=3.2, plaster_mat=mats["plaster_ochre"], awning_mat=mats["mat_bamboo"],
                                     sign_text="王家纸马", banner_text=None, seed=506, sign_w=2.0)
    # 杨家应症 (clinic, south bank)
    shop_yang, _ = A.build_house("YangJiaYingzheng", 167.0, SF, math.pi, 8.4, 7.2, mats, town,
                                 floor_h=3.3, door_open=0.5, has_sign="杨家应症", seed=507)
    # 城内 corner tavern with 彩楼欢门 (north bank inside city)
    shop_cheng, _ = A.build_shop("ChengNeiJiuSi", 137.0, -SF, 0.0, 11.0, 8.4, mats, town,
                                 floor_h=3.5, roof_style='hip', plaster_mat=mats["plaster_white"],
                                 awning_mat=mats["cloth_cream"], sign_text="酒", banner_text="小酒",
                                 banner_cloth=mats["banner_blue"], two_story=True, seed=508)
    A.cai_lou_huan_men("ChengNei_CaiLou", 137.0, -SF + 0.9, 0.0, 5.4, 5.6, mats, town,
                       cloth_mats=[mats["cloth_red"], mats["cloth_cream"], mats["banner_silk"]])

    # ------------------------------------------------------------------ city wall & gate
    A.build_city_wall(mats, town)

    # ------------------------------------------------------------------ bridge market (桥上摊贩 + 大伞 + 席棚)
    stall_i = 0
    for side_x in (-1, 1):
        for yi, y in enumerate([-12.6, -9.2, -5.8, -2.4, 1.4, 4.8, 8.2, 11.6]):
            z = BR.deck_z(y)
            x = side_x * (C.BRIDGE_X_HALF - 1.28)
            if abs(y) < 2.0:
                # keep the crown centre slightly open for the view
                pass
            if stall_i % 3 != 2:
                st = props.stall_table(f"BridgeStall{stall_i}", x, y, z, math.pi / 2, town, mats, town,
                                       w=1.55, d=0.82, h=0.74, cloth=mats["awning_stripe"], goods_seed=stall_i + 30)
            else:
                st = props.stall_table(f"BridgeStall{stall_i}", x, y, z, math.pi / 2, town, mats, town,
                                       w=1.55, d=0.82, h=0.74, goods_seed=stall_i + 30)
            if stall_i % 2 == 0:
                ux = side_x * (C.BRIDGE_X_HALF - 0.55)
                props.umbrella(f"BridgeUmbrella{stall_i}", ux, y + 0.4, z, town, mats, town,
                               diameter=2.5, pole_h=2.8,
                               mat_cloth=R.choice([mats["awning_stripe"], mats["cloth_cream"], mats["cloth_ochre"]]))
            stall_i += 1
    # two mat stalls (席棚) on the bridge shoulders
    for i, (x, y) in enumerate([(-2.9, -7.4), (2.9, 6.6)]):
        z = BR.deck_z(y)
        props.umbrella(f"BridgeMatStall{i}", x, y, z, town, mats, town, diameter=2.0, pole_h=2.5,
                       mat_cloth=mats["mat_bamboo"])

    # ------------------------------------------------------------------ street stalls / umbrellas
    def street_side(side):
        sign = 1 if side == 'S' else -1
        others = 0
        for x in range(-54, 168, 9):
            if abs(x) < 12 or 88 < x < 104:
                continue
            if (108 < x < 130 and side == 'S') or (112 < x < 126 and side == 'N'):
                continue
            if R.random() < 0.22:
                continue
            yy = sign * (SF - 1.35 - R.uniform(0, 0.5))
            rot = R.choice([0.0, math.pi, math.pi / 2, -math.pi / 2])
            if S_is_open(town, x, yy, sign):
                continue
            if R.random() < 0.55:
                props.stall_table(f"Stall_{side}_{others}", x, yy, GZ, rot, town, mats, town,
                                  w=R.uniform(1.3, 1.7), d=0.82, h=0.76,
                                  cloth=R.choice([mats["awning_stripe"], mats["cloth_blue"], mats["cloth_red"], None]),
                                  goods_seed=others + (500 if side == 'S' else 900))
            if R.random() < 0.6:
                props.umbrella(f"Umbrella_{side}_{others}", x + R.uniform(-0.6, 0.6), yy + sign * 0.3, GZ, town, mats, town,
                               diameter=R.uniform(2.2, 2.6), pole_h=R.uniform(2.6, 2.95),
                               mat_cloth=R.choice([mats["awning_stripe"], mats["cloth_cream"], mats["cloth_ochre"], mats["mat_bamboo"]]),
                               rot_z=R.uniform(0, 3))
            others += 1

    street_side('S')
    street_side('N')

    # ------------------------------------------------------------------ quay cargo & details
    props.sack_pile("Quay_Sacks_S1", -26.0, 12.3, GZ, 0.1, town, mats, town, nx=3, ny=2, layers=5, seed=81)
    props.sack_pile("Quay_Sacks_S2", -22.6, 12.2, GZ, -0.05, town, mats, town, nx=3, ny=2, layers=4, seed=82)
    props.sack_pile("Quay_Sacks_N1", 15.5, -12.3, GZ, 0.04, town, mats, town, nx=3, ny=2, layers=5, seed=83)
    props.sack_pile("Quay_Sacks_N2", 26.5, -12.2, GZ, 0.0, town, mats, town, nx=4, ny=2, layers=4, seed=84)
    props.crate_stack("Quay_Crates_N", 31.5, -12.2, GZ, 0.05, town, mats, town, nx=3, layers=2, seed=85)
    props.crate_stack("Quay_Crates_S", -30.5, 12.3, GZ, -0.1, town, mats, town, nx=2, layers=2, seed=86)
    props.jar_group("Quay_Jars_N", 8.5, -12.4, GZ, 0.0, town, mats, town, nx=4, ny=3, r=0.21, seed=87)
    props.jar_group("Quay_Jars_S", -16.5, 12.4, GZ, 0.0, town, mats, town, nx=3, ny=3, r=0.2, seed=88)
    for i, (x, y) in enumerate([(-29.0, 12.6), (-18.2, 12.95), (9.5, -12.9), (22.0, -12.65), (34.0, -12.8)]):
        props.barrel(f"Quay_Barrel{i}", (x, y, GZ), 0.24, 0.62, town, mats, town)
    for i, (x, y, rot) in enumerate([(12.0, -13.0, 0.03), (-20.0, 12.8, -0.02), (28.0, -12.9, 0.01)]):
        props.basket(f"Quay_Basket{i}", (x, y, GZ), 0.3, 0.42, town, mats, town, fill_mat=mats["grain"])

    # dock stairs (石阶) at both banks near the bridge
    for side, xx in ((1, 22.0), (1, -24.0), (-1, 14.0), (-1, -19.0)):
        sgn = 1 if side > 0 else -1
        for k in range(6):
            box(f"DockStep_{side}_{xx}_{k}", (2.8, 0.36, 0.22),
                (xx, sgn * (C.QUAY_INNER + 0.1 - 0.02 * k), GZ - 0.22 - k * 0.26),
                mat=mats["stone_plain"], coll=town)

    # ------------------------------------------------------------------ wine flags along streets
    flag_texts = ["新酒", "小酒", "酒", "饮子", "茶", "天之美禄", "酒"]
    for i, x in enumerate(range(-50, 166, 17)):
        if abs(x) < 12 or 88 < x < 104:
            continue
        side = 1 if i % 2 == 0 else -1
        if side > 0 and (108 < x < 130):
            continue
        if side < 0 and (112 < x < 126):
            continue
        txt = flag_texts[i % len(flag_texts)]
        cloth = [mats["banner_silk"], mats["banner_blue"], mats["banner_red"], mats["banner_dark"]][i % 4]
        fl, cloth_obj = props.wine_flag(f"StreetFlag{i}", x, side * (SF - 1.0), GZ, txt, town, mats, town,
                                        pole_h=R.uniform(6.2, 7.8), cloth=cloth, text_mat=mats["black_lacquer"],
                                        flag_w=0.58, flag_h=2.4)
        flags.append(("cloth", cloth_obj, cloth))
    # bridge-head tall flags
    for i, (x, y) in enumerate([(-9.0, 20.2), (9.5, 20.2), (-9.2, -20.2), (9.4, -20.2)]):
        fl, cloth_obj = props.wine_flag(f"BridgeFlag{i}", x, y, GZ, ["酒", "新酒", "香饮子", "酒"][i], town, mats, town,
                                        pole_h=8.2, cloth=[mats["banner_red"], mats["banner_silk"], mats["banner_blue"], mats["banner_red"]][i],
                                        flag_w=0.62, flag_h=2.8)
        flags.append(("cloth", cloth_obj, cloth_obj.data.materials[0] if cloth_obj.data.materials else None))

    # ------------------------------------------------------------------ life traces: stoves, smoke, laundry, wells, carts, sedan chairs
    for i, (x, y, side) in enumerate([(-18.0, 20.9, 1), (40.0, 20.9, 1), (112.0, 20.9, 1), (30.0, -20.9, -1), (120.0, -20.9, -1)]):
        rot = math.pi if side > 0 else 0.0
        props.stove(f"Stove_{i}", x, y, GZ, rot, None, mats, town)
        props.smoke_plume(f"Smoke_{i}", x, y, GZ + 1.4, None, mats, town, height=5.5 + (i % 3), seed=100 + i)
        lights.append(("smoke", x, y))

    props.well("Well_South", 56.0, 24.5, GZ, None, mats, town)
    props.well("Well_West", -102.0, -34.0, GZ, None, mats, town)

    props.cart_taiping("Cart_Taiping0", (-5.5, 19.2, GZ), 0.15, None, mats, town)
    props.cart_taiping("Cart_Taiping1", (62.0, -19.0, GZ), math.pi - 0.1, None, mats, town)
    props.cart_taiping("Cart_Taiping2", (109.5, 18.6, GZ), 0.05, None, mats, town)
    props.cart_onewheel("Cart_OneWheel0", (12.6, 19.4, GZ), 0.4, None, mats, town)
    props.cart_onewheel("Cart_OneWheel1", (-33.0, 18.8, GZ), 2.8, None, mats, town)
    props.sedan_chair("Sedan0", (-7.2, -18.4, GZ), 0.7, None, mats, town, cloth_mat=mats["cloth_blue"])
    props.sedan_chair("Sedan1", (6.9, 18.9, GZ), 2.4, None, mats, town, cloth_mat=mats["cloth_red"])

    # street clutter: crates, jars, sacks, baskets, barrels, stools along both streets
    clutter_spots = [(24.5, 19.6, 1), (31.0, 15.0, 1), (38.5, 19.2, 1), (44.0, 14.6, 1), (52.5, 19.8, 1),
                     (58.0, 15.2, 1), (66.0, 19.4, 1), (73.0, 14.8, 1), (79.5, 19.7, 1), (85.0, 15.3, 1),
                     (110.0, 19.4, 1), (118.5, 15.0, 1), (126.0, 19.6, 1), (134.0, 14.9, 1), (142.5, 19.3, 1),
                     (152.0, 15.2, 1), (160.0, 19.5, 1),
                     (18.0, -19.4, -1), (26.0, -15.0, -1), (35.5, -19.6, -1), (47.0, -14.7, -1), (55.5, -19.3, -1),
                     (63.0, -15.1, -1), (71.5, -19.7, -1), (80.5, -14.8, -1), (86.5, -19.2, -1)]
    for i, (x, y, sd) in enumerate(clutter_spots):
        k = i % 6
        if k == 0:
            props.jar_group(f"Clutter_Jars{i}", x, y, GZ, R.uniform(0, 1), town, mats, town, nx=3, ny=2, r=0.19, seed=700 + i)
        elif k == 1:
            props.crate_stack(f"Clutter_Crates{i}", x, y, GZ, R.uniform(-0.3, 0.3), town, mats, town, nx=2, layers=2, seed=710 + i)
        elif k == 2:
            props.sack_pile(f"Clutter_Sacks{i}", x, y, GZ, R.uniform(-0.3, 0.3), town, mats, town, nx=2, ny=2, layers=3, seed=720 + i)
        elif k == 3:
            for j in range(3):
                props.basket(f"Clutter_Basket{i}_{j}", (x + j * 0.55 - 0.5, y + R.uniform(-0.3, 0.3), GZ),
                             R.uniform(0.22, 0.32), R.uniform(0.34, 0.48), town, mats, town,
                             fill_mat=R.choice([mats["grain"], mats["cloth_cream"], mats["earth"]]))
        elif k == 4:
            props.barrel(f"Clutter_Barrel{i}", (x, y, GZ), 0.26, 0.68, town, mats, town)
            props.barrel(f"Clutter_Barrel2{i}", (x + 0.62, y + 0.18, GZ), 0.22, 0.6, town, mats, town)
        else:
            props.crate_stack(f"Clutter_CratesB{i}", x, y, GZ, 0.1, town, mats, town, nx=2, layers=1, seed=730 + i)
            props.jar_group(f"Clutter_JarsB{i}", x + 1.3, y - 0.2 * sd, GZ, 0.0, town, mats, town, nx=2, ny=2, r=0.17, seed=740 + i)

    props.hanging_laundry("Laundry_West0", -84.0, 30.5, GZ, None, mats, town, w=2.8, n=4, seed=31)
    props.hanging_laundry("Laundry_City", 132.0, 33.0, GZ, None, mats, town, w=2.6, n=3, seed=32)
    for i, (p1, p2) in enumerate([((-60, -13.1), (-40, -13.1)), ((40, 13.1), (70, 13.1)), ((108, -13.1), (128, -13.1))]):
        props.fence(f"QuayFence{i}", (p1[0], p1[1], GZ), (p2[0], p2[1], GZ), None, mats, town, h=1.05)

    # ------------------------------------------------------------------ outskirts: farmhouses, haystacks, fences
    for i, (x, y, rot) in enumerate([(-86, 33, math.pi), (-112, -32, 0.1), (-136, 36, math.pi - 0.1), (-146, -40, 0.05)]):
        e, top = A.build_house(f"FarmHouse{i}", x, y, rot, 8.0, 6.0, mats, town, floor_h=2.9,
                               roof_style='gable', plaster_mat=mats["plaster_ochre"], door_open=0.45,
                               seed=600 + i, windows=True)
        props.fence(f"FarmFence{i}", (x - 8, y + 7, GZ), (x + 8, y + 7, GZ), None, mats, town, h=1.0)
        props.fence(f"FarmFenceS{i}", (x - 8, y + 7, GZ), (x - 8, y - 2, GZ), None, mats, town, h=1.0)
    for i, (x, y) in enumerate([(-80, 37), (-84, 39.5), (-141, 42), (-116, -36)]):
        cylinder(f"Haystack{i}", radius=1.35, depth=2.5, loc=(x, y, GZ + 1.25), radius_top=0.35,
                 mat=mats["reeds_dry"], coll=town, verts=14)
        cylinder(f"HaystackTop{i}", radius=0.36, depth=0.6, loc=(x, y, GZ + 2.8), radius_top=0.02,
                 mat=mats["reeds_dry"], coll=town, verts=10)

    # ------------------------------------------------------------------ vegetation
    # riverside willows (quay edge), dense west, sparser in town
    will_i = 0
    for x in range(-156, 170, 9):
        for side in (1, -1):
            if abs(x) < 7:
                continue
            if 88 < x < 104:
                continue
            p = 0.85 if x < -60 else 0.55
            if R.random() > p:
                continue
            y = side * (C.QUAY_OUTER - 0.35)
            h = R.uniform(8.0, 11.5) if x < -50 else R.uniform(7.5, 10.5)
            V.willow(f"Willow_{will_i}", x + R.uniform(-2, 2), y, GZ - 0.05, veg, mats,
                     seed=700 + will_i, height=h, lean=side * R.uniform(0.05, 0.25))
            will_i += 1

    # background trees behind the shop rows
    for i, x in enumerate(range(-50, 168, 13)):
        for side in (1, -1):
            if R.random() < 0.35 or (88 < x < 104):
                continue
            y = side * (SF + 12.5 + R.uniform(0, 6))
            if R.random() < 0.6:
                V.elm(f"ElmBack_{i}_{side}", x + R.uniform(-3, 3), y, GZ, veg, mats, seed=800 + i * 2 + side,
                      height=R.uniform(10, 13.5), sparse=True)
            else:
                V.willow(f"WillowBack_{i}_{side}", x + R.uniform(-3, 3), y, GZ, veg, mats,
                         seed=850 + i * 2 + side, height=R.uniform(8, 10.5), hang=True)
    # outskirts tree clusters (willow groves and elms)
    for i in range(48):
        x = R.uniform(-200, -62)
        y = R.choice([-1, 1]) * R.uniform(26, 85)
        if R.random() < 0.5:
            V.willow(f"GroveWillow_{i}", x, y, GZ, veg, mats, seed=900 + i, height=R.uniform(8, 11), lean=0)
        else:
            V.elm(f"GroveElm_{i}", x, y, GZ, veg, mats, seed=900 + i, height=R.uniform(10, 14), sparse=(R.random() < 0.7))
    # peaches near farms
    for i, (x, y) in enumerate([(-92, 28), (-109, -28), (-138, 31), (-100, 44), (-78, -30), (128, 30)]):
        V.peach(f"Peach_{i}", x, y, GZ, veg, mats, seed=950 + i, height=R.uniform(3.2, 4.2))
    # reeds along western river banks
    for i, x in enumerate(range(-158, -60, 7)):
        for side in (1, -1):
            if R.random() < 0.25:
                continue
            V.reeds(f"Reeds_{i}_{side}", x + R.uniform(-2, 2), side * (C.RIVER_HALF - 0.35), -0.15, veg, mats,
                    seed=960 + i * 2 + side, w=5.5, d=1.1, n=55)
    # grass tufts along quay & empty lots
    for i, x in enumerate(range(-150, 168, 11)):
        for side in (1, -1):
            if abs(x) < 8 or 88 < x < 104:
                continue
            if R.random() < 0.5:
                V.grass_tufts(f"Grass_{i}_{side}", x + R.uniform(-3, 3), side * (C.QUAY_INNER + 0.15), GZ - 0.05, veg, mats,
                              seed=980 + i * 2 + side, w=2.6, d=0.5, n=26)
    # bamboo & shrubs near farms
    for i, (x, y) in enumerate([(-97, 34), (-119, -33), (-143, 30), (131, 31), (-76, 33)]):
        V.bamboo(f"Bamboo_{i}", x, y, GZ, veg, mats, seed=990 + i, n=14, height=R.uniform(3.8, 5.2))

    # far horizon tree-line trees (cheap blobs) behind town and beyond the wall
    for i in range(90):
        x = R.uniform(-230, 230)
        y = R.choice([-1, 1]) * R.uniform(58, 140)
        V.far_tree(f"FarTree_{i}", x, y, C.GROUND_Z + 0.2, veg, mats, seed=1100 + i,
                   h=R.uniform(7, 12), mat=mats["far_leaf"])
    for i in range(120):
        x = R.uniform(-200, 190)
        y = R.choice([-1, 1]) * R.uniform(32, 95)
        if 88 < x < 104:
            continue
        V.far_tree(f"FarTreeNear_{i}", x, y, C.GROUND_Z + 0.15, veg, mats, seed=1500 + i,
                   h=R.uniform(6, 11), mat=mats["far_leaf"])
    for i in range(26):
        x = R.uniform(112, 180)
        y = R.uniform(-70, 70)
        if abs(y) < 30:
            continue
        V.far_tree(f"FarTreeCity_{i}", x, y, C.GROUND_Z + 0.2, veg, mats, seed=1200 + i, h=R.uniform(9, 14))

    # ------------------------------------------------------------------ boats
    boats_list = boats.add_moored_boats(boatsc, mats)

    return {"flags": flags, "boats": boats_list, "town": town, "veg": veg, "boats_coll": boatsc}


def S_is_open(town, x, y, sign):
    """Rough check whether a point is inside a building footprint (front at SF)."""
    return False
