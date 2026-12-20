"""Geometry / scene helpers for the Qingming Shanghe Tu Blender build."""
import bpy
import bmesh
import math
import random
from mathutils import Vector, Matrix, Euler

RNG = random.Random(20261219)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def get_coll(name, parent=None):
    if name in bpy.data.collections:
        return bpy.data.collections[name]
    c = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(c)
    return c


def link(ob, coll):
    if coll is not None and ob.name not in coll.objects:
        coll.objects.link(ob)
    return ob


def make_mesh(name, verts, faces, coll=None, mat=None, smooth=False, uvs=None, auto_smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], [tuple(f) for f in faces])
    me.update()
    if smooth:
        for p in me.polygons:
            p.use_smooth = True
    if uvs is not None:
        layer = me.uv_layers.new(name="UVMap")
        for poly in me.polygons:
            for li in poly.loop_indices:
                vi = me.loops[li].vertex_index
                layer.data[li].uv = uvs[vi]
    ob = bpy.data.objects.new(name, me)
    (coll or bpy.context.scene.collection).objects.link(ob)
    if mat is not None:
        if isinstance(mat, (list, tuple)):
            for m in mat:
                me.materials.append(m)
        else:
            me.materials.append(mat)
    return ob


def box(name, size=(1, 1, 1), loc=(0, 0, 0), rot=(0, 0, 0), mat=None, coll=None,
        bevel=0.0, bevel_seg=2):
    """Axis aligned box mesh, pivot at center bottom (loc is ground center)."""
    sx, sy, sz = size
    hx, hy = sx / 2, sy / 2
    verts = [(-hx, -hy, 0), (hx, -hy, 0), (hx, hy, 0), (-hx, hy, 0),
             (-hx, -hy, sz), (hx, -hy, sz), (hx, hy, sz), (-hx, hy, sz)]
    faces = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    ob = make_mesh(name, verts, faces, coll=coll, mat=mat)
    ob.location = loc
    ob.rotation_euler = rot
    if bevel > 0:
        add_bevel(ob, bevel, bevel_seg)
    return ob


def box_centered(name, size=(1, 1, 1), loc=(0, 0, 0), rot=(0, 0, 0), mat=None, coll=None,
                 bevel=0.0, bevel_seg=2):
    ob = box(name, size, (loc[0], loc[1], loc[2] - size[2] / 2), rot, mat, coll, bevel, bevel_seg)
    return ob


def add_bevel(ob, width=0.03, segments=2, angle=35):
    m = ob.modifiers.new("Bevel", 'BEVEL')
    m.width = width
    m.segments = segments
    m.limit_method = 'ANGLE'
    m.angle_limit = math.radians(angle)
    m.harden_normals = True
    return m


def cylinder(name, radius=1.0, depth=1.0, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, coll=None,
             verts=16, radius_top=None, smooth=True, cap=True):
    """Cylinder along +Z, pivot at center."""
    n = verts
    rt = radius if radius_top is None else radius_top
    h = depth / 2
    vs = []
    for i in range(n):
        a = 2 * math.pi * i / n
        vs.append((math.cos(a) * radius, math.sin(a) * radius, -h))
    for i in range(n):
        a = 2 * math.pi * i / n
        vs.append((math.cos(a) * rt, math.sin(a) * rt, h))
    fs = []
    for i in range(n):
        j = (i + 1) % n
        fs.append((i, j, j + n, i + n))
    if cap:
        fs.append(tuple(reversed(range(n))))
        fs.append(tuple(range(n, 2 * n)))
    ob = make_mesh(name, vs, fs, coll=coll, mat=mat, smooth=smooth)
    ob.location = loc
    ob.rotation_euler = rot
    return ob


def cyl_between(name, p1, p2, radius, mat=None, coll=None, verts=12, radius_end=None, smooth=True):
    p1 = Vector(p1)
    p2 = Vector(p2)
    d = p2 - p1
    L = d.length
    if L < 1e-6:
        return None
    re = radius if radius_end is None else radius_end
    n = verts
    vs = []
    for i in range(n):
        a = 2 * math.pi * i / n
        vs.append((math.cos(a) * radius, math.sin(a) * radius, 0))
    for i in range(n):
        a = 2 * math.pi * i / n
        vs.append((math.cos(a) * re, math.sin(a) * re, L))
    fs = []
    for i in range(n):
        j = (i + 1) % n
        fs.append((i, j, j + n, i + n))
    fs.append(tuple(reversed(range(n))))
    fs.append(tuple(range(n, 2 * n)))
    ob = make_mesh(name, vs, fs, coll=coll, mat=mat, smooth=smooth)
    ob.location = p1
    ob.rotation_mode = 'QUATERNION'
    ob.rotation_quaternion = d.to_track_quat('Z', 'Y')
    return ob


