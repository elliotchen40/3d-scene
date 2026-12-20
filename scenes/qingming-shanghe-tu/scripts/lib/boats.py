"""Northern Song Bian-river boats: grain barges (漕船), passenger/cargo boats, sampans."""
import math
import random
import bpy
from mathutils import Vector
from . import materials
from . import config as C
from .util import (get_coll, make_mesh, box, box_centered, cylinder, cyl_between, plane,
                   grid_surface, loft, empty, attach, beam_between)
from . import props

R = random.Random(909)


def _hull(name, L, B, depth, freeboard, rise, mat, coll, parent, draft=1.0):
    """Loft a flat-bottomed river hull, bow at +X."""
    nx = 26
    npts = 11
    sections = []
    for i in range(nx + 1):
        s = i / nx
        x = -L / 2 + L * s
        t = abs(2 * s - 1)  # 0 centre, 1 ends
        # blunt ends: leave a small transom at stern, pointed-ish bow
        endw = 0.42 if s < 0.5 else 0.22
        w = B / 2 * (1.0 - (t ** 3.2) * (1 - endw))
        zs = freeboard + rise * (t ** 2.6) + (0.18 if s < 0.5 else 0.30) * (t ** 3)
        zb = -draft + rise * 0.85 * (t ** 3.0)
        wb = w * 0.62
        ring = []
        # port gunwale -> down -> bottom -> up -> starboard gunwale
        prof = [(-1.0, 1.0), (-1.02, 0.62), (-0.94, 0.12), (-wb / w, 0.0),
                (0.0, -0.02), (wb / w, 0.0), (0.94, 0.12), (1.02, 0.62), (1.0, 1.0)]
        for px, pz in prof:
            if px == 0.0:
                ring.append((x, 0.0, zb - 0.02))
            else:
                # pz: 1 = sheer, 0 = bottom
                zz = zb + (zs - zb) * max(0.0, pz)
                if pz < 0.0:
                    zz = zb + pz * 0.15
                ring.append((x, px * w, zz))
        sections.append(ring)
    ob = loft(name + "_Hull", sections, coll=coll, mat=mat, smooth=True, closed_ring=False, flip=False)
    ob.parent = parent
    sol = ob.modifiers.new("Solidify", 'SOLIDIFY')
    sol.thickness = 0.07
    sol.offset = 1.0
    return ob


def _sheer_curve(L, freeboard, rise, s):
    t = abs(2 * s - 1)
    return freeboard + rise * (t ** 2.6) + (0.18 if s < 0.5 else 0.30) * (t ** 3)


