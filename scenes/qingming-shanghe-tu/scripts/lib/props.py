"""Street-market props: umbrellas, stalls, goods, carts, jars, fences, smoke, flags."""
import math
import random
import bpy
from mathutils import Vector, Matrix
from . import materials
from . import config as C
from .util import (get_coll, make_mesh, box, box_centered, cylinder, cyl_between, plane,
                   grid_surface, loft, empty, attach, beam_between, text_mesh, add_bevel)

R = random.Random(555)


def _rng(seed):
    return random.Random(seed)


# ---------------------------------------------------------------- containers
def jar(name, loc, r, parent, mats, coll, mat=None, h=None, seal=True, rot_z=0.0):
    mat = mat or mats["pottery_brown"]
    h = h or r * 2.6
    e = empty(name, loc, (0, 0, rot_z), coll=coll, parent=parent)
    prof = [(0.0, r * 0.6), (0.1 * h, r * 0.85), (0.38 * h, r), (0.62 * h, r * 0.96),
            (0.82 * h, r * 0.72), (0.92 * h, r * 0.5), (0.98 * h, r * 0.55), (h, r * 0.62)]
    n = 12
    rings = []
    for z, rad in prof:
        rings.append([(math.cos(2 * math.pi * i / n) * rad, math.sin(2 * math.pi * i / n) * rad, z) for i in range(n)])
    ob = loft(name + "_Body", rings, coll=coll, mat=mat, smooth=True, closed_ring=True, cap=True)
    ob.parent = e
    if seal:
        # cloth/felt cover tied over the mouth with rope
        cylinder(name + "_Seal", radius=r * 0.66, depth=0.06, loc=(0, 0, h + 0.01),
                 radius_top=r * 0.58, mat=mats["cloth_cream"] if mat is not None else mats["cloth_cream"],
                 coll=coll, verts=12).parent = e
        cylinder(name + "_Rope", radius=r * 0.64, depth=0.03, loc=(0, 0, h - 0.03),
                 mat=mats["cloth_brown"], coll=coll, verts=12).parent = e
    return e


def basket(name, loc, r, depth, parent, mats, coll, mat=None, filled=True, fill_mat=None):
    mat = mat or mats["mat_bamboo"]
    e = empty(name, loc, (0, 0, 0), coll=coll, parent=parent)
    n = 12
    prof = [(0.0, r * 0.82), (depth * 0.8, r), (depth, r * 1.03), (depth * 0.96, r * 0.9)]
    rings = []
    for z, rad in prof:
        rings.append([(math.cos(2 * math.pi * i / n) * rad, math.sin(2 * math.pi * i / n) * rad, z) for i in range(n)])
    ob = loft(name + "_Body", rings, coll=coll, mat=mat, smooth=True, closed_ring=True, cap=True)
    ob.parent = e
    if filled:
        cylinder(name + "_Fill", radius=r * 0.92, depth=depth * 0.5, loc=(0, 0, depth * 0.5),
                 mat=fill_mat or mats["pottery_cream"], coll=coll, verts=12).parent = e
    return e


def barrel(name, loc, r, h, parent, mats, coll, rot=(0, 0, 0)):
    e = empty(name, loc, rot, coll=coll, parent=parent)
    n = 12
    prof = [(0.0, r * 0.82), (h * 0.2, r * 0.94), (h * 0.5, r), (h * 0.8, r * 0.94), (h, r * 0.82)]
    rings = []
    for z, rad in prof:
        rings.append([(math.cos(2 * math.pi * i / n) * rad, math.sin(2 * math.pi * i / n) * rad, z) for i in range(n)])
    ob = loft(name + "_Staves", rings, coll=coll, mat=mats["wood_plank"], smooth=True, closed_ring=True, cap=True)
    ob.parent = e
    for zf in (0.16, 0.5, 0.84):
        cylinder(name + f"_Hoop{zf}", radius=r + 0.02, depth=0.05, loc=(0, 0, h * zf),
                 mat=mats["iron_dark"], coll=coll, verts=14).parent = e
    return e


def sack(name, loc, rot, parent, mats, coll, size=(0.9, 0.52, 0.28), mat=None):
    mat = mat or mats["cloth_burlap"]
    s = box(name, size, (0, 0, 0), mat=mat, coll=coll, bevel=0.09, bevel_seg=2)
    s.parent = parent
    s.location = loc
    s.rotation_euler = rot
    # slight pillow bulge by scaling mesh middle vertices? kept simple with bevel
    return s