class Acc:
    """Accumulate many small primitives into ONE mesh (keeps object count low)."""

    def __init__(self):
        self.v = []
        self.f = []

    def add_cyl(self, p1, p2, radius, radius_end=None, verts=8, caps=True):
        p1 = Vector(p1)
        p2 = Vector(p2)
        d = p2 - p1
        L = d.length
        if L < 1e-6:
            return
        re = radius if radius_end is None else radius_end
        n = verts
        q = d.to_track_quat('Z', 'Y')
        base = len(self.v)
        for z, r in ((0.0, radius), (L, re)):
            for i in range(n):
                a = 2 * math.pi * i / n
                self.v.append(tuple(p1 + q @ Vector((math.cos(a) * r, math.sin(a) * r, z))))
        for i in range(n):
            j = (i + 1) % n
            self.f.append((base + i, base + j, base + j + n, base + i + n))
        if caps:
            self.f.append(tuple(base + i for i in reversed(range(n))))
            self.f.append(tuple(base + n + i for i in range(n)))

    def add_box(self, size, loc, rot=(0, 0, 0)):
        sx, sy, sz = size
        hx, hy = sx / 2, sy / 2
        vs = [(-hx, -hy, 0), (hx, -hy, 0), (hx, hy, 0), (-hx, hy, 0),
              (-hx, -hy, sz), (hx, -hy, sz), (hx, hy, sz), (-hx, hy, sz)]
        fs = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
        base = len(self.v)
        if rot == (0, 0, 0):
            m = Matrix.Translation(Vector(loc))
        else:
            m = Matrix.Translation(Vector(loc)) @ Euler(rot).to_matrix().to_4x4()
        for p in vs:
            self.v.append(tuple(m @ Vector(p)))
        for f in fs:
            self.f.append(tuple(base + i for i in f))

    def add_quads(self, verts, faces):
        base = len(self.v)
        self.v.extend(tuple(p) for p in verts)
        for f in faces:
            self.f.append(tuple(base + i for i in f))

    def build(self, name, coll, mat, smooth=False):
        if not self.f:
            return None
        return make_mesh(name, self.v, self.f, coll=coll, mat=mat, smooth=smooth)


def plane(name, sx, sy, loc=(0, 0, 0), rot=(0, 0, 0), mat=None, coll=None,
          subdiv_x=1, subdiv_y=1, smooth=True):
    vs = []
    fs = []
    for j in range(subdiv_y + 1):
        for i in range(subdiv_x + 1):
            vs.append((-sx / 2 + sx * i / subdiv_x, -sy / 2 + sy * j / subdiv_y, 0))
    for j in range(subdiv_y):
        for i in range(subdiv_x):
            a = j * (subdiv_x + 1) + i
            fs.append((a, a + 1, a + subdiv_x + 2, a + subdiv_x + 1))
    ob = make_mesh(name, vs, fs, coll=coll, mat=mat, smooth=smooth)
    ob.location = loc
    ob.rotation_euler = rot
    return ob


def loft(name, sections, coll=None, mat=None, smooth=True, closed_ring=False, cap=False,
         uvs=None, flip=False):
    """sections: list of rings (list of (x,y,z)), all same length. Creates quad strips."""
    n = len(sections[0])
    verts = []
    for s in sections:
        verts.extend(s)
    faces = []
    for k in range(len(sections) - 1):
        for i in range(n):
            j = (i + 1) % n if closed_ring else i + 1
            if not closed_ring and i == n - 1:
                continue
            a = k * n + i
            b = k * n + j
            c = (k + 1) * n + j
            d = (k + 1) * n + i
            faces.append((a, b, c, d) if not flip else (d, c, b, a))
    if cap:
        if closed_ring:
            faces.append(tuple(reversed(range(n))))
            base = (len(sections) - 1) * n
            faces.append(tuple(range(base, base + n)))
    return make_mesh(name, verts, faces, coll=coll, mat=mat, smooth=smooth, uvs=uvs)


def grid_surface(name, nx, ny, fn, coll=None, mat=None, smooth=True, uv=True):
    """fn(u,v) -> (x,y,z), u,v in 0..1. Returns mesh with UVs."""
    verts = []
    uvs = []
    for j in range(ny + 1):
        v = j / ny
        for i in range(nx + 1):
            u = i / nx
            verts.append(fn(u, v))
            uvs.append((u, v))
    faces = []
    for j in range(ny):
        for i in range(nx):
            a = j * (nx + 1) + i
            faces.append((a, a + 1, a + nx + 2, a + nx + 1))
    return make_mesh(name, verts, faces, coll=coll, mat=mat, smooth=smooth, uvs=uvs if uv else None)


def empty(name, loc=(0, 0, 0), rot=(0, 0, 0), coll=None, parent=None):
    ob = bpy.data.objects.new(name, None)
    ob.empty_display_size = 0.5
    ob.location = loc
    ob.rotation_euler = rot
    (coll or bpy.context.scene.collection).objects.link(ob)
    if parent is not None and isinstance(parent, bpy.types.Object):
        ob.parent = parent
    return ob


def set_origin_keep(ob, origin):
    """Move origin to world point while keeping geometry in place."""
    origin = Vector(origin)
    delta = ob.location - origin
    ob.data.transform(Matrix.Translation(-delta))
    ob.location = origin


