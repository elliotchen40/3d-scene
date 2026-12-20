"""Song-dynasty timber architecture: roofs, shops, houses, gate tower, cai lou huan men."""
import math
import random
import bpy
from mathutils import Vector
from . import materials
from . import config as C
from .util import (get_coll, make_mesh, box, box_centered, cylinder, cyl_between, plane,
                   grid_surface, loft, empty, attach, beam_between, text_mesh, cylinder as cyl)

R = random.Random(2026)


# ======================================================================
# Roofs
# ======================================================================
def _roof_surface_fn(w, d, h, eave_z, lift, side):
    hw = w / 2.0

    def fn(u, v):
        x = -hw + w * u
        t = v
        y = side * (d / 2.0) * t
        z = eave_z + h * (1.0 - t ** 1.55) + lift * (abs(x) / hw) ** 4 * (t ** 1.6)
        return (x, y, z)
    return fn


def _dz_dt(d, h, t):
    return (d / 2.0), h * (-1.55 * (t ** 0.55) if t > 1e-4 else 0.0)


def gable_roof(name, w, d, h, eave_z, parent, mats, coll=None, lift=0.32,
               tile_spacing=0.33, tile_rows=True, ridge_orn=True, mat_tile=None,
               with_under=True, y_center=0.0):
    """悬山 double-slope roof. w along X, d across Y, ridge along X at y=y_center."""
    mat_tile = mat_tile or mats["roof_tile"]
    objs = []
    for side in (1, -1):
        fn = _roof_surface_fn(w, d, h, eave_z, lift, side)
        srf = grid_surface(f"{name}_RF_{side}", 24, 10, fn, coll=coll, mat=mat_tile, smooth=True)
        srf.location.y = y_center
        attach(srf, parent)
        objs.append(srf)
        if with_under:
            def fn_under(u, v, side=side):
                x, y, z = fn(u, v)
                return (x, y, z - 0.11)
            un = grid_surface(f"{name}_RU_{side}", 12, 5, fn_under, coll=coll, mat=mats["wood_dark"], smooth=False)
            un.location.y = y_center
            attach(un, parent)
        # 封檐板 at eave
        hv = lift
        eave_y = side * d / 2.0
        box(f"{name}_Fascia_{side}", (w, 0.09, 0.16),
            (0, y_center + eave_y, eave_z + lift * 1.0 - 0.05), mat=mats["wood_dark"], coll=coll).parent = parent
        # bargeboards along gable edges
        for sx in (-1, 1):
            x = sx * (w / 2.0)
            prev = None
            for k in range(7):
                t = k / 6.0
                z = eave_z + h * (1.0 - t ** 1.55) + lift * (t ** 1.6)
                p = (x, y_center + side * (d / 2.0) * t, z - 0.06)
                if prev is not None:
                    b = beam_between(f"{name}_Barge_{side}_{sx}_{k}", prev, p, 0.06, 0.26,
                                     mat=mats["wood_dark"], coll=coll, parent=parent)
                prev = p
        # tile rows (瓦垄)
        if tile_rows:
            nrow = max(2, int(w / tile_spacing))
            for side_t in (1, -1):
                # handled per side inside loop below
                pass
            for ri in range(nrow):
                x = -w / 2.0 + (ri + 0.5) * (w / nrow)
                _tile_row(name, ri, side, x, d, h, eave_z, lift, w, y_center, parent, mats, coll,
                          radius=0.085, nt=9)
    # ridge (正脊)
    ridge_z = eave_z + h
    box(f"{name}_Ridge", (w + 0.15, 0.24, 0.3), (0, y_center, ridge_z - 0.05),
        mat=mats["roof_tile_warm"], coll=coll).parent = parent
    cylinder(f"{name}_RidgeRoll", radius=0.14, depth=w + 0.2,
             loc=(0, y_center, ridge_z + 0.16), rot=(0, math.pi / 2, 0),
             mat=mats["roof_tile_warm"], coll=coll, verts=10).parent = parent
    if ridge_orn:
        for sx in (-1, 1):
            _chiwen(name + f"_Chiwen_{sx}", sx * (w / 2.0 - 0.1), y_center, ridge_z + 0.1,
                    parent, mats, coll, scale=1.0, flip=sx)
    return ridge_z


def _tile_row(name, ri, side, x, d, h, eave_z, lift, w, y_center, parent, mats, coll,
              radius=0.085, nt=9, along='y'):
    """One semi-cylindrical tile ridge running down the slope."""
    hw = w / 2.0
    na = 5
    verts = []
    faces = []
    for k in range(nt + 1):
        t = k / nt
        y = y_center + side * (d / 2.0) * t
        z = eave_z + h * (1.0 - t ** 1.55) + lift * (abs(x) / hw) ** 4 * (t ** 1.6)
        # slope tangent and normal in YZ plane
        dy = side * (d / 2.0)
        dz = h * (-1.55 * (t ** 0.55)) + (lift * (abs(x) / hw) ** 4 * 1.6 * (t ** 0.6) if t > 1e-4 else 0)
        tl = math.hypot(dy, dz)
        ty, tz = dy / tl, dz / tl
        # normal = cross(X, T) for side=+1 -> (0, -tz, ty)
        ny_, nz_ = -tz * side, ty * side
        for a in range(na):
            ang = math.pi * a / (na - 1)
            # arc over X for half cylinder, lift along normal for the arch height
            ox = radius * math.cos(ang)
            on = radius * math.sin(ang)
            verts.append((x + ox, y + ny_ * on, z + nz_ * on))
    for k in range(nt):
        for a in range(na - 1):
            p = k * na + a
            q = (k + 1) * na + a
            faces.append((p, p + 1, q + 1, q) if side > 0 else (q, q + 1, p + 1, p))
    ob = make_mesh(f"{name}_Tile_{side}_{ri}", verts, faces, coll=coll, mat=mats["roof_tile"], smooth=True)
    attach(ob, parent)
    return ob