def crate(name, loc, rot, size, parent, mats, coll, mat=None):
    mat = mat or mats["wood_plank"]
    e = empty(name, loc, rot, coll=coll, parent=parent)
    w, d, h = size
    # outline frame + slats
    box(name + "_Base", (w, d, 0.06), (0, 0, 0), mat=mat, coll=coll).parent = e
    for i in range(3):
        box(name + f"_Side{i}", (w * 0.93, 0.03, h * 0.28), (0, d / 2 * (1 if i != 1 else -1), h * (0.08 + i * 0.3)),
            mat=mat, coll=coll).parent = e
        box(name + f"_SideB{i}", (0.03, d * 0.93, h * 0.28), (w / 2 * (1 if i != 1 else -1), 0, h * (0.08 + i * 0.3)),
            mat=mat, coll=coll).parent = e
    box(name + "_Top", (w, d, 0.05), (0, 0, h - 0.05), mat=mat, coll=coll).parent = e
    return e


def cloth_bolts(name, loc, parent, mats, coll, rng, n=4):
    e = empty(name, loc, (0, 0, 0), coll=coll, parent=parent)
    for i in range(n):
        m = mats[rng.choice(["cloth_red", "cloth_blue", "cloth_cream", "cloth_indigo", "cloth_ochre"])]
        cylinder(f"{name}_B{i}", radius=0.09, depth=1.3, loc=(i * 0.21, rng.uniform(-0.05, 0.05), 0.09 + 0.0),
                 rot=(0, math.pi / 2, rng.uniform(-0.06, 0.06)), mat=m, coll=coll, verts=10).parent = e
    return e


# ---------------------------------------------------------------- umbrellas / stalls
def umbrella(name, x, y, z, parent, mats, coll=None, diameter=2.5, pole_h=2.85,
             mat_cloth=None, rot_z=0.0, slight_tilt=0.05):
    mat_cloth = mat_cloth or mats["awning_stripe"]
    e = empty(name, (x, y, z), (0, 0, rot_z), coll=coll, parent=parent)
    # pole
    cylinder(name + "_Pole", radius=0.045, depth=pole_h, loc=(0, 0, pole_h / 2), mat=mats["wood_weathered"],
             coll=coll, verts=8).parent = e
    # canopy: shallow cone with ribbed scallops
    rad = diameter / 2.0
    n = 24
    rings = 4
    verts = [(0, 0, pole_h + 0.16)]
    for j in range(1, rings + 1):
        rr = rad * j / rings
        for i in range(n):
            a = 2 * math.pi * i / n
            zz = pole_h + 0.16 - (rr / rad) ** 1.25 * 0.62 - 0.05 * math.sin(a * 12) * (j / rings)
            verts.append((math.cos(a) * rr, math.sin(a) * rr, zz))
    faces = []
    for i in range(n):
        faces.append((0, 1 + i, 1 + (i + 1) % n))
    for j in range(rings - 1):
        base = 1 + j * n
        nxt = 1 + (j + 1) * n
        for i in range(n):
            faces.append((base + i, nxt + i, nxt + (i + 1) % n, base + (i + 1) % n))
    can = make_mesh(name + "_Canopy", verts, faces, coll=coll, mat=mat_cloth, smooth=True)
    can.parent = e
    # underside ribs (bamboo)
    for i in range(0, n, 2):
        a = 2 * math.pi * i / n
        p1 = (0, 0, pole_h - 0.05)
        p2 = (math.cos(a) * rad * 0.96, math.sin(a) * rad * 0.96, pole_h - 0.5)
        cyl_between(f"{name}_Rib{i}", p1, p2, 0.018, mat=mats["wood_weathered"], coll=coll, verts=5).parent = e
    return e


