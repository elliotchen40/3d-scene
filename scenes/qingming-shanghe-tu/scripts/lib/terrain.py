"""Ground, Bian river, quays, streets, fields and distant terrain."""
import math
import random
import bpy
import bmesh
from . import materials
from .util import (get_coll, make_mesh, box, cylinder, cyl_between, plane, grid_surface, loft)
from . import config as C

R = random.Random(77)


def _h(x, y):
    return (math.sin(x * 0.071 + 1.3) * math.cos(y * 0.093 - 0.4) * 0.22
            + math.sin(x * 0.23 + y * 0.17) * 0.06)


def build_terrain():
    coll = get_coll("Terrain")
    mats = materials.MATS

    # --- land strips (south / north) -----------------------------------------
    for sign, nm in ((1, "South"), (-1, "North")):
        nx, ny = 110, 26
        x0, x1 = -260.0, 320.0
        y0, y1 = (C.QUAY_OUTER - 0.2, 220.0) if sign > 0 else (-220.0, -(C.QUAY_OUTER - 0.2))

        def fn(u, v, sign=sign):
            x = x0 + (x1 - x0) * u
            y = y0 + (y1 - y0) * v
            z = C.GROUND_Z + _h(x, y)
            # gentle rise away from the river
            z += max(0.0, abs(y) - 60) * 0.004
            return (x, y, z)
        grid_surface(f"Land_{nm}", nx, ny, fn, coll=coll, mat=mats["earth"])

        # quay strip paving
        plane(f"QuayTop_{nm}", 460, C.QUAY_OUTER - C.QUAY_INNER,
              loc=(30, sign * (C.QUAY_INNER + C.QUAY_OUTER) / 2, C.GROUND_Z + 0.03),
              mat=mats["stone_quay"], coll=coll)
        # street paving
        plane(f"Street_{nm}", 460, C.STREET_OUTER - C.STREET_INNER,
              loc=(30, sign * (C.STREET_INNER + C.STREET_OUTER) / 2, C.GROUND_Z + 0.05),
              mat=mats["street_dirt"], coll=coll)
        # street edge kerb towards shops
        box(f"Kerb_{nm}", (460, 0.28, 0.16), (30, sign * (C.STREET_OUTER - 0.14), C.GROUND_Z + 0.05),
            mat=mats["stone_plain"], coll=coll)
        # quay vertical stone face
        box(f"QuayWall_{nm}", (460, 0.9, 3.4), (30, sign * (C.QUAY_INNER - 0.2), -1.6),
            mat=mats["stone_quay"], coll=coll)
        # stone kerb at street/river side
        box(f"QuayKerb_{nm}", (460, 0.35, 0.22), (30, sign * (C.QUAY_INNER + 0.2), C.GROUND_Z),
            mat=mats["stone_plain"], coll=coll)

        # wooden pile posts along the quay face
        pile_mat = mats["wood_weathered"]
        for i in range(-90, 95):
            x = i * 2.4 + R.uniform(-0.25, 0.25)
            if abs(x) < 7.5:
                continue
            if R.random() < 0.12:
                continue
            h = R.uniform(0.5, 1.15)
            tilt = R.uniform(-0.05, 0.05)
            cylinder(f"Pile_{nm}_{i}", radius=R.uniform(0.11, 0.16), depth=3.4 + h,
                     loc=(x, sign * (C.QUAY_INNER - R.uniform(0.15, 0.45)), C.GROUND_Z - 1.5 + h / 2),
                     rot=(tilt, tilt * 0.6, 0), mat=pile_mat, coll=coll, verts=9)
        # mooring posts on quay
        for i in range(-40, 42):
            if R.random() < 0.35:
                continue
            x = i * 4.2 + R.uniform(-1, 1)
            if abs(x) < 8:
                continue
            cylinder(f"Bollard_{nm}_{i}", radius=0.14, depth=0.85,
                     loc=(x, sign * (C.QUAY_INNER + 0.55), C.GROUND_Z + 0.4),
                     rot=(R.uniform(-0.08, 0.08), R.uniform(-0.08, 0.08), 0),
                     mat=mats["wood_weathered"], coll=coll, verts=10)

    # --- river bed (dark, mostly hidden) --------------------------------------
    plane("RiverBed", 540, C.RIVER_HALF * 2 + 1.5, loc=(30, 0, C.BED_Z), mat=mats["riverbed"], coll=coll)

    # --- water surface --------------------------------------------------------
    water = plane("BianRiver", 540, C.RIVER_HALF * 2 + 0.6, loc=(30, 0, C.WATER_Z),
                  mat=mats["water"], coll=coll, subdiv_x=1, subdiv_y=1, smooth=True)
    water.name = "BianRiver_Water"

    # --- fields on the outskirts (west, both banks) ---------------------------
    field = mats["field_green"]
    earth = mats["earth"]
    for k, (cx, cy, w, d) in enumerate([
        (-150, 52, 34, 22), (-150, -52, 34, 22), (-108, 56, 30, 20), (-108, -56, 30, 20),
        (-190, 60, 40, 26), (-190, -60, 40, 26), (-70, 62, 26, 18), (-70, -62, 26, 18),
        (-160, 95, 46, 24), (-160, -95, 46, 24), (-95, 92, 28, 20), (-95, -92, 28, 20),
    ]):
        z = C.GROUND_Z + 0.06 + _h(cx, cy)
        plane(f"Field_{k}", w, d, loc=(cx, cy, z), mat=field, coll=coll)
        # furrow lines: thin raised strips
        rows = 7
        for r in range(rows):
            yy = cy - d / 2 + d * (r + 0.5) / rows
            box(f"Furrow_{k}_{r}", (w * 0.94, 0.22, 0.12), (cx, yy, z - 0.02), mat=earth, coll=coll)

    # --- patchwork of spring fields / fallow plots and orchards around the town ---
    RR = random.Random(515)
    field_mats = [mats["field_green"], mats["grass"], mats["grain"], mats["earth"], mats["field_green"]]
    k = 0
    for cx in range(-70, 180, 14):
        for sgn in (1, -1):
            for row in range(2):
                yy = sgn * (34 + row * 26 + RR.uniform(-4, 4))
                if RR.random() < 0.25:
                    continue
                if abs(cx) < 24 and row == 0:
                    continue
                w = RR.uniform(8, 18)
                d = RR.uniform(10, 20)
                z = C.GROUND_Z + 0.05 + _h(cx, yy)
                plane(f"Plot_{k}", w, d, loc=(cx + RR.uniform(-3, 3), yy, z),
                      mat=RR.choice(field_mats), coll=coll)
                k += 1
    # low field ridges / paths between plots
    for i in range(40):
        xx = RR.uniform(-80, 180)
        yy = RR.choice((-1, 1)) * RR.uniform(30, 80)
        plane(f"PlotRidge_{i}", RR.uniform(10, 26), 0.45, loc=(xx, yy, C.GROUND_Z + 0.075),
              mat=earth, coll=coll)

    # --- distant terrain with low hills --------------------------------------
    def far_fn(u, v):
        x = -1200 + 2400 * u
        y = -1200 + 2400 * v
        r = min(1.0, math.hypot(x, y + 60) / 900.0)
        hill = 0.0
        if r > 0.35:
            ridge = (math.sin(x * 0.004 + 1.2) * 0.5 + 0.5) * (math.sin(y * 0.005 - 0.7) * 0.5 + 0.5)
            hill = ridge * 70.0 * ((r - 0.35) / 0.65) ** 2
        z = C.GROUND_Z - 0.15 + hill
        # keep the Bian river corridor open: dip far terrain below the water surface
        t = min(1.0, max(0.0, (abs(y) - 18.0) / 34.0))
        t = t * t * (3 - 2 * t)
        z = -8.0 + (z + 8.0) * t
        return (x, y, z)
    grid_surface("FarTerrain", 64, 64, far_fn, coll=coll, mat=mats["grass"])

    return coll