def hip_roof(name, w, d, h, eave_z, parent, mats, coll=None, lift=0.4, rx_ratio=0.26,
             mat_tile=None, ornament=True, y_center=0.0):
    """庑殿 / 歇山-like four-slope roof with curved profile."""
    mat_tile = mat_tile or mats["roof_tile"]
    rx = w * rx_ratio
    hw, hd = w / 2.0, d / 2.0

    def zf(x, y):
        dx = max(0.0, abs(x) - rx)
        ex = max(1e-5, hw - rx)
        t = max(dx / ex, abs(y) / hd if hd > 1e-5 else 0.0)
        t = min(1.0, t)
        corner = (abs(x) / hw) ** 4 * (abs(y) / hd) ** 2
        return eave_z + h * (1.0 - t ** 1.55) + lift * corner * (t ** 1.2)

    nx, ny = 30, 18

    def fn(u, v):
        x = -hw + w * u
        y = -hd + d * v
        return (x, y_center + y, zf(x, y))
    srf = grid_surface(f"{name}_HipTop", nx, ny, fn, coll=coll, mat=mat_tile, smooth=True)
    attach(srf, parent)
    # under surface
    def fnu(u, v):
        x, y, z = fn(u, v)
        return (x, y, z - 0.14)
    un = grid_surface(f"{name}_HipUnder", 12, 8, fnu, coll=coll, mat=mats["wood_dark"], smooth=False)
    attach(un, parent)

    ridge_z = eave_z + h
    # main ridge
    box(f"{name}_Ridge", (2 * rx + 0.2, 0.26, 0.3), (0, y_center, ridge_z - 0.06),
        mat=mats["roof_tile_warm"], coll=coll).parent = parent
    cylinder(f"{name}_RidgeRoll", radius=0.15, depth=2 * rx + 0.3,
             loc=(0, y_center, ridge_z + 0.14), rot=(0, math.pi / 2, 0),
             mat=mats["roof_tile_warm"], coll=coll, verts=10).parent = parent
    # hip ridges (垂脊): ridge end to each corner, two segments with curve
    for sx in (-1, 1):
        for sy in (-1, 1):
            p0 = Vector((sx * rx, y_center, ridge_z + 0.06))
            pm = Vector((sx * (rx + (hw - rx) * 0.55), y_center + sy * hd * 0.55,
                         eave_z + h * (1 - 0.55 ** 1.55) + 0.1))
            p1 = Vector((sx * hw, y_center + sy * hd, eave_z + lift + 0.05))
            cyl_between(f"{name}_HipRidge_a_{sx}_{sy}", p0, pm, 0.11, mat=mats["roof_tile_warm"],
                        coll=coll, verts=8).parent = parent
            cyl_between(f"{name}_HipRidge_b_{sx}_{sy}", pm, p1, 0.1, mat=mats["roof_tile_warm"],
                        coll=coll, verts=8).parent = parent
            # upturned corner tip
            tip = p1 + Vector((sx * 0.35, sy * 0.3, 0.3))
            cyl_between(f"{name}_HipTip_{sx}_{sy}", p1, tip, 0.08, mat=mats["roof_tile_warm"],
                        coll=coll, verts=8, radius_end=0.03).parent = parent
    if ornament:
        for sx in (-1, 1):
            _chiwen(name + f"_Chiwen_{sx}", sx * (rx - 0.05), y_center, ridge_z + 0.05,
                    parent, mats, coll, scale=1.25, flip=sx)
    return ridge_z


def _chiwen(name, x, y, z, parent, mats, coll, scale=1.0, flip=1):
    """Stylised roof ridge end ornament (鸱吻)."""
    s = scale
    base = box(name + "_Base", (0.42 * s, 0.3 * s, 0.42 * s), (x, y, z), mat=mats["roof_tile_warm"], coll=coll)
    base.parent = parent
    p0 = (x, y, z + 0.38 * s)
    p1 = (x - flip * 0.12 * s, y, z + 0.75 * s)
    p2 = (x + flip * 0.22 * s, y, z + 0.95 * s)
    a = cyl_between(name + "_CurlA", p0, p1, 0.16 * s, mat=mats["roof_tile_warm"], coll=coll, verts=8,
                    radius_end=0.12 * s)
    b = cyl_between(name + "_CurlB", p1, p2, 0.12 * s, mat=mats["roof_tile_warm"], coll=coll, verts=8,
                    radius_end=0.03 * s)
    a.parent = parent
    b.parent = parent


# ======================================================================
# Detail pieces
# ======================================================================
def lattice_window(name, x, y, z, w, h, parent, mats, coll=None, rot_z=0.0, paper=True):
    """宋式直棂/格子窗 on local XY plane facing +Y (before rot_z)."""
    e = empty(name + "_E", (x, y, z), (0, 0, rot_z), coll=coll, parent=parent)
    if paper:
        p = plane(name + "_Paper", w - 0.06, h - 0.06, loc=(0, 0.01, 0), rot=(math.pi / 2, 0, 0),
                  mat=mats["window_glow"] if False else mats["cloth_cream"], coll=coll, subdiv_x=1, subdiv_y=1)
        p.parent = e
        p.location = (0, 0.02, 0)
    # outer frame
    for sx in (-1, 1):
        box(f"{name}_Fv{sx}", (0.09, 0.09, h), (sx * (w / 2 - 0.045), 0.05, -h / 2 + z * 0 + 0),
            mat=mats["wood_dark"], coll=coll).parent = e
    for sz in (0, 1):
        box(f"{name}_Fh{sz}", (w, 0.09, 0.09), (0, 0.05, (0.045 if sz == 0 else -h - 0.045)),
            mat=mats["wood_dark"], coll=coll).parent = e
    n = max(3, int(w / 0.17))
    for i in range(n):
        xx = -w / 2 + (i + 0.5) * w / n
        box(f"{name}_Bar{i}", (0.035, 0.045, h), (xx, 0.05, -h), mat=mats["wood_dark"], coll=coll).parent = e
    for i in range(1, 3):
        zz = -h * i / 3
        box(f"{name}_HBar{i}", (w, 0.04, 0.04), (0, 0.055, zz), mat=mats["wood_dark"], coll=coll).parent = e
    return e


def plank_door(name, x, y, z, w, h, parent, mats, coll=None, rot_z=0.0, open_ratio=0.0, mat_door=None):
    """板门 with vertical planks. open_ratio removes centre planks (door standing open)."""
    mat_door = mat_door or mats["wood_plank"]
    e = empty(name + "_E", (x, y, z), (0, 0, rot_z), coll=coll, parent=parent)
    # door frame
    for sx in (-1, 1):
        box(f"{name}_Post{sx}", (0.14, 0.16, h + 0.1), (sx * (w / 2 + 0.07), 0, 0),
            mat=mats["wood_dark"], coll=coll).parent = e
    box(f"{name}_Lintel", (w + 0.4, 0.18, 0.16), (0, 0, h), mat=mats["wood_dark"], coll=coll).parent = e
    n = max(4, int(w / 0.3))
    pw = w / n
    n_open = int(n * open_ratio)
    left = n_open // 2
    right = n - (n_open - left)
    for i in range(n):
        if left <= i < right and n_open > 0:
            continue
        xx = -w / 2 + (i + 0.5) * pw
        p = box(f"{name}_Plank{i}", (pw - 0.012, 0.055, h), (xx, 0, 0), mat=mat_door, coll=coll)
        p.parent = e
    # swung-open leaves
    if n_open > 0:
        leaf_w = w * 0.28
        for sx in (-1, 1):
            hinge = empty(f"{name}_Hinge{sx}", (sx * w / 2, 0, 0), (0, 0, sx * math.radians(72)),
                          coll=coll, parent=e)
            lf = box(f"{name}_Leaf{sx}", (leaf_w, 0.055, h), (-sx * leaf_w / 2, 0, 0),
                     mat=mat_door, coll=coll)
            lf.parent = hinge
    return e