def stall_table(name, x, y, z, rot_z, parent, mats, coll, w=1.5, d=0.85, h=0.76, cloth=None, goods_seed=0):
    rng = _rng(goods_seed or int(x * 31 + y * 17))
    e = empty(name, (x, y, z), (0, 0, rot_z), coll=coll, parent=parent)
    box(name + "_Top", (w, d, 0.07), (0, 0, h - 0.07), mat=mats["wood_plank"], coll=coll, bevel=0.02).parent = e
    for sx in (-1, 1):
        for sy in (-1, 1):
            box(f"{name}_Leg{sx}{sy}", (0.06, 0.06, h - 0.07), (sx * (w / 2 - 0.08), sy * (d / 2 - 0.08), 0),
                mat=mats["wood_dark"], coll=coll).parent = e
    if cloth:
        # draped cloth over front
        def fn(u, v):
            return ((u - 0.5) * w, 0.01 * math.sin(u * 8), -v * 0.6)
        cl = grid_surface(name + "_Drape", 6, 3, fn, coll=coll, mat=cloth, smooth=True)
        cl.parent = e
        cl.location = (0, d / 2 + 0.01, h)
    _table_goods(rng, name, e, mats, coll, w, d, h)
    return e


def _table_goods(rng, name, e, mats, coll, w, d, h):
    x = -w / 2 + 0.18
    while x < w / 2 - 0.15:
        kind = rng.choice(['jar', 'bowl', 'basket', 'cloth', 'buns', 'tools', 'cakes'])
        if kind == 'jar':
            jar(f"{name}_Jar{x:.2f}", (x, rng.uniform(-0.12, 0.12), h), rng.uniform(0.09, 0.13),
                e, mats, coll, mat=rng.choice([mats['pottery_brown'], mats['pottery_black'], mats['pottery_celadon']]), seal=(rng.random() < 0.4))
            x += 0.36
        elif kind == 'bowl':
            for k in range(3):
                cylinder(f"{name}_Bowl{x:.2f}_{k}", radius=0.09, depth=0.05,
                         loc=(x + rng.uniform(-0.03, 0.03), rng.uniform(-0.1, 0.1), h + 0.02 + 0.055 * k),
                         radius_top=0.11, mat=rng.choice([mats['pottery_cream'], mats['pottery_celadon']]),
                         coll=coll, verts=12).parent = e
            x += 0.3
        elif kind == 'basket':
            basket(f"{name}_Bas{x:.2f}", (x, 0, h), 0.16, 0.16, e, mats, coll,
                   fill_mat=rng.choice([mats['grain'], mats['pottery_cream'], mats['cloth_ochre']]))
            x += 0.42
        elif kind == 'cloth':
            cloth_bolts(f"{name}_CB{x:.2f}", (x - 0.15, 0, h), e, mats, coll, rng, n=2)
            x += 0.55
        elif kind == 'buns':
            from .util import uv_sphere
            for k in range(4):
                uv_sphere(f"{name}_Bun{x:.2f}_{k}", radius=0.065,
                          loc=(x + rng.uniform(-0.08, 0.08), rng.uniform(-0.1, 0.1), h + 0.06),
                          scale=(1, 1, 0.75), mat=mats['pottery_cream'], coll=coll, segments=8, rings=6, parent=e)
            x += 0.3
        elif kind == 'tools':
            for k in range(3):
                box(f"{name}_Tool{x:.2f}_{k}", (0.3, 0.05, 0.035), (x, -0.15 + k * 0.12, h + 0.02),
                    rot=(0, 0, rng.uniform(-0.2, 0.2)), mat=mats["iron_dark"], coll=coll).parent = e
            x += 0.4
        else:
            for k in range(3):
                cylinder(f"{name}_Cake{x:.2f}_{k}", radius=0.1, depth=0.04,
                         loc=(x + rng.uniform(-0.02, 0.02), rng.uniform(-0.12, 0.12), h + 0.02 + 0.045 * k),
                         mat=mats["pottery_cream"], coll=coll, verts=12).parent = e
            x += 0.34