def build_boat(name, loc, heading, kind, parent_coll, mats, mast='upright', loaded=True,
               moored=True, seed=0, scale=1.0, banner=None):
    """Create a boat at water level loc=(x,y,0). heading = rot_z (bow direction along local +X)."""
    rng = random.Random(seed or int(loc[0] * 7 + loc[1] * 13) + 5)
    if kind == 'cargo':
        L, B, depth, fb, rise, draft = 20.0, 4.8, 2.1, 0.78, 1.25, 1.05
        cabin_frac = (0.34, 0.78)  # front/back along length (0=bow,1=stern)
    elif kind == 'medium':
        L, B, depth, fb, rise, draft = 13.0, 3.3, 1.5, 0.62, 0.95, 0.85
        cabin_frac = (0.38, 0.76)
    else:
        L, B, depth, fb, rise, draft = 7.2, 1.9, 0.8, 0.42, 0.55, 0.45
        cabin_frac = (0.55, 0.82)
    L *= scale
    B *= scale

    root = empty(name, loc, (0, 0, heading), coll=parent_coll)
    root["boat"] = 1
    hull_mat = mats["boat_wood"]
    wood_brown = mats["wood_plank"]
    wood_dark = mats["wood_dark"]

    _hull(name, L, B, depth, fb, rise, hull_mat, parent_coll, root, draft=draft)

    # gunwale rails (护舷木) along both sheer lines
    for sy in (-1, 1):
        prev = None
        for k in range(21):
            s = k / 20
            x = -L / 2 + L * s
            t = abs(2 * s - 1)
            endw = 0.42 if s < 0.5 else 0.22
            w = B / 2 * (1.0 - (t ** 3.2) * (1 - endw))
            z = _sheer_curve(L, fb, rise, s)
            p = (x, sy * w, z + 0.03)
            if prev is not None:
                cyl_between(f"{name}_Rail{sy}_{k}", prev, p, 0.085 * scale, mat=wood_brown,
                            coll=parent_coll, verts=7).parent = root
            prev = p

    # deck / floor
    deck_z = fb - 0.05
    # deck planks fore and aft of cabin
    x_bow_deck = L / 2 - 2.6 * scale
    box(f"{name}_ForeDeck", (2.8 * scale, B * 0.72, 0.08), (L / 2 - 2.1 * scale, 0, deck_z),
        mat=wood_brown, coll=parent_coll).parent = root
    box(f"{name}_SternDeck", (3.0 * scale, B * 0.74, 0.08), (-L / 2 + 2.1 * scale, 0, deck_z + 0.15),
        mat=wood_brown, coll=parent_coll).parent = root

    # ---------------- cabin (arched mat canopy) ----------------
    x0 = L * (cabin_frac[0] - 0.5)
    x1 = L * (cabin_frac[1] - 0.5)
    cx = (x0 + x1) / 2
    clen = x1 - x0
    R_ = min(B * 0.42, 1.35 * scale)
    ch = R_ * 1.05
    zbase = deck_z + 0.18
    nx = 8
    na = 12

    def canopy_fn(u, v):
        xx = (u - 0.5) * clen
        ang = v * math.pi
        return (xx, math.cos(ang) * R_, math.sin(ang) * ch)
    can = grid_surface(f"{name}_Canopy", nx, na, canopy_fn, coll=parent_coll, mat=mats["mat_dark"], smooth=True)
    can.parent = root
    can.location = (cx, 0, zbase)
    # bamboo ribs of the canopy
    for k in range(int(clen / 0.85) + 1):
        xx = -clen / 2 + k * 0.85
        if xx > clen / 2:
            break
        prev = None
        for a in range(9):
            ang = math.pi * a / 8
            p = (cx + xx, math.cos(ang) * (R_ + 0.03), zbase + math.sin(ang) * (ch + 0.03))
            if prev is not None:
                cyl_between(f"{name}_CanRib{k}_{a}", prev, p, 0.03 * scale, mat=mats["mat_bamboo"],
                            coll=parent_coll, verts=5).parent = root
            prev = p
    # side walls of cabin below canopy (wood planks with small windows)
    for sy in (-1, 1):
        box(f"{name}_CabWall{sy}", (clen, 0.08, 0.85 * scale), (cx, sy * R_ * 0.98, deck_z + 0.05),
            mat=wood_brown, coll=parent_coll).parent = root
        # window openings: small frames
        for k in range(max(2, int(clen / 1.6))):
            wx = cx - clen / 2 + (k + 0.5) * clen / max(2, int(clen / 1.6))
            box(f"{name}_CabWin{sy}{k}", (0.55, 0.1, 0.42), (wx, sy * (R_ * 0.98 + 0.01), deck_z + 0.5),
                mat=wood_dark, coll=parent_coll).parent = root
            box(f"{name}_CabWinGlow{sy}{k}", (0.4, 0.11, 0.28), (wx, sy * (R_ * 0.98 + 0.02), deck_z + 0.57),
                mat=mats["window_glow"], coll=parent_coll).parent = root
    # cabin end walls
    for sx, xx in ((-1, x0), (1, x1)):
        box(f"{name}_CabEnd{sx}", (0.08, R_ * 1.8, 0.85 * scale), (xx, 0, deck_z + 0.05),
            mat=wood_brown, coll=parent_coll).parent = root

    # ---------------- mast ----------------
    mx = L * 0.12
    mh = (8.5 if kind == 'cargo' else 6.5 if kind == 'medium' else 3.6) * scale
    mast_r = 0.13 * scale if kind == 'cargo' else 0.09 * scale
    if mast == 'lowered':
        # mast base on a pivoting step, laid back over the cabin toward stern
        base = Vector((mx, 0, zbase + 0.25))
        ang = math.radians(-78)
        tip = base + Vector((math.cos(ang) * mh, 0, math.sin(ang) * mh))
        cyl_between(f"{name}_Mast", base, tip, mast_r, mat=wood_brown, coll=parent_coll, verts=10,
                    radius_end=mast_r * 0.62).parent = root
        # mast pivot forks
        for sy in (-1, 1):
            box(f"{name}_MastStep{sy}", (0.18, 0.1, 0.62), (mx, sy * 0.22 * scale, zbase + 0.05),
                mat=wood_dark, coll=parent_coll).parent = root
        # furled sail bundle along the lowered mast
        sm = base.lerp(tip, 0.55)
        cyl_between(f"{name}_SailBundle", base.lerp(tip, 0.18), base.lerp(tip, 0.82), 0.19 * scale,
                    mat=mats["cloth_cream"], coll=parent_coll, verts=8).parent = root
        # topping ropes
        cyl_between(f"{name}_StayA", tip, (-L / 2 + 1.0, 0, fb + 0.5 * scale), 0.022, mat=mats["cloth_brown"],
                    coll=parent_coll, verts=5).parent = root
    else:
        base = Vector((mx, 0, zbase + 0.1))
        top = Vector((mx + 0.3 * scale, 0, base.z + mh))
        cyl_between(f"{name}_Mast", base, top, mast_r, mat=wood_brown, coll=parent_coll, verts=10,
                    radius_end=mast_r * 0.55).parent = root
        # yard & furled sail
        yard_z = base.z + mh * 0.62
        cyl_between(f"{name}_Yard", (mx + 0.2, -B * 0.42, yard_z), (mx + 0.2, B * 0.42, yard_z), 0.055 * scale,
                    mat=wood_brown, coll=parent_coll, verts=7).parent = root
        cyl_between(f"{name}_SailFurled", (mx + 0.22, -B * 0.38, yard_z - 0.2), (mx + 0.22, B * 0.38, yard_z - 0.2),
                    0.16 * scale, mat=mats["cloth_cream"], coll=parent_coll, verts=8).parent = root
        # stays
        for target in [(L / 2 - 0.8, 0, fb + 0.4), (-L / 2 + 1.0, 0, fb + 0.4)]:
            cyl_between(f"{name}_Stay{target[0]:.1f}", top, target, 0.02, mat=mats["cloth_brown"],
                        coll=parent_coll, verts=5).parent = root
        for sy in (-1, 1):
            cyl_between(f"{name}_Shroud{sy}", (mx + 0.05, 0, base.z + mh * 0.72), (mx - 0.4, sy * B * 0.44, fb),
                        0.018, mat=mats["cloth_brown"], coll=parent_coll, verts=5).parent = root

    # ---------------- rudder + oars ----------------
    stern_x = -L / 2
    box(f"{name}_Rudder", (0.9 * scale, 0.07, 2.0 * scale), (stern_x - 0.35 * scale, 0, -0.4 * scale),
        mat=wood_brown, coll=parent_coll).parent = root
    cyl_between(f"{name}_RudderPost", (stern_x - 0.2 * scale, 0, -0.8 * scale), (stern_x - 0.2 * scale, 0, fb + 0.9 * scale),
                0.06 * scale, mat=wood_dark, coll=parent_coll, verts=7).parent = root
    beam_between(f"{name}_Tiller", (stern_x - 0.2 * scale, 0, fb + 0.8 * scale),
                 (stern_x - 0.2 * scale + 1.3 * scale, 0.25 * scale, fb + 1.05 * scale), 0.07, 0.07,
                 mat=wood_dark, coll=parent_coll, parent=root)
    # side oars resting
    for sy in (-1, 1):
        p1 = Vector((L * 0.18, sy * B * 0.48, fb + 0.45))
        p2 = Vector((-L * 0.22, sy * (B * 0.48 + 0.9), fb - 0.25))
        cyl_between(f"{name}_Oar{sy}", p1, p2, 0.055 * scale, mat=wood_brown, coll=parent_coll, verts=7).parent = root
        # blade
        d = (p2 - p1).normalized()
        cyl_between(f"{name}_OarBlade{sy}", p2, p2 + d * 1.1 * scale, 0.055 * scale, mat=wood_brown,
                    coll=parent_coll, verts=6, radius_end=0.14 * scale).parent = root
    # push poles (篙)
    for k in range(2):
        cyl_between(f"{name}_Pole{k}", (-L * 0.3 + k * 0.4, 0.5 * (k - 0.5), deck_z + 0.1),
                    (L * 0.05 + k * 0.4, 0.8 * (k - 0.5), fb + 0.55), 0.035 * scale,
                    mat=mats["mat_bamboo"], coll=parent_coll, verts=6).parent = root

    # ---------------- rope coil on foredeck ----------------
    fx = L / 2 - 2.0 * scale
    for k in range(4):
        # torus-like ring using 12 boxes
        pass
    cyl = cylinder(f"{name}_RopeCoil", radius=0.34 * scale, depth=0.22 * scale, loc=(fx, 0.0, deck_z + 0.16),
                   mat=mats["cloth_brown"], coll=parent_coll, verts=14)
    cyl.parent = root

    # ---------------- cargo ----------------
    if loaded and kind != 'small':
        # sacks on bow deck
        props.sack_pile(f"{name}_CargoF", L / 2 - 2.4 * scale, 0, deck_z + 0.05, 0, root, mats, parent_coll,
                        nx=2, ny=2, layers=2, seed=rng.randint(1, 999))
        props.sack_pile(f"{name}_CargoM", -L * 0.16, 0.4, deck_z + 0.05, 0.1, root, mats, parent_coll,
                        nx=1, ny=2, layers=2, seed=rng.randint(1, 999))
        if kind == 'cargo':
            props.jar_group(f"{name}_CargoJ", -L / 2 + 2.0 * scale, 0.3, deck_z + 0.22, 0, root, mats, parent_coll,
                            nx=2, ny=2, r=0.19 * scale, seed=rng.randint(1, 999))
            props.crate_stack(f"{name}_CargoC", L * 0.28, -0.6, deck_z + 0.04, 0.2, root, mats, parent_coll, nx=2, layers=1)

    # ---------------- gangplank + mooring ropes ----------------
    if moored:
        # gangplank from the more open side (local +Y) to quay
        bp = Vector((0, B / 2 - 0.1, fb))
        ang = rng.uniform(-0.1, 0.1)
        beam_between(f"{name}_Gangplank", (0.0, B / 2 + 0.1, fb + 0.05),
                     (0.0, B / 2 + 2.9, fb + 0.95), 0.42, 0.07, mat=wood_brown, coll=parent_coll, parent=root)
        # ropes: bow & stern catenary to imaginary bollards, computed in world space by caller? here local
        # simple sagging rope toward +Y side
        for rx, ry, rz, seg in [(L * 0.42, B * 0.12, fb + 0.35, 0), (-L * 0.40, B * 0.18, fb + 0.45, 1)]:
            prev = Vector((rx, ry, rz))
            for k in range(1, 7):
                t = k / 6
                p = Vector((rx * (1 - 0.2 * t), ry + t * (7.5 * scale), rz - 0.55 * t - 0.5 * math.sin(t * math.pi) + 0.55 * t))
                cyl_between(f"{name}_Rope{seg}_{k}", prev, p, 0.025, mat=mats["cloth_brown"], coll=parent_coll, verts=5).parent = root
                prev = p

    # banner / pennant on the mast top
    if banner:
        flags = props.wine_flag(f"{name}_Flag", 0, 0, 0, banner, root, mats, parent_coll,
                                pole_h=0.01, flag_w=0.45 * scale, flag_h=1.3 * scale, cloth=mats["banner_red"])
        fl_obj = flags[1]
        fl_obj.location = (0, 0, 0)

    return root