def signboard(name, text, x, y, z, parent, mats, coll=None, w=1.8, h=0.62, rot_z=0.0,
              size=None, board_mat=None, text_mat=None, font=None):
    """Black lacquer plaque with gold characters facing +Y (before rot_z)."""
    e = empty(name + "_E", (x, y, z), (0, 0, rot_z), coll=coll, parent=parent)
    board_mat = board_mat or mats["wood_sign"]
    text_mat = text_mat or mats["gold_text"]
    box(name + "_Board", (w, 0.09, h), (0, 0, -h / 2), mat=board_mat, coll=coll, bevel=0.02).parent = e
    # frame
    for sz in (0, 1):
        box(f"{name}_FrameH{sz}", (w + 0.1, 0.13, 0.07), (0, 0, (0.02 if sz else -h - 0.03)),
            mat=mats["wood_beam"], coll=coll).parent = e
    for sx in (-1, 1):
        box(f"{name}_FrameV{sx}", (0.07, 0.13, h + 0.04), (sx * (w / 2 + 0.02), 0, -h - 0.02),
            mat=mats["wood_beam"], coll=coll).parent = e
    n = len(text)
    sz = size or min(h * 0.68, w / n * 0.82)
    t = text_mesh(name + "_Txt", text, font or C.FONT_SERIF, size=sz, extrude=0.012,
                  loc=(0, 0.055, -h / 2), rot=(math.pi / 2, 0, 0), mat=text_mat, coll=coll)
    t.parent = e
    return e


def hanging_banner(name, text, x, y, z, parent, mats, coll=None, w=0.52, h=2.1, rot_z=0.0,
                   cloth_mat=None, text_mat=None, pole_layer=True):
    """Vertical hanging cloth banner (幌子/招子) with characters, faces +Y."""
    e = empty(name + "_E", (x, y, z), (0, 0, rot_z), coll=coll, parent=parent)
    cloth_mat = cloth_mat or mats["cloth_cream"]
    text_mat = text_mat or mats["black_lacquer"]
    # cloth grid with slight wave shape
    nx, ny = 8, 12

    def fn(u, v):
        xx = (u - 0.5) * w
        yy = 0.035 * math.sin(u * math.pi * 3 + v * 2.2) * (0.4 + v)
        zz = -v * h
        return (xx, yy, zz)
    cl = grid_surface(name + "_Cloth", nx, ny, fn, coll=coll, mat=cloth_mat, smooth=True)
    cl.parent = e
    if text:
        n = len(text)
        fs = min(w * 0.78, h / n * 0.82)
        for i, ch in enumerate(text):
            t = text_mesh(f"{name}_Ch{i}", ch, C.FONT_SERIF, size=fs, extrude=0.008,
                          loc=(0, 0.055, -h * (i + 0.5) / n), rot=(math.pi / 2, 0, 0),
                          mat=text_mat, coll=coll)
            t.parent = e
    # top rod
    cylinder(name + "_Rod", radius=0.035, depth=w + 0.24, loc=(0, 0, 0.03),
             rot=(0, math.pi / 2, 0), mat=mats["wood_dark"], coll=coll, verts=8).parent = e
    return e


def awning(name, x, y, z, parent, mats, coll=None, w=4.0, depth=2.6, mat_cloth=None, rot_z=0.0,
           height_drop=0.35, poles=True):
    """Sloping cloth awning projecting toward +Y from (x,y,z)."""
    mat_cloth = mat_cloth or mats["cloth_cream"]
    e = empty(name + "_E", (x, y, z), (0, 0, rot_z), coll=coll, parent=parent)
    nx, ny = 8, 6

    def fn(u, v):
        xx = (u - 0.5) * w
        yy = v * depth
        zz = -height_drop * v - 0.10 * math.sin(v * math.pi) - 0.03 * math.sin(u * 9 + v * 4)
        return (xx, yy, zz)
    srf = grid_surface(name + "_Cloth", nx, ny, fn, coll=coll, mat=mat_cloth, smooth=True)
    srf.parent = e
    # front pole
    if poles:
        cylinder(name + "_Bar", radius=0.045, depth=w + 0.15, loc=(0, depth, -height_drop),
                 rot=(0, math.pi / 2, 0), mat=mats["wood_weathered"], coll=coll, verts=8).parent = e
        for sx in (-1, 0.0, 1):
            px = sx * (w / 2 - 0.1) if sx else 0.0
            cyl_between(f"{name}_Pole{sx}", (px, depth, -height_drop), (px, depth, -height_drop - 2.4),
                        0.035, mat=mats["wood_weathered"], coll=coll, verts=7).parent = e
    return e


def lantern(name, x, y, z, parent, mats, coll=None, scale=1.0, with_light=False, energy=25.0):
    """Hanging paper lantern."""
    e = empty(name + "_E", (x, y, z), (0, 0, 0), coll=coll, parent=parent)
    s = scale
    from .util import uv_sphere
    uv_sphere(name + "_Body", radius=0.19 * s, loc=(0, 0, -0.34 * s), scale=(1, 1, 1.15),
              mat=mats["lantern_glow"], coll=coll, segments=12, rings=8, parent=e)
    # caps
    cylinder(name + "_Top", radius=0.07 * s, depth=0.05 * s, loc=(0, 0, -0.09 * s),
             mat=mats["wood_dark"], coll=coll, verts=10).parent = e
    cylinder(name + "_Bot", radius=0.07 * s, depth=0.05 * s, loc=(0, 0, -0.6 * s),
             mat=mats["wood_dark"], coll=coll, verts=10).parent = e
    cylinder(name + "_Cord", radius=0.012 * s, depth=0.18 * s, loc=(0, 0, -0.02),
             mat=mats["wood_dark"], coll=coll, verts=6).parent = e
    if with_light:
        ld = bpy.data.lights.new(name + "_L", 'POINT')
        ld.energy = energy
        ld.color = (1.0, 0.55, 0.25)
        ld.shadow_soft_size = 0.25
        lo = bpy.data.objects.new(name + "_Light", ld)
        coll.objects.link(lo)
        lo.parent = e
        lo.location = (0, 0, -0.34 * s)
    return e