# ---------------------------------------------------------------- goods piles
def sack_pile(name, x, y, z, rot_z, parent, mats, coll, nx=3, ny=2, layers=5, seed=1):
    rng = _rng(seed)
    e = empty(name, (x, y, z), (0, 0, rot_z), coll=coll, parent=parent)
    sw, sd, sh = 0.92, 0.5, 0.3
    for l in range(layers):
        nxi = nx - (l % 2) * 0
        for i in range(nx):
            for j in range(ny):
                if l == layers - 1 and rng.random() < 0.35:
                    continue
                xx = (i - (nx - 1) / 2) * (sw * 0.98) + rng.uniform(-0.04, 0.04) + (l % 2) * sw * 0.22
                yy = (j - (ny - 1) / 2) * (sd * 1.02) + rng.uniform(-0.03, 0.03)
                zz = l * sh * 0.82 + 0.02
                sack(f"{name}_S{l}_{i}_{j}", (xx, yy, zz), (rng.uniform(-0.06, 0.06), rng.uniform(-0.05, 0.05),
                                                             rng.uniform(-0.12, 0.12)),
                     e, mats, coll, size=(sw, sd, sh))
    return e


def jar_group(name, x, y, z, rot_z, parent, mats, coll, nx=3, ny=2, r=0.19, seed=2, mat=None):
    rng = _rng(seed)
    e = empty(name, (x, y, z), (0, 0, rot_z), coll=coll, parent=parent)
    for i in range(nx):
        for j in range(ny):
            if rng.random() < 0.08:
                continue
            jar(f"{name}_J{i}_{j}", ((i - (nx - 1) / 2) * r * 2.35, (j - (ny - 1) / 2) * r * 2.35, 0),
                r * rng.uniform(0.92, 1.1), e, mats, coll,
                mat=mat or rng.choice([mats["pottery_brown"], mats["pottery_black"], mats["pottery_brown"]]),
                rot_z=rng.uniform(0, 6))
    return e


def crate_stack(name, x, y, z, rot_z, parent, mats, coll, nx=2, layers=2, seed=3):
    rng = _rng(seed)
    e = empty(name, (x, y, z), (0, 0, rot_z), coll=coll, parent=parent)
    sz = (0.82, 0.52, 0.5)
    for l in range(layers):
        for i in range(nx - l):
            crate(f"{name}_C{l}_{i}", ((i - (nx - 1) / 2 + l * 0.5) * 0.9, rng.uniform(-0.03, 0.03), l * 0.5),
                  (0, 0, rng.uniform(-0.1, 0.1)), sz, e, mats, coll)
    return e


def fence(name, p1, p2, parent, mats, coll, h=1.1, spacing=1.0):
    """Rustic wooden fence between two points."""
    p1 = Vector(p1)
    p2 = Vector(p2)
    d = p2 - p1
    L = d.length
    n = max(1, int(L / spacing))
    e = empty(name, (p1.x, p1.y, p1.z), (0, 0, math.atan2(d.y, d.x)), coll=coll, parent=parent)
    for i in range(n + 1):
        xx = L * i / n
        box(f"{name}_Post{i}", (0.07, 0.07, h + 0.05), (xx, 0, 0), mat=mats["wood_weathered"], coll=coll).parent = e
    for zz in (h * 0.35, h * 0.8):
        box(f"{name}_Rail{zz:.2f}", (L, 0.045, 0.07), (L / 2, 0, zz), mat=mats["wood_weathered"], coll=coll).parent = e
    return e


def well(name, x, y, z, parent, mats, coll):
    e = empty(name, (x, y, z), (0, 0, 0), coll=coll, parent=parent)
    # stone ring
    n = 16
    for i in range(n):
        a = 2 * math.pi * i / n
        box(f"{name}_Stone{i}", (0.42, 0.28, 0.62), (math.cos(a) * 0.55, math.sin(a) * 0.55, 0),
            rot=(0, 0, a + math.pi / 2), mat=mats["stone_plain"], coll=coll).parent = e
    # dark water inside
    cylinder(name + "_Water", radius=0.42, depth=0.05, loc=(0, 0, 0.12), mat=mats["water"], coll=coll, verts=16).parent = e
    # winch frame
    for sx in (-1, 1):
        box(f"{name}_Post{sx}", (0.1, 0.1, 1.9), (sx * 0.78, 0, 0), mat=mats["wood_weathered"], coll=coll).parent = e
    cylinder(name + "_Roller", radius=0.1, depth=1.7, loc=(0, 0, 1.55), rot=(0, math.pi / 2, 0),
             mat=mats["wood_weathered"], coll=coll, verts=10).parent = e
    cylinder(name + "_Rope", radius=0.02, depth=1.3, loc=(0.05, 0.05, 1.0),
             mat=mats["cloth_brown"], coll=coll, verts=6).parent = e
    # bucket
    barrel(name + "_Bucket", (0.05, 0.05, 0.35), 0.15, 0.3, e, mats, coll)
    return e


