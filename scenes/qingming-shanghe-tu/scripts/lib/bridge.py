"""Rainbow Bridge (虹桥) — woven timber arch bridge over the Bian river."""
import math
import random
import bpy
from mathutils import Vector
from . import materials
from .util import (get_coll, make_mesh, box, cylinder, cyl_between, loft, grid_surface, plane)
from . import config as C

R = random.Random(101)
W = C.BRIDGE_X_HALF * 2      # 9.2 m wide deck
YH = C.BRIDGE_Y_HALF         # 22.6
BASE = C.GROUND_Z
CROWN = C.BRIDGE_CROWN


def deck_z(y):
    t = max(-1.0, min(1.0, y / YH))
    return BASE + (CROWN - BASE) * math.cos(math.pi * t / 2.0) ** 2


def build_bridge():
    coll = get_coll("Bridge")
    mats = materials.MATS
    wood_arch = mats["wood_cinnabar"]
    wood_deck = mats["wood_plank"]
    wood_rail = mats["wood_red"]
    wood_red = mats["wood_red"]
    wood_beam = mats["wood_beam"]
    wood_sign = mats["wood_sign"]

    # ---------------- deck -------------------------------------------------
    ny = 96
    nx = 8
    top = []
    bot = []
    for j in range(ny + 1):
        y = -YH + 2 * YH * j / ny
        z = deck_z(y)
        for i in range(nx + 1):
            x = -W / 2 + W * i / nx
            top.append((x, y, z))
            bot.append((x, y, z - 0.14))
    def quad(a, b, c, d):
        return (a, b, c, d)
    faces = []
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            faces.append((a, a + 1, a + nx + 2, a + nx + 1))
    n_top = len(top)
    allv = top + bot
    # bottom faces (reverse)
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            faces.append((n_top + a, n_top + a + nx + 1, n_top + a + nx + 2, n_top + a + 1))
    # side skirts
    for j in range(ny):
        a = j * (nx + 1)
        b = (j + 1) * (nx + 1)
        faces.append((a, b, n_top + b, n_top + a))                     # x = -W/2
        a2 = a + nx
        b2 = b + nx
        faces.append((a2, n_top + a2, n_top + b2, b2))                 # x = +W/2
    # end caps
    for i in range(nx):
        faces.append((i, n_top + i, n_top + i + 1, i + 1))
        b0 = ny * (nx + 1) + i
        faces.append((b0, b0 + 1, n_top + b0 + 1, n_top + b0))
    deck = make_mesh("BridgeDeck", allv, faces, coll=coll, mat=wood_deck, smooth=False)

    # individual plank seams (thin dark grooves every ~4 planks) and cross beams under deck
    for k in range(-18, 19):
        y = k * 1.2
        z = deck_z(y)
        box(f"BridgeUnderBeam_{k}", (W + 0.5, 0.22, 0.26), (0, y, z - 0.4), mat=wood_arch, coll=coll)
    for i, x in enumerate([-4.2, -2.6, -1.0, 0.6, 2.2, 3.8]):
        pts = []
        for j in range(11):
            y = -YH + 2 * YH * j / 10
            pts.append((x, y, deck_z(y) - 0.3))
        for j in range(len(pts) - 1):
            cyl_between(f"DeckStringer_{i}_{j}", pts[j], pts[j + 1], 0.13, mat=wood_arch, coll=coll, verts=8)

    # ---------------- woven timber arch -----------------------------------
    # Two interleaved polygonal rib systems (贯木拱): 5-noded and 6-noded logs.
    ribs_x = [-3.9, -2.6, -1.3, 0.0, 1.3, 2.6, 3.9]
    sysA = [(-12.4, 0.85), (-6.1, 3.85), (0.0, 5.15), (6.1, 3.85), (12.4, 0.85)]
    sysB = [(-12.4, 1.15), (-8.2, 3.05), (-4.0, 4.45), (0.0, 4.75), (4.0, 4.45), (8.2, 3.05), (12.4, 1.15)]
    for ri, x in enumerate(ribs_x):
        for si, sys_ in enumerate((sysA, sysB)):
            for k in range(len(sys_) - 1):
                y1, z1 = sys_[k]
                y2, z2 = sys_[k + 1]
                r = 0.19 if si == 0 else 0.165
                cyl_between(f"ArchRib_{ri}_{si}_{k}", (x, y1, z1), (x, y2, z2), r,
                            mat=wood_arch, coll=coll, verts=10)
                # iron band at joints
                p = Vector((x, y1, z1))
                d = (Vector((x, y2, z2)) - p).normalized()
                cylinder(f"ArchBand_{ri}_{si}_{k}", radius=r + 0.03, depth=0.14,
                         loc=tuple(p + d * 0.35), rot=d.to_track_quat('Z', 'Y').to_euler(),
                         mat=mats["iron_dark"], coll=coll, verts=10)
    # transverse logs (横木) locking the ribs, protruding beyond deck edges
    for k in range(-13, 14):
        y = k * 1.05
        # envelope height of arch at this y (above the ribs)
        a = min((p[1] for p in sysA), key=lambda v: abs(v - y))
        def interp(sys_, y):
            for i in range(len(sys_) - 1):
                y1, z1 = sys_[i]
                y2, z2 = sys_[i + 1]
                if y1 <= y <= y2:
                    return z1 + (z2 - z1) * (y - y1) / (y2 - y1)
            return sys_[0][1]
        z = max(interp(sysA, y), interp(sysB, y)) + 0.16
        if z < deck_z(y) - 0.35:
            z = deck_z(y) - 0.35
        tilt = (deck_z(y + 0.5) - deck_z(y - 0.5))
        rad = 0.15
        ob = cylinder(f"CrossLog_{k}", radius=rad, depth=W + 1.1,
                      loc=(0, y, z), rot=(0, math.pi / 2, 0), mat=wood_arch, coll=coll, verts=10)
    # short vertical struts from arch to deck
    for k in range(-11, 12):
        y = k * 1.3
        def interp(sys_, y):
            for i in range(len(sys_) - 1):
                y1, z1 = sys_[i]
                y2, z2 = sys_[i + 1]
                if y1 <= y <= y2:
                    return z1 + (z2 - z1) * (y - y1) / (y2 - y1)
            return 0.9
        zarch = max(interp(sysA, y), interp(sysB, y)) + 0.3
        zd = deck_z(y) - 0.28
        if zd - zarch > 0.2:
            for x in (-3.0, 0.0, 3.0):
                cyl_between(f"Strut_{k}_{x}", (x, y, zarch), (x, y, zd), 0.09,
                            mat=wood_arch, coll=coll, verts=8)
    # cross bracing at each end (abutments)
    for sign in (-1, 1):
        for x in (-4.5, 4.5):
            box(f"Abutment_{sign}_{x}", (1.1, 3.2, 2.0), (x, sign * (YH - 0.8), BASE - 1.2),
                mat=mats["stone_quay"], coll=coll)

    # ---------------- railings ---------------------------------------------
    def rail_points(y):
        return deck_z(y)

    for side, x in ((-1, -W / 2 + 0.15), (1, W / 2 - 0.15)):
        post_ys = [(-YH + 0.6) + i * 1.75 for i in range(26)]
        for i, y in enumerate(post_ys):
            if abs(y) > YH - 0.2:
                continue
            z = deck_z(y)
            box(f"RailPost_{side}_{i}", (0.17, 0.17, 1.12), (x, y, z - 0.02),
                mat=wood_rail, coll=coll, bevel=0.02)
            # small cap
            cylinder(f"RailCap_{side}_{i}", radius=0.12, depth=0.16,
                     loc=(x, y, z + 1.14), mat=wood_rail, coll=coll, verts=10)
        for i in range(len(post_ys) - 1):
            y1, y2 = post_ys[i], post_ys[i + 1]
            if y2 > YH - 0.1:
                continue
            z1, z2 = deck_z(y1), deck_z(y2)
            for hgt, rad in ((1.05, 0.065), (0.62, 0.05), (0.16, 0.06)):
                cyl_between(f"Rail_{side}_{i}_{hgt}", (x, y1, z1 + hgt), (x, y2, z2 + hgt), rad,
                            mat=wood_rail, coll=coll, verts=8)
            # diagonal lattice between middle and bottom rails (宋式勾栏)
            if i % 1 == 0:
                xa = x
                a = Vector((xa, y1, z1 + 0.62))
                b = Vector((xa, (y1 + y2) / 2, (z1 + z2) / 2 + 0.16))
                c = Vector((xa, y2, z2 + 0.62))
                cyl_between(f"RailLatticeA_{side}_{i}", a, c, 0.028, mat=wood_rail, coll=coll, verts=6)
                mid_top = Vector((xa, y1, z1 + 0.62))
                mid_bot = Vector((xa, (y1 + y2) / 2, (z1 + z2) / 2 + 0.16))
                cyl_between(f"RailLatticeB_{side}_{i}", mid_top, mid_bot, 0.028, mat=wood_rail, coll=coll, verts=6)
                cyl_between(f"RailLatticeC_{side}_{i}", Vector((xa, y2, z2 + 0.62)), mid_bot, 0.028,
                            mat=wood_rail, coll=coll, verts=6)

    # ---------------- 表木 (four tall wind-vane poles at the bridge heads) ----
    for sx in (-1, 1):
        for sy in (-1, 1):
            px = sx * (W / 2 + 0.55)
            py = sy * (YH - 1.6)
            pz = BASE
            cylinder(f"Biaomu_Pole_{sx}_{sy}", radius=0.16, depth=9.2, loc=(px, py, pz + 4.6),
                     rot=(sy * 0.02, sx * 0.015, 0), mat=wood_beam, coll=coll, verts=12)
            # cross bars near top
            for ang in (0, math.pi / 2):
                cylinder(f"Biaomu_X_{sx}_{sy}_{ang:.1f}", radius=0.07, depth=2.4,
                         loc=(px, py, pz + 8.1), rot=(0, math.pi / 2, ang), mat=wood_beam, coll=coll, verts=8)
            # small horizontal board & finial
            box(f"Biaomu_Board_{sx}_{sy}", (1.5, 0.12, 0.5), (px, py, pz + 7.5), mat=wood_sign, coll=coll)
            box(f"Biaomu_Top_{sx}_{sy}", (0.9, 0.1, 0.35), (px, py, pz + 8.55), mat=wood_red, coll=coll)
            cylinder(f"Biaomu_Finial_{sx}_{sy}", radius=0.22, depth=0.3, loc=(px, py, pz + 9.35),
                     mat=wood_red, coll=coll, verts=12)
    return coll