# ======================================================================
# Buildings
# ======================================================================
def build_shop(name, x, y, rot_z, w, d, mats, coll, floor_h=3.3, roof_h=None,
               roof_style='gable', plaster_mat=None, awning_mat=None, sign_text=None,
               banner_text=None, banner_cloth=None, two_story=False, interior=True,
               sign_w=None, stall_goods=True, second_front=False, seed=0):
    """Open-front Song shop. Local: front at y=0 facing +Y, extends to y=-d."""
    rng = random.Random(seed or int(abs(x * 13 + y * 7)) + 1)
    plaster_mat = plaster_mat or mats["plaster_white"]
    e = empty(name, (x, y, C.GROUND_Z), (0, 0, rot_z), coll=coll)
    H = floor_h
    base_h = 0.32
    # plinth + floor
    box_centered(name + "_Plinth", (w + 0.7, d + 0.7, base_h), (0, -d / 2 + 0.05, base_h / 2),
                 mat=mats["stone_plain"], coll=coll, bevel=0.03).parent = e
    box(name + "_Floor", (w, d, 0.06), (0, -d / 2, base_h), mat=mats["wood_plank"], coll=coll).parent = e
    z0 = base_h + 0.06
    # steps
    box_centered(name + "_Step1", (min(2.6, w * 0.4), 0.55, 0.17), (0, 0.62, 0.17),
                 mat=mats["stone_plain"], coll=coll).parent = e
    box_centered(name + "_Step2", (min(2.9, w * 0.45), 0.4, 0.32), (0, 0.36, 0.16),
                 mat=mats["stone_plain"], coll=coll).parent = e

    # columns
    ncol = max(2, int(round(w / 3.2)) + 1)
    col_xs = [-w / 2 + 0.18 + i * (w - 0.36) / (ncol - 1) for i in range(ncol)]
    col_mat = mats["wood_red"] if rng.random() < 0.5 else mats["wood_beam"]
    for i, cx in enumerate(col_xs):
        cylinder(f"{name}_ColF{i}", radius=0.17, depth=H, loc=(cx, -0.12, z0 + H / 2),
                 mat=col_mat, coll=coll, verts=12).parent = e
        cylinder(f"{name}_ColB{i}", radius=0.16, depth=H, loc=(cx, -d + 0.15, z0 + H / 2),
                 mat=col_mat, coll=coll, verts=10).parent = e
        # column stone base
        cylinder(f"{name}_ColBase{i}", radius=0.26, depth=0.14, loc=(cx, -0.12, z0 + 0.07),
                 mat=mats["stone_plain"], coll=coll, verts=10).parent = e
        # simplified dougong: bracket set
        if i % 1 == 0:
            _dougong(f"{name}_DG{i}", cx, -0.12, z0 + H, e, mats, coll)
    # side + back columns
    for sx in (-1, 1):
        for k in range(1, 3):
            yy = -d * k / 3
            cylinder(f"{name}_ColS{sx}_{k}", radius=0.15, depth=H, loc=(sx * (w / 2 - 0.18), yy, z0 + H / 2),
                     mat=col_mat, coll=coll, verts=10).parent = e
    # architrave beams
    box(f"{name}_Architrave", (w + 0.3, 0.22, 0.32), (0, -0.12, z0 + H - 0.16),
        mat=mats["wood_beam"], coll=coll).parent = e
    box(f"{name}_TieBeam", (w + 0.1, 0.16, 0.22), (0, -0.12, z0 + H - 0.62),
        mat=mats["wood_beam"], coll=coll).parent = e
    for sx in (-1, 1):
        box(f"{name}_ArchSide{sx}", (0.2, d, 0.26), (sx * (w / 2 - 0.18), -d / 2, z0 + H - 0.14),
            mat=mats["wood_beam"], coll=coll).parent = e

    # walls: sides + back
    wall_h = H - 0.1
    for sx in (-1, 1):
        box(f"{name}_WallSide{sx}", (0.2, d - 0.3, wall_h), (sx * (w / 2 - 0.12), -d / 2, z0 + 0.05),
            mat=plaster_mat, coll=coll).parent = e
    box(f"{name}_WallBack", (w - 0.3, 0.2, wall_h), (0, -d + 0.14, z0 + 0.05),
        mat=plaster_mat, coll=coll).parent = e

    # front: open shop with counter + interior shelves
    # side partition panels near front
    for sx in (-1, 1):
        pw = min(1.0, w * 0.14)
        if pw > 0.3:
            box(f"{name}_Part{sx}", (pw, 0.08, wall_h * 0.92),
                (sx * (w / 2 - 0.18 - pw / 2), -0.1, z0 + 0.04), mat=mats["wood_plank"], coll=coll).parent = e
    # counter
    cw = max(1.6, w - 2.0)
    box(f"{name}_Counter", (cw, 0.62, 0.98), (0, -0.78, z0), mat=mats["wood_plank"], coll=coll, bevel=0.03).parent = e
    box(f"{name}_CounterTop", (cw + 0.16, 0.74, 0.08), (0, -0.78, z0 + 0.98),
        mat=mats["wood_dark"], coll=coll).parent = e
    # goods on counter
    if stall_goods:
        _counter_goods(rng, name, cw, z0 + 1.06, -0.78, e, mats, coll)
    # interior back shelves
    if interior:
        for sx in (-1, 1):
            box(f"{name}_Shelf{sx}", (w * 0.36, 0.36, 1.9), (sx * w * 0.22, -d + 0.45, z0),
                mat=mats["wood_dark"], coll=coll).parent = e
            for lv in range(3):
                box(f"{name}_ShelfBoard{sx}{lv}", (w * 0.36, 0.44, 0.06),
                    (sx * w * 0.22, -d + 0.45, z0 + 0.55 + lv * 0.55),
                    mat=mats["wood_plank"], coll=coll).parent = e
                # jars on shelves
                for j in range(3):
                    jx = sx * w * 0.22 + (j - 1) * w * 0.1
                    _jar(f"{name}_SJ{sx}{lv}{j}", (jx, -d + 0.45, z0 + 0.61 + lv * 0.55), 0.16,
                         e, mats, coll, mat=rng.choice([mats["pottery_brown"], mats["pottery_black"], mats["pottery_cream"]]))
        # glowing interior backdrop plane to fake warm interior depth
        back = plane(name + "_InteriorBack", w - 0.5, wall_h - 0.2, loc=(0, -d + 0.26, z0 + wall_h / 2),
                     rot=(math.pi / 2, 0, 0), mat=mats["plaster_ochre"], coll=coll)
        back.parent = e
        if rng.random() < 0.9:
            add_point_light(name + "_InLight", (0, -d * 0.55, z0 + 2.3), e, coll,
                            energy=90, color=(1.0, 0.62, 0.32), radius=0.5)

    # roof
    roof_w = w + 1.5
    roof_d = d + 1.7
    eave_z = z0 + H + 0.18
    rh = roof_h if roof_h is not None else (d * 0.24 + 0.55)
    roof_yc = -d / 2 + 0.05
    if roof_style == 'gable':
        # temporary parent-positioned roof: build with y_center offset
        gable_roof(name + "_Roof", roof_w, roof_d, rh, eave_z, e, mats, coll,
                   tile_rows=(w < 13), y_center=roof_yc)
    else:
        hip_roof(name + "_Roof", roof_w, roof_d, rh, eave_z, e, mats, coll, y_center=roof_yc)

    # second story
    if two_story:
        z1 = eave_z + rh * 0.42
        H2 = 2.7
        # upper wall block
        box(f"{name}_UpperBody", (w - 0.4, d - 0.5, H2), (0, -d / 2, z1),
            mat=plaster_mat, coll=coll).parent = e
        box(f"{name}_UpperFloor", (w + 0.4, d + 0.4, 0.16), (0, -d / 2, z1 - 0.08),
            mat=mats["wood_dark"], coll=coll).parent = e
        # upper railing / balcony
        for i in range(max(2, int(w / 1.4)) + 1):
            xx = -w / 2 + 0.3 + i * (w - 0.6) / max(1, int(w / 1.4))
            box(f"{name}_BalPost{i}", (0.09, 0.09, 0.95), (xx, 0.1, z1 + 0.05),
                mat=mats["wood_red"], coll=coll).parent = e
        box(f"{name}_BalRail", (w, 0.08, 0.08), (0, 0.1, z1 + 0.95),
            mat=mats["wood_red"], coll=coll).parent = e
        for i in range(3):
            wx = (i - 1) * w * 0.28
            lattice_window(f"{name}_UWin{i}", wx, -0.16, z1 + 1.9, min(1.5, w * 0.2), 1.15, e, mats, coll)
        eave2 = z1 + H2 + 0.15
        rh2 = rh * 0.85
        if roof_style == 'gable':
            gable_roof(name + "_Roof2", roof_w * 0.94, roof_d * 0.98, rh2, eave2, e, mats, coll,
                       tile_rows=True, y_center=roof_yc)
        else:
            hip_roof(name + "_Roof2", roof_w * 0.94, roof_d * 0.98, rh2, eave2, e, mats, coll,
                     y_center=roof_yc)
        top_z = eave2 + rh2
    else:
        top_z = eave_z + rh

    # signboard under the eave
    if sign_text:
        sw = sign_w or min(max(1.6, len(sign_text) * 0.62 + 0.5), w * 0.7)
        signboard(name + "_Sign", sign_text, 0, 0.42, z0 + H - 0.5, e, mats, coll,
                  w=sw, h=0.68, rot_z=0.0)
    # awning over the front
    if awning_mat is not None:
        aw = min(w * 0.9, 6.5)
        awning(name + "_Awning", 0, 0.05, z0 + H - 0.75, e, mats, coll, w=aw, depth=2.5,
               mat_cloth=awning_mat)
    # hanging banner on a pole at the front corner
    if banner_text:
        px = -w / 2 - 0.15
        cylinder(f"{name}_BannerPole", radius=0.055, depth=4.2, loc=(px, 0.7, z0 + 2.1),
                 mat=mats["wood_weathered"], coll=coll, verts=8).parent = e
        cylinder(f"{name}_BannerArm", radius=0.04, depth=0.8, loc=(px + 0.35, 0.7, z0 + 4.0),
                 rot=(0, math.pi / 2, 0), mat=mats["wood_weathered"], coll=coll, verts=8).parent = e
        hanging_banner(name + "_Banner", banner_text, px + 0.55, 0.72, z0 + 3.98, e, mats, coll,
                       w=0.5, h=min(1.9, 0.42 * len(banner_text) + 0.5), cloth_mat=banner_cloth)

    return e, top_z