def stove(name, x, y, z, rot_z, parent, mats, coll):
    """Outdoor cooking stove with iron pot + fire glow."""
    e = empty(name, (x, y, z), (0, 0, rot_z), coll=coll, parent=parent)
    box(name + "_Body", (1.25, 0.8, 0.72), (0, 0, 0), mat=mats["stone_quay"], coll=coll, bevel=0.03).parent = e
    # fire hole
    box(name + "_Fire", (0.5, 0.06, 0.32), (0, 0.41, 0.16), mat=mats["hearth_glow"], coll=coll).parent = e
    # pot
    cylinder(name + "_Pot", radius=0.3, depth=0.16, loc=(0, 0, 0.78), mat=mats["iron_dark"], coll=coll, verts=16).parent = e
    cylinder(name + "_Lid", radius=0.26, depth=0.1, loc=(0, 0, 0.9), radius_top=0.12, mat=mats["iron_dark"], coll=coll, verts=16).parent = e
    # side table with bowls
    box(name + "_Shelf", (0.9, 0.5, 0.04), (1.0, 0, 0.72), mat=mats["wood_plank"], coll=coll).parent = e
    for sx in (0.62, 1.38):
        box(f"{name}_ShelfLeg{sx}", (0.05, 0.05, 0.72), (sx, 0, 0), mat=mats["wood_dark"], coll=coll).parent = e
    for i in range(3):
        cylinder(f"{name}_Bowl{i}", radius=0.085, depth=0.05, loc=(0.8 + i * 0.2, 0.05 * i, 0.79),
                 radius_top=0.1, mat=mats["pottery_cream"], coll=coll, verts=10).parent = e
    # firewood
    for i in range(4):
        cylinder(f"{name}_Wood{i}", radius=0.05, depth=0.6, loc=(-0.9, -0.2 + i * 0.11, 0.06),
                 rot=(0, math.pi / 2, 0.1 * i), mat=mats["wood_weathered"], coll=coll, verts=7).parent = e
    return e


def smoke_plume(name, x, y, z, parent, mats, coll, height=5.0, seed=4):
    """Soft billboard smoke made of stacked translucent quads (no volume render cost)."""
    rng = _rng(seed)
    mat = bpy.data.materials.get("smoke_mat")
    if mat is None:
        mat = bpy.data.materials.new("smoke_mat")
        mat.use_nodes = True
        nt = mat.node_tree
        for n in list(nt.nodes):
            nt.nodes.remove(n)
        out = nt.nodes.new('ShaderNodeOutputMaterial')
        mix = nt.nodes.new('ShaderNodeMixShader')
        trans = nt.nodes.new('ShaderNodeBsdfTransparent')
        bsdf = nt.nodes.new('ShaderNodeBsdfDiffuse')
        bsdf.inputs['Color'].default_value = (0.62, 0.6, 0.55, 1)
        noise = nt.nodes.new('ShaderNodeTexNoise')
        noise.inputs['Scale'].default_value = 1.8
        noise.inputs['Detail'].default_value = 5.0
        tc = nt.nodes.new('ShaderNodeTexCoord')
        nt.links.new(tc.outputs['Object'], noise.inputs['Vector'])
        ramp = nt.nodes.new('ShaderNodeValToRGB')
        ramp.color_ramp.elements[0].position = 0.48
        ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
        ramp.color_ramp.elements[1].position = 0.86
        ramp.color_ramp.elements[1].color = (1, 1, 1, 1)
        nt.links.new(noise.outputs['Fac'], ramp.inputs['Fac'])
        opac = nt.nodes.new('ShaderNodeMath')
        opac.operation = 'MULTIPLY'
        opac.inputs[1].default_value = 0.38
        nt.links.new(ramp.outputs['Color'], opac.inputs[0])
        nt.links.new(opac.outputs[0], mix.inputs['Fac'])
        nt.links.new(trans.outputs['BSDF'], mix.inputs[1])
        nt.links.new(bsdf.outputs['BSDF'], mix.inputs[2])
        nt.links.new(mix.outputs['Shader'], out.inputs['Surface'])
        mat.blend_method = 'BLEND'
        try:
            mat.shadow_method = 'NONE'
        except Exception:
            pass
        mat.use_backface_culling = False
    e = empty(name, (x, y, z), (0, 0, 0), coll=coll, parent=parent)
    n = 6
    for i in range(n):
        t = i / (n - 1)
        size = 0.7 + t * 2.6
        p = plane(f"{name}_Card{i}", size, size, loc=(rng.uniform(-0.2, 0.2) + t * 0.5, rng.uniform(-0.15, 0.15) + t * 0.2,
                                                      t * height),
                  rot=(math.radians(90), 0, rng.uniform(0, 3)), mat=mat, coll=coll, subdiv_x=1, subdiv_y=1)
        p.parent = e
    return e