def add_moored_boats(coll, mats):
    """Place the flotilla around the Rainbow Bridge area."""
    boats = []
    # 1. large grain barge passing under the bridge (mast lowered) — heading east (+X)
    b = build_boat("Boat_PassingUnderBridge", (-17.5, -2.6, 0), 0.0, 'cargo', coll, mats,
                   mast='lowered', loaded=True, moored=False, seed=11)
    boats.append(("passing", b, 1.3, 0.9))
    # 2. moored barges on north bank (upstream and downstream of bridge)
    for i, (x, y, rot, seed) in enumerate([
        (-36, -7.9, 0.02, 21), (-56, -7.6, -0.03, 22), (12, -7.8, 0.04, 23),
        (31, -7.7, -0.02, 24), (50, -8.0, 0.03, 25), (-26, 7.6, math.pi + 0.03, 26),
        (-48, 7.8, math.pi - 0.02, 27), (14, 7.9, math.pi + 0.05, 28), (36, 7.7, math.pi, 29),
    ]):
        kind = 'cargo' if i % 2 == 0 else 'medium'
        b = build_boat(f"Boat_Moored_{i}", (x, y, 0), rot, kind, coll, mats,
                       mast=('lowered' if i == 6 else 'upright'), loaded=(i % 3 != 2), moored=True,
                       seed=seed)
        boats.append(("moored", b, 0.5 + (i % 3) * 0.2, 0.2 + (i % 2) * 0.25))
    # 3. small sampans near the quays and a mid-river one
    for i, (x, y, rot, seed) in enumerate([
        (-66, -9.0, 0.1, 31), (-8, 8.9, math.pi - 0.1, 32), (22, 9.1, math.pi, 33),
        (58, -9.3, 0.05, 34), (-42, 9.2, math.pi + 0.06, 35),
    ]):
        b = build_boat(f"Boat_Sampan_{i}", (x, y, 0), rot, 'small', coll, mats,
                       mast='upright', loaded=False, moored=True, seed=seed)
        boats.append(("small", b, 0.8, 0.15))
    # 4. a medium boat midstream further away
    b = build_boat("Boat_Midstream", (-84, 2.2, 0), 0.06, 'medium', coll, mats,
                   mast='upright', loaded=True, moored=False, seed=41)
    boats.append(("passing", b, 1.0, 0.6))
    return boats