def _dougong(name, x, y, z, parent, mats, coll):
    """Simplified 斗栱 bracket set."""
    m = mats["wood_beam"]
    box(f"{name}_A", (0.42, 0.34, 0.14), (x, y, z + 0.02), mat=m, coll=coll).parent = parent
    box(f"{name}_B", (0.7, 0.2, 0.12), (x, y + 0.02, z + 0.17), mat=m, coll=coll).parent = parent
    box(f"{name}_C", (0.26, 0.62, 0.12), (x, y + 0.14, z + 0.17), mat=m, coll=coll).parent = parent
    for sx in (-1, 1):
        box(f"{name}_D{sx}", (0.16, 0.3, 0.12), (x + sx * 0.3, y + 0.05, z + 0.28),
            mat=m, coll=coll).parent = parent
        box(f"{name}_E{sx}", (0.15, 0.15, 0.1), (x + sx * 0.3, y, z + 0.38),
            mat=m, coll=coll).parent = parent


def _jar(name, loc, r, parent, mats, coll, mat=None, h=None):
    mat = mat or mats["pottery_brown"]
    h = h or r * 2.5
    e = empty(name + "_E", loc, (0, 0, 0), coll=coll, parent=parent)
    # simple lathe profile using stacked cylinders / or profile loft
    prof = [(0.0, r * 0.62), (0.18 * h, r * 0.95), (0.45 * h, r), (0.75 * h, r * 0.78),
            (0.9 * h, r * 0.52), (h, r * 0.6)]
    rings = []
    n = 10
    for z, rad in prof:
        rings.append([(math.cos(2 * math.pi * i / n) * rad, math.sin(2 * math.pi * i / n) * rad, z) for i in range(n)])
    ob = loft(f"{name}_Jar", rings, coll=coll, mat=mat, smooth=True, closed_ring=True, cap=True)
    ob.parent = e
    return e


def _counter_goods(rng, name, cw, z, y, parent, mats, coll):
    x = -cw / 2 + 0.35
    while x < cw / 2 - 0.3:
        kind = rng.choice(['jar', 'jar', 'box', 'basket', 'cloth', 'pot'])
        if kind == 'jar':
            _jar(f"{name}_CG{x:.2f}", (x, y + rng.uniform(-0.1, 0.1), z), rng.uniform(0.1, 0.15),
                 parent, mats, coll, mat=rng.choice([mats['pottery_brown'], mats['pottery_black'], mats['pottery_celadon']]))
            x += 0.42
        elif kind == 'pot':
            _jar(f"{name}_CP{x:.2f}", (x, y, z), 0.13, parent, mats, coll, mat=mats['pottery_cream'], h=0.3)
            x += 0.36
        elif kind == 'box':
            box(f"{name}_CB{x:.2f}", (0.4, 0.3, 0.22), (x, y, z), mat=mats['wood_plank'], coll=coll).parent = parent
            x += 0.48
        elif kind == 'basket':
            cylinder(f"{name}_CBas{x:.2f}", radius=0.17, depth=0.18, loc=(x, y, z + 0.09),
                     radius_top=0.21, mat=mats['mat_bamboo'], coll=coll, verts=12).parent = parent
            x += 0.42
        else:
            for k in range(3):
                box(f"{name}_CCloth{x:.2f}_{k}", (0.38, 0.26, 0.06), (x + rng.uniform(-0.02, 0.02), y, z + 0.035 * k),
                    rot=(0, 0, rng.uniform(-0.15, 0.15)), mat=mats[rng.choice(['cloth_red', 'cloth_blue', 'cloth_cream', 'cloth_indigo'])],
                    coll=coll).parent = parent
            x += 0.5


def add_point_light(name, loc, parent, coll, energy=100, color=(1.0, 0.62, 0.32), radius=0.3):
    ld = bpy.data.lights.new(name, 'POINT')
    ld.energy = energy
    ld.color = color
    ld.shadow_soft_size = radius
    lo = bpy.data.objects.new(name, ld)
    coll.objects.link(lo)
    lo.location = loc
    if parent is not None:
        lo.parent = parent
    return lo