# ---------------------------------------------------------------- vehicles
def wheel(name, loc, radius, thickness, parent, mats, coll, rot_x=0.0):
    """Spoked wooden wheel with iron rim; axis along Y (wheel rolls along X)."""
    e = empty(name, loc, (rot_x, 0, 0), coll=coll, parent=parent)
    # rim as torus via bmesh-ish: build ring of boxes
    n = 20
    for i in range(n):
        a = 2 * math.pi * i / n
        b = box(f"{name}_Rim{i}", (thickness, 2 * math.pi * radius / n * 1.05, 0.1),
                (math.cos(a) * radius, 0, math.sin(a) * radius),
                rot=(0, -a + math.pi / 2, 0), mat=mats["wood_dark"], coll=coll)
        b.parent = e
    # iron tyre ring
    for i in range(n):
        a = 2 * math.pi * i / n
        b = box(f"{name}_Tyre{i}", (thickness + 0.03, 2 * math.pi * (radius + 0.045) / n * 1.05, 0.045),
                (math.cos(a) * (radius + 0.03), 0, math.sin(a) * (radius + 0.03)),
                rot=(0, -a + math.pi / 2, 0), mat=mats["iron_dark"], coll=coll)
        b.parent = e
    # hub
    cylinder(name + "_Hub", radius=0.14, depth=thickness + 0.25, loc=(0, 0, 0), rot=(math.pi / 2, 0, 0),
             mat=mats["wood_dark"], coll=coll, verts=12).parent = e
    # spokes
    for i in range(10):
        a = 2 * math.pi * i / 10
        cyl_between(f"{name}_Spoke{i}", (0, 0, 0), (math.cos(a) * radius * 0.96, 0, math.sin(a) * radius * 0.96),
                    0.035, mat=mats["wood_weathered"], coll=coll, verts=6).parent = e
    return e


def cart_taiping(name, loc, rot_z, parent, mats, coll, loaded=True):
    """太平车: large box cart, two big wheels, forward shaft poles."""
    e = empty(name, loc, (0, 0, rot_z), coll=coll, parent=parent)
    # body: open-top box 3.2 x 1.9 x 0.85 raised on axle
    bw, bd, bh = 3.0, 1.85, 0.8
    bz = 0.86
    box(name + "_Floor", (bw, bd, 0.1), (0, 0, bz), mat=mats["wood_plank"], coll=coll).parent = e
    for sy in (-1, 1):
        box(f"{name}_Side{sy}", (bw, 0.08, bh), (0, sy * bd / 2, bz + 0.1), mat=mats["wood_plank"], coll=coll).parent = e
        for k in range(4):
            box(f"{name}_Rib{sy}{k}", (0.08, 0.12, bh), (-bw / 2 + 0.3 + k * (bw - 0.6) / 3, sy * (bd / 2 + 0.05), bz + 0.1),
                mat=mats["wood_dark"], coll=coll).parent = e
    for sx in (-1, 1):
        box(f"{name}_End{sx}", (0.08, bd, bh), (sx * bw / 2, 0, bz + 0.1), mat=mats["wood_plank"], coll=coll).parent = e
    # axle
    cylinder(name + "_Axle", radius=0.08, depth=bd + 0.9, loc=(0.2, 0, 0.85), rot=(math.pi / 2, 0, 0),
             mat=mats["wood_dark"], coll=coll, verts=10).parent = e
    # wheels
    for sy in (-1, 1):
        wheel(f"{name}_Wheel{sy}", (0.2, sy * (bd / 2 + 0.28), 0.85), 0.85, 0.14, e, mats, coll)
    # shafts projecting forward (+X)
    for sy in (-1, 1):
        beam_between(f"{name}_Shaft{sy}", (bw / 2, sy * 0.45, 0.9), (bw / 2 + 2.2, sy * 0.35, 1.18), 0.1, 0.1,
                     mat=mats["wood_weathered"], coll=coll, parent=e)
    # rear props / legs
    for sy in (-1, 1):
        box(f"{name}_Leg{sy}", (0.1, 0.1, 0.85), (-bw / 2 + 0.15, sy * 0.6, 0), mat=mats["wood_weathered"], coll=coll).parent = e
    if loaded:
        sack_pile(name + "_Load", 0.0, 0.0, bz + 0.15, 0.0, e, mats, coll, nx=3, ny=3, layers=3, seed=7)
    return e