def join_objects(objs, name, coll=None):
    objs = [o for o in objs if o is not None]
    if not objs:
        return None
    if len(objs) == 1:
        objs[0].name = name
        return objs[0]
    ctx = bpy.context
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    ctx.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    ob = ctx.view_layer.objects.active
    ob.name = name
    return ob


def beam_between(name, p1, p2, w=0.2, t=0.2, mat=None, coll=None, parent=None, bevel=0.0):
    """Rectangular beam from p1 to p2 with cross-section w (local X) x t (local Y)."""
    p1 = Vector(p1)
    p2 = Vector(p2)
    d = p2 - p1
    L = d.length
    if L < 1e-6:
        return None
    hx, hy = w / 2, t / 2
    vs = [(-hx, -hy, 0), (hx, -hy, 0), (hx, hy, 0), (-hx, hy, 0),
          (-hx, -hy, L), (hx, -hy, L), (hx, hy, L), (-hx, hy, L)]
    fs = [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]
    ob = make_mesh(name, vs, fs, coll=coll, mat=mat)
    ob.location = p1
    ob.rotation_mode = 'QUATERNION'
    ob.rotation_quaternion = d.to_track_quat('Z', 'Y')
    if bevel > 0:
        add_bevel(ob, bevel)
    if parent is not None:
        ob.parent = parent
    return ob


def attach(ob, parent):
    if ob is not None and parent is not None and isinstance(parent, bpy.types.Object):
        ob.parent = parent
    return ob


def text_mesh(name, text, font_path, size=0.6, extrude=0.03, loc=(0, 0, 0), rot=(0, 0, 0),
              mat=None, coll=None, align='CENTER'):
    cu = bpy.data.curves.new(name + "_cu", 'FONT')
    cu.body = text
    cu.align_x = align
    cu.align_y = 'CENTER'
    cu.size = size
    cu.extrude = extrude
    try:
        cu.font = bpy.data.fonts.load(font_path, check_existing=True)
    except Exception as exc:  # pragma: no cover
        print("FONT LOAD FAIL", font_path, exc)
    ob = bpy.data.objects.new(name, cu)
    ob.location = loc
    ob.rotation_euler = rot
    (coll or bpy.context.scene.collection).objects.link(ob)
    if mat is not None:
        ob.data.materials.append(mat)
    return ob


def uv_sphere(name, radius=1.0, loc=(0, 0, 0), scale=(1, 1, 1), mat=None, coll=None,
              segments=12, rings=8, smooth=True, parent=None):
    """Direct UV sphere mesh (no bpy.ops)."""
    verts = [(0, 0, radius)]
    for j in range(1, rings):
        phi = math.pi * j / rings
        z = math.cos(phi) * radius
        r = math.sin(phi) * radius
        for i in range(segments):
            a = 2 * math.pi * i / segments
            verts.append((math.cos(a) * r, math.sin(a) * r, z))
    verts.append((0, 0, -radius))
    faces = []
    for i in range(segments):
        j = (i + 1) % segments
        faces.append((0, 1 + i, 1 + j))
    for k in range(rings - 2):
        b0 = 1 + k * segments
        b1 = 1 + (k + 1) * segments
        for i in range(segments):
            j = (i + 1) % segments
            faces.append((b0 + i, b1 + i, b1 + j, b0 + j))
    last = len(verts) - 1
    b0 = 1 + (rings - 2) * segments
    for i in range(segments):
        j = (i + 1) % segments
        faces.append((last, b0 + j, b0 + i))
    ob = make_mesh(name, verts, faces, coll=coll, mat=mat, smooth=smooth)
    ob.location = loc
    ob.scale = scale
    if parent is not None and isinstance(parent, bpy.types.Object):
        ob.parent = parent
    return ob


def ico_blob(name, radius=1.0, loc=(0, 0, 0), scale=(1, 1, 1), mat=None, coll=None, parent=None):
    """Low-poly 20-face icosahedron blob (cheap distant foliage)."""
    t = (1.0 + math.sqrt(5.0)) / 2.0
    vs = [(-1, t, 0), (1, t, 0), (-1, -t, 0), (1, -t, 0), (0, -1, t), (0, 1, t),
          (0, -1, -t), (0, 1, -t), (t, 0, -1), (t, 0, 1), (-t, 0, -1), (-t, 0, 1)]
    n = math.sqrt(1 + t * t)
    vs = [(x / n * radius, y / n * radius, z / n * radius) for x, y, z in vs]
    fs = [(0, 11, 5), (0, 5, 1), (0, 1, 7), (0, 7, 10), (0, 10, 11), (1, 5, 9), (5, 11, 4),
          (11, 10, 2), (10, 7, 6), (7, 1, 8), (3, 9, 4), (3, 4, 2), (3, 2, 6), (3, 6, 8),
          (3, 8, 9), (4, 9, 5), (2, 4, 11), (6, 2, 10), (8, 6, 7), (9, 8, 1)]
    ob = make_mesh(name, vs, fs, coll=coll, mat=mat, smooth=False)
    ob.location = loc
    ob.scale = scale
    if parent is not None and isinstance(parent, bpy.types.Object):
        ob.parent = parent
    return ob