def build_house(name, x, y, rot_z, w, d, mats, coll, floor_h=3.2, roof_style='gable',
                plaster_mat=None, two_story=False, door_open=0.35, has_sign=None,
                seed=0, wall_mat=None, windows=True):
    """Closed-front Song house / shop with plank doors and lattice windows."""
    rng = random.Random(seed or int(abs(x * 17 + y * 11)) + 3)
    plaster_mat = plaster_mat or mats["plaster_white"]
    wall_mat = wall_mat or mats["wood_plank"]
    e = empty(name, (x, y, C.GROUND_Z), (0, 0, rot_z), coll=coll)
    H = floor_h
    base_h = 0.32
    box_centered(name + "_Plinth", (w + 0.7, d + 0.7, base_h), (0, -d / 2 + 0.05, base_h / 2),
                 mat=mats["stone_plain"], coll=coll, bevel=0.03).parent = e
    box(name + "_Floor", (w, d, 0.06), (0, -d / 2, base_h), mat=mats["wood_plank"], coll=coll).parent = e
    z0 = base_h + 0.06
    box_centered(name + "_Step1", (min(2.2, w * 0.35), 0.5, 0.17), (0, 0.55, 0.17),
                 mat=mats["stone_plain"], coll=coll).parent = e

    # columns
    ncol = max(2, int(round(w / 3.3)) + 1)
    col_xs = [-w / 2 + 0.18 + i * (w - 0.36) / (ncol - 1) for i in range(ncol)]
    col_mat = mats["wood_red"] if rng.random() < 0.45 else mats["wood_beam"]
    for i, cx in enumerate(col_xs):
        cylinder(f"{name}_ColF{i}", radius=0.17, depth=H, loc=(cx, -0.12, z0 + H / 2),
                 mat=col_mat, coll=coll, verts=12).parent = e
        cylinder(f"{name}_ColBase{i}", radius=0.25, depth=0.14, loc=(cx, -0.12, z0 + 0.07),
                 mat=mats["stone_plain"], coll=coll, verts=10).parent = e
        _dougong(f"{name}_DG{i}", cx, -0.12, z0 + H, e, mats, coll)
        cylinder(f"{name}_ColB{i}", radius=0.16, depth=H, loc=(cx, -d + 0.15, z0 + H / 2),
                 mat=col_mat, coll=coll, verts=10).parent = e
    for sx in (-1, 1):
        for k in range(1, 3):
            cylinder(f"{name}_ColS{sx}{k}", radius=0.15, depth=H, loc=(sx * (w / 2 - 0.18), -d * k / 3, z0 + H / 2),
                     mat=col_mat, coll=coll, verts=10).parent = e
    box(f"{name}_Architrave", (w + 0.3, 0.22, 0.32), (0, -0.12, z0 + H - 0.16),
        mat=mats["wood_beam"], coll=coll).parent = e
    box(f"{name}_TieBeam", (w + 0.1, 0.16, 0.22), (0, -0.12, z0 + H - 0.62),
        mat=mats["wood_beam"], coll=coll).parent = e
    for sx in (-1, 1):
        box(f"{name}_ArchSide{sx}", (0.2, d, 0.26), (sx * (w / 2 - 0.18), -d / 2, z0 + H - 0.14),
            mat=mats["wood_beam"], coll=coll).parent = e

    wall_h = H - 0.1
    # back + side walls
    box(f"{name}_WallBack", (w - 0.2, 0.22, wall_h), (0, -d + 0.14, z0 + 0.04),
        mat=plaster_mat, coll=coll).parent = e
    for sx in (-1, 1):
        box(f"{name}_WallSide{sx}", (0.22, d - 0.2, wall_h), (sx * (w / 2 - 0.12), -d / 2, z0 + 0.04),
            mat=plaster_mat, coll=coll).parent = e

    # front wall: door + windows + wood dado
    door_w = min(2.2, w * 0.36)
    door_h = 2.35
    door_x = rng.choice([-w * 0.18, 0.0, w * 0.16])
    plank_door(name + "_Door", door_x, -0.06, z0, door_w, door_h, e, mats, coll,
               open_ratio=door_open)
    # wall plaster segments above/around door
    segs = []
    left_edge = -w / 2 + 0.2
    right_edge = w / 2 - 0.2
    # full-width plaster above door
    box(f"{name}_WallTop", (w - 0.3, 0.16, wall_h - door_h - 0.15), (0, -0.2, z0 + door_h + 0.12),
        mat=plaster_mat, coll=coll).parent = e
    # left / right segments
    lw = (door_x - door_w / 2) - left_edge
    rw = right_edge - (door_x + door_w / 2)
    if lw > 0.3:
        box(f"{name}_WallL", (lw, 0.16, door_h), (left_edge + lw / 2, -0.2, z0 + 0.04),
            mat=plaster_mat, coll=coll).parent = e
    if rw > 0.3:
        box(f"{name}_WallR", (rw, 0.16, door_h), (right_edge - rw / 2, -0.2, z0 + 0.04),
            mat=plaster_mat, coll=coll).parent = e
    # windows on the wider segment
    if windows:
        if lw > 1.5:
            lattice_window(name + "_WinL", left_edge + lw / 2, -0.105, z0 + 1.75, min(1.4, lw * 0.62), 1.05, e, mats, coll)
        if rw > 1.5:
            lattice_window(name + "_WinR", right_edge - rw / 2, -0.105, z0 + 1.75, min(1.4, rw * 0.62), 1.05, e, mats, coll)
    # warm interior glow behind open door
    if door_open > 0.2:
        add_point_light(name + "_DoorLight", (door_x, -1.2, z0 + 1.9), e, coll, energy=45,
                        color=(1.0, 0.58, 0.3), radius=0.4)

    roof_w = w + 1.5
    roof_d = d + 1.7
    eave_z = z0 + H + 0.18
    rh = d * 0.24 + 0.55
    roof_yc = -d / 2 + 0.05
    if roof_style == 'gable':
        gable_roof(name + "_Roof", roof_w, roof_d, rh, eave_z, e, mats, coll,
                   tile_rows=(w < 14), y_center=roof_yc)
    else:
        hip_roof(name + "_Roof", roof_w, roof_d, rh, eave_z, e, mats, coll, y_center=roof_yc)

    if two_story:
        z1 = eave_z + rh * 0.4
        H2 = 2.6
        box(f"{name}_UpperBody", (w - 0.4, d - 0.5, H2), (0, -d / 2, z1), mat=plaster_mat, coll=coll).parent = e
        box(f"{name}_UpperFloor", (w + 0.35, d + 0.35, 0.14), (0, -d / 2, z1 - 0.07),
            mat=mats["wood_dark"], coll=coll).parent = e
        for i in range(3):
            lattice_window(f"{name}_UWin{i}", (i - 1) * w * 0.28, -0.17, z1 + 1.85, min(1.45, w * 0.2), 1.05, e, mats, coll)
        # upper railing
        rr = max(2, int(w / 1.5))
        for i in range(rr + 1):
            xx = -w / 2 + 0.25 + i * (w - 0.5) / rr
            box(f"{name}_BalPost{i}", (0.08, 0.08, 0.9), (xx, 0.12, z1 + 0.06), mat=mats["wood_red"], coll=coll).parent = e
        box(f"{name}_BalRail", (w, 0.08, 0.08), (0, 0.12, z1 + 0.92), mat=mats["wood_red"], coll=coll).parent = e
        eave2 = z1 + H2 + 0.15
        rh2 = rh * 0.85
        if roof_style == 'gable':
            gable_roof(name + "_Roof2", roof_w * 0.94, roof_d * 0.98, rh2, eave2, e, mats, coll,
                       tile_rows=True, y_center=roof_yc)
        else:
            hip_roof(name + "_Roof2", roof_w * 0.94, roof_d * 0.98, rh2, eave2, e, mats, coll,
                     y_center=roof_yc)
        top_z = eave2 + rh2
    else:
        top_z = eave_z + rh

    if has_sign:
        sw = min(max(1.5, len(has_sign) * 0.6 + 0.4), w * 0.6)
        signboard(name + "_Sign", has_sign, 0, 0.3, z0 + H - 0.45, e, mats, coll, w=sw, h=0.62)
    return e, top_z