def cart_onewheel(name, loc, rot_z, parent, mats, coll):
    e = empty(name, loc, (0, 0, rot_z), coll=coll, parent=parent)
    box(name + "_Bed", (1.5, 0.75, 0.12), (0.1, 0, 0.55), mat=mats["wood_plank"], coll=coll).parent = e
    box(name + "_SideL", (1.4, 0.06, 0.3), (0.1, 0.38, 0.67), mat=mats["wood_plank"], coll=coll).parent = e
    box(name + "_SideR", (1.4, 0.06, 0.3), (0.1, -0.38, 0.67), mat=mats["wood_plank"], coll=coll).parent = e
    wheel(name + "_Wheel", (0.15, 0, 0.42), 0.42, 0.1, e, mats, coll)
    for sy in (-1, 1):
        beam_between(f"{name}_Shaft{sy}", (0.75, sy * 0.28, 0.6), (2.0, sy * 0.22, 0.75), 0.06, 0.06,
                     mat=mats["wood_weathered"], coll=coll, parent=e)
    sack(name + "_Sack", (0.05, 0.0, 0.67), (0, 0.05, 0.2), e, mats, coll, size=(0.8, 0.48, 0.26))
    return e


def sedan_chair(name, loc, rot_z, parent, mats, coll, cloth_mat=None):
    """Empty sedan chair resting on the ground."""
    cloth_mat = cloth_mat or mats["cloth_blue"]
    e = empty(name, loc, (0, 0, rot_z), coll=coll, parent=parent)
    # legs / frame
    bw, bd, bh = 1.0, 0.85, 0.95
    for sx in (-1, 1):
        for sy in (-1, 1):
            box(f"{name}_Leg{sx}{sy}", (0.07, 0.07, 0.45), (sx * bw * 0.42, sy * bd * 0.42, 0), mat=mats["wood_dark"], coll=coll).parent = e
    box(name + "_Seat", (bw, bd, 0.1), (0, 0, 0.45), mat=mats["wood_plank"], coll=coll).parent = e
    # enclosure: cloth + frame
    for sx in (-1, 1):
        box(f"{name}_Post{sx}", (0.07, 0.07, 0.85), (sx * bw * 0.42, bd * 0.42, 0.55), mat=mats["wood_dark"], coll=coll).parent = e
    box(name + "_Back", (bw, 0.05, 0.85), (0, -bd * 0.42, 0.55), mat=cloth_mat, coll=coll).parent = e
    box(name + "_SideA", (0.05, bd, 0.6), (bw * 0.42, 0, 0.65), mat=cloth_mat, coll=coll).parent = e
    box(name + "_SideB", (0.05, bd, 0.6), (-bw * 0.42, 0, 0.65), mat=cloth_mat, coll=coll).parent = e
    # roof
    box(name + "_Roof", (bw * 1.15, bd * 1.1, 0.08), (0, 0, 1.38), mat=mats["cloth_indigo"], coll=coll).parent = e
    cylinder(name + "_RoofTop", radius=0.12, depth=0.18, loc=(0, 0, 1.5), mat=mats["wood_dark"], coll=coll, verts=10).parent = e
    # carrying poles
    for sy in (-1, 1):
        beam_between(f"{name}_Pole{sy}", (-1.5, sy * bd * 0.55, 1.15), (1.6, sy * bd * 0.55, 1.15), 0.06, 0.06,
                     mat=mats["wood_beam"], coll=coll, parent=e)
    # small willow twig stuck on top (清明插柳 custom)
    cyl_between(name + "_Twig", (0.1, 0.1, 1.5), (0.35, 0.25, 2.05), 0.02, mat=mats["leaf_willow"], coll=coll, verts=5).parent = e
    return e