# ======================================================================
# 彩楼欢门 (decorated scaffolding gateway of a major wine house)
# ======================================================================
def cai_lou_huan_men(name, x, y, rot_z, w, h, mats, coll, cloth_mats=None):
    """Bamboo/timber lattice decorative archway in front of a tavern."""
    e = empty(name, (x, y, C.GROUND_Z), (0, 0, rot_z), coll=coll)
    cloth_mats = cloth_mats or [mats["cloth_red"], mats["cloth_cream"], mats["cloth_ochre"]]
    bamb = mats["wood_weathered"]
    # uprights: two main posts + side posts
    xs = [-w / 2, -w / 4, 0, w / 4, w / 2]
    heights = [h * 0.78, h * 0.92, h, h * 0.92, h * 0.78]
    for i, (xx, hh) in enumerate(zip(xs, heights)):
        cyl_between(f"{name}_Post{i}", (xx, 0, 0), (xx, 0, hh), 0.075, mat=bamb, coll=coll, verts=7).parent = e
    # horizontal tiers
    tiers = [0.38, 0.62, 0.84, 1.0]
    for ti, tf in enumerate(tiers):
        hh = h * tf
        xr = w / 2 * (1.0 if tf < 0.9 else 0.86)
        cylinder(f"{name}_Tier{ti}", radius=0.06, depth=xr * 2 + 0.3, loc=(0, 0, hh),
                 rot=(0, math.pi / 2, 0), mat=bamb, coll=coll, verts=7).parent = e
        # cross diagonal lattice
        if ti < len(tiers) - 1:
            hor2 = h * tiers[ti + 1]
            nseg = 6
            for k in range(nseg):
                xa = -xr + 2 * xr * k / nseg
                xb = -xr + 2 * xr * (k + 1) / nseg
                cyl_between(f"{name}_DiagA{ti}_{k}", (xa, 0, hh), (xb, 0, hor2), 0.035, mat=bamb, coll=coll, verts=5).parent = e
                cyl_between(f"{name}_DiagB{ti}_{k}", (xa, 0, hor2), (xb, 0, hh), 0.035, mat=bamb, coll=coll, verts=5).parent = e
    # small gabled top
    box(f"{name}_TopBeam", (w * 0.7, 0.1, 0.14), (0, 0, h + 0.02), mat=mats["wood_red"], coll=coll).parent = e
    gable_roof(name + "_TopRoof", w * 0.72, 1.1, 0.55, h + 0.1, e, mats, coll, tile_rows=False, ridge_orn=False, with_under=False, lift=0.12)
    # hanging cloth streamers & lanterns
    for i, xx in enumerate([-w * 0.33, -w * 0.15, w * 0.15, w * 0.33]):
        cm = cloth_mats[i % len(cloth_mats)]
        def fn(u, v, cm=cm):
            ww = 0.34
            return ((u - 0.5) * ww, 0.03 * math.sin(u * 6 + v * 5), -(0.25 + v * 0.9))
        st = grid_surface(f"{name}_Streamer{i}", 4, 5, fn, coll=coll, mat=cm, smooth=True)
        st.parent = e
        st.location = (xx, 0.03, h * 0.93)
    for i, xx in enumerate([-w * 0.42, w * 0.42]):
        lantern(f"{name}_Lan{i}", xx, 0.05, h * 0.86, e, mats, coll, scale=1.25, with_light=True, energy=30)
    return e


# ======================================================================
# City wall & gate tower
# ======================================================================
def build_city_wall(mats, coll):
    """Rammed brick city wall along X=C.WALL_X on both banks with a gate tower on the south street."""
    wx = C.WALL_X
    top_z = C.GROUND_Z + 9.0
    # wall segments: south from y=24 (leaving river gap) to 120 ; north from -120 to -24
    wall_t = 8.0
    # ---- south wall with gate opening ----
    gy = C.GATE_Y
    gate_w = 6.2
    gate_h = 5.4
    south_parts = [("A", 9.0, gy - gate_w / 2), ("B", gy + gate_w / 2, 130.0)]
    for tag, y0, y1 in south_parts:
        box(f"CityWall_S_{tag}", (wall_t, y1 - y0, 9.0 + 2.5), (wx, (y0 + y1) / 2, -2.5),
            mat=mats["city_brick"], coll=coll)
        # battlements (垛口) along top
        n = int((y1 - y0) / 2.2)
        for i in range(n):
            yy = y0 + (i + 0.5) * (y1 - y0) / n
            box(f"CityWall_S_{tag}_Merlon{i}", (0.7, 1.25, 1.15), (wx + wall_t / 2 - 0.35, yy, top_z),
                mat=mats["city_brick"], coll=coll)
            box(f"CityWall_S_{tag}_MerlonW{i}", (0.7, 1.25, 1.15), (wx - wall_t / 2 + 0.35, yy, top_z),
                mat=mats["city_brick"], coll=coll)
        # walkway surface on top
        box(f"CityWall_S_{tag}_Top", (wall_t - 0.4, y1 - y0 - 0.2, 0.25), (wx, (y0 + y1) / 2, top_z - 0.15),
            mat=mats["paving"], coll=coll)
    # gate lintel above opening + arch stones
    box(f"CityGate_Lintel", (wall_t + 0.4, gate_w + 2.4, 9.0 - gate_h + 0.6), (wx, gy, C.GROUND_Z + gate_h - 0.2),
        mat=mats["city_brick"], coll=coll)
    # gate passage walls (tunnel sides)
    for sy in (-1, 1):
        box(f"CityGate_Side{sy}", (wall_t + 0.2, 0.6, gate_h + 0.3), (wx, gy + sy * (gate_w / 2 + 0.3), C.GROUND_Z),
            mat=mats["city_brick"], coll=coll)
    # gate arch beams
    for k in range(4):
        box(f"CityGate_Arch{k}", (wall_t + 0.3, gate_w + 1.0 - k * 0.5, 0.35),
            (wx, gy, C.GROUND_Z + gate_h - 0.1 - k * 0.36), mat=mats["wood_dark"], coll=coll)
    # big wooden gate doors flung open
    for sy in (-1, 1):
        d_obj = box(f"CityGate_Door{sy}", (wall_t * 0.62, 0.18, gate_h * 0.88),
                    (wx + sy * (wall_t * 0.3), gy + sy * 0, C.GROUND_Z),
                    mat=mats["wood_plank"], coll=coll)
        d_obj.location = (wx + sy * 3.0, gy + (gate_w / 2 - 0.2) * sy, C.GROUND_Z)
        d_obj.rotation_euler = (0, 0, sy * math.radians(75) if sy > 0 else 0)
    # studs on doors skipped

    # ---- north wall (no gate needed, ends at river) ----
    box("CityWall_N", (wall_t, 106.0, 11.5), (wx, -77.0, -2.5), mat=mats["city_brick"], coll=coll)
    box("CityWall_N_Top", (wall_t - 0.4, 105.8, 0.25), (wx, -77.0, top_z - 0.15), mat=mats["paving"], coll=coll)
    for i in range(46):
        yy = -24.5 - i * 2.28
        if yy < -129:
            break
        box(f"CityWall_N_Merlon{i}", (0.7, 1.25, 1.15), (wx - wall_t / 2 + 0.35, yy, top_z),
            mat=mats["city_brick"], coll=coll)
        box(f"CityWall_N_MerlonW{i}", (0.7, 1.25, 1.15), (wx + wall_t / 2 - 0.35, yy, top_z),
            mat=mats["city_brick"], coll=coll)

    # ---- gate tower (城楼) on top of the gate ----
    tw, td = 13.5, 8.5
    e = empty("GateTower", (wx, gy, top_z), (0, 0, 0), coll=coll)
    # platform/base
    box_centered("GateTower_Base", (td + 2.6, tw + 3.0, 0.6), (0, 0, 0.3), mat=mats["stone_plain"], coll=coll).parent = e
    # lower hall: columns
    H = 4.2
    z0 = 0.6
    # front (facing -X toward the bridge/west) and back (east)
    for side_x in (-1, 1):
        xcol = side_x * (td / 2 - 0.4)
        n = 5
        for i in range(n):
            yy = -tw / 2 + 0.5 + i * (tw - 1.0) / (n - 1)
            cylinder(f"GateTower_ColF{side_x}{i}", radius=0.24, depth=H, loc=(xcol, yy, z0 + H / 2),
                     mat=mats["wood_red"], coll=coll, verts=12).parent = e
            cylinder(f"GateTower_ColBase{side_x}{i}", radius=0.34, depth=0.18, loc=(xcol, yy, z0 + 0.09),
                     mat=mats["stone_plain"], coll=coll, verts=10).parent = e
    # side columns
    for yy in (-tw / 2 + 0.5, -tw * 0.17, tw * 0.17, tw / 2 - 0.5):
        for sx in (-1, 1):
            cylinder(f"GateTower_ColS{sx}{yy:.1f}", radius=0.22, depth=H, loc=(sx * td * 0.22, yy, z0 + H / 2),
                     mat=mats["wood_red"], coll=coll, verts=10).parent = e
    # railings around base platform
    for side in ('W', 'E'):
        xx = (-1 if side == 'W' else 1) * (td / 2 + 0.6)
        for i in range(9):
            yy = -tw / 2 - 1.2 + i * (tw + 2.4) / 8
            box(f"GateTower_Rail{side}{i}", (0.12, 0.12, 1.05), (xx, yy, z0), mat=mats["wood_red"], coll=coll).parent = e
        box(f"GateTower_RailTop{side}", (0.1, tw + 2.6, 0.1), (xx, 0, z0 + 1.05), mat=mats["wood_red"], coll=coll).parent = e
    # walls / lattice around
    box(f"GateTower_Core", (td - 1.6, tw - 1.8, H - 0.1), (0, 0, z0 + 0.05), mat=mats["plaster_white"], coll=coll).parent = e
    for i in range(4):
        yy = -tw / 2 + 1.4 + i * (tw - 2.8) / 3
        lattice_window(f"GateTower_WinW{i}", -td / 2 + 0.32, -0.0, 0, 0, 0, e, mats, coll) if False else None
    # beams
    box(f"GateTower_BeamW", (0.26, tw + 0.8, 0.4), (-td / 2 + 0.4, 0, z0 + H - 0.2), mat=mats["wood_beam"], coll=coll).parent = e
    box(f"GateTower_BeamE", (0.26, tw + 0.8, 0.4), (td / 2 - 0.4, 0, z0 + H - 0.2), mat=mats["wood_beam"], coll=coll).parent = e
    # lower eave roof (double eave)
    eave1 = z0 + H + 0.1
    hip_roof("GateTower_Roof1", tw + 4.2, td + 4.2, 1.5, eave1, e, mats, coll, lift=0.5, rx_ratio=0.34,
             ornament=False, mat_tile=mats["roof_tile"])
    # upper storey
    H2 = 3.4
    z1 = eave1 + 1.15
    box("GateTower_UpperCore", (td - 1.0, tw - 3.4, H2), (0, 0, z1), mat=mats["plaster_white"], coll=coll).parent = e
    # upper columns & windows
    for i in range(5):
        yy = -tw / 2 + 1.9 + i * (tw - 3.8) / 4
        for sx in (-1, 1):
            cylinder(f"GateTower_UCol{sx}{i}", radius=0.2, depth=H2, loc=(sx * (td / 2 - 0.7), yy, z1 + H2 / 2),
                     mat=mats["wood_red"], coll=coll, verts=10).parent = e
    for sx in (-1, 1):
        for i in range(3):
            yy = (i - 1) * (tw - 4.2) * 0.3
            win = lattice_window(f"GateTower_UWin{sx}{i}", 0, 0, 0, min(1.7, (tw - 5) * 0.2), 1.25, e, mats, coll,
                                 rot_z=(math.pi / 2 if sx < 0 else -math.pi / 2))
            win.location = (sx * (td / 2 - 0.62), yy, z1 + 2.65)
    # top roof — 歇山-like hip roof
    eave2 = z1 + H2 + 0.15
    hip_roof("GateTower_Roof2", tw + 5.4, td + 5.0, 3.0, eave2, e, mats, coll, lift=0.65, rx_ratio=0.3,
             ornament=True, mat_tile=mats["roof_tile"])
    # plaque under upper eave
    signboard("GateTower_Plaque", "東水門", 0, 0, 0, e, mats, coll, w=2.6, h=0.9, size=0.62)
    pl = bpy.data.objects["GateTower_Plaque_E"]
    pl.location = (-(td / 2 + 0.4), 0, z1 + H2 - 0.25)
    pl.rotation_euler = (0, 0, -math.pi / 2)

    # side stair towers / 马面 bastions along wall
    for yy in (40, 56, 72, 88, -40, -58, -76, -94):
        box(f"Bastion_{yy}", (3.2, 4.0, 11.5), (wx - 5.6, yy, -2.5), mat=mats["city_brick"], coll=coll)
        box(f"BastionTop_{yy}", (3.4, 4.2, 0.25), (wx - 5.6, yy, 8.9), mat=mats["paving"], coll=coll)
    return coll