# ---------------------------------------------------------------- flags
def wine_flag(name, x, y, z, text, parent, mats, coll, pole_h=7.5, cloth=None, text_mat=None,
              flag_w=0.62, flag_h=2.6, rot_z=0.0, rows=1):
    """Tall pole with a vertical silk banner (酒旗/招子) that can be animated by wind."""
    e = empty(name, (x, y, z), (0, 0, rot_z), coll=coll, parent=parent)
    cylinder(name + "_Pole", radius=0.07, depth=pole_h, loc=(0, 0, pole_h / 2), mat=mats["wood_weathered"],
             coll=coll, verts=8).parent = e
    # small cross arm
    cylinder(name + "_Arm", radius=0.035, depth=0.95, loc=(0.42, 0, pole_h - 0.35),
             rot=(0, math.pi / 2, 0), mat=mats["wood_weathered"], coll=coll, verts=7).parent = e
    cloth = cloth or mats["banner_silk"]
    text_mat = text_mat or mats["black_lacquer"]
    nx, ny = 10, 14

    def fn(u, v):
        xx = (u - 0.5) * flag_w
        yy = 0.06 * math.sin(u * math.pi * 2 + v * 3) * (0.3 + v)
        zz = -(v * flag_h)
        return (xx, yy, zz)
    fl = grid_surface(name + "_Cloth", nx, ny, fn, coll=coll, mat=cloth, smooth=True)
    fl.parent = e
    fl.location = (0.0, 0.0, pole_h - 0.4)
    # characters
    if text:
        n = len(text)
        fs = min(flag_w * 0.72, flag_h / max(1, n) * 0.78)
        for i, ch in enumerate(text):
            t = text_mesh(f"{name}_Ch{i}", ch, C.FONT_SERIF, size=fs, extrude=0.006,
                          loc=(0, 0.07, -flag_h * (i + 0.5) / n), rot=(math.pi / 2, 0, 0),
                          mat=text_mat, coll=coll)
            t.parent = fl
    # tassels at arm ends
    for sx in (-0.75, 0.85):
        cylinder(f"{name}_Tassel{sx}", radius=0.03, depth=0.42, loc=(sx, 0, pole_h - 0.72),
                 mat=cloth, coll=coll, verts=6).parent = e
    # stone base
    cylinder(name + "_Base", radius=0.28, depth=0.35, loc=(0, 0, 0.17), mat=mats["stone_plain"], coll=coll, verts=10).parent = e
    fl["wind_flag"] = 1
    return e, fl


def hanging_laundry(name, x, y, z, parent, mats, coll, w=2.6, n=4, seed=5):
    """Cloth strips drying on a line between two posts."""
    rng = _rng(seed)
    e = empty(name, (x, y, z), (0, 0, 0), coll=coll, parent=parent)
    for sx in (-w / 2 - 0.3, w / 2 + 0.3):
        cylinder(f"{name}_Post{sx}", radius=0.045, depth=2.4, loc=(sx, 0, 1.2), mat=mats["wood_weathered"],
                 coll=coll, verts=7).parent = e
    cyl_between(name + "_Line", (-w / 2 - 0.3, 0, 2.25), (w / 2 + 0.3, 0, 2.25), 0.015,
                mat=mats["cloth_brown"], coll=coll, verts=5).parent = e
    for i in range(n):
        xx = -w / 2 + (i + 0.5) * w / n
        cm = mats[rng.choice(["cloth_cream", "cloth_white", "cloth_blue", "cloth_brown"])]
        ww = w / n * rng.uniform(0.55, 0.8)
        hh = rng.uniform(0.8, 1.3)
        def fn(u, v, ww=ww, hh=hh):
            return ((u - 0.5) * ww, 0.04 * math.sin(u * 3 + v * 2 + i), -v * hh)
        cl = grid_surface(f"{name}_Cloth{i}", 5, 7, fn, coll=coll, mat=cm, smooth=True)
        cl.parent = e
        cl.location = (xx, 0.01, 2.24)
    return e
