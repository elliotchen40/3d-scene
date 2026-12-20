"""Trees & riverside vegetation: old willows, elms, peach, reeds, grass, bamboo."""
import math
import random
import bpy
from mathutils import Vector
from . import materials
from .util import (get_coll, make_mesh, box, cylinder, cyl_between, empty, attach, Acc)


def _branch_pts(start, direction, length, droop, n, rng, jitter=0.35):
    pts = [Vector(start)]
    d = Vector(direction).normalized()
    for i in range(n):
        d = (d + Vector((rng.uniform(-1, 1) * jitter, rng.uniform(-1, 1) * jitter, -droop))).normalized()
        pts.append(pts[-1] + d * length / n)
    return pts


def _add_leaf_quads(verts, faces, center, rng, size=0.13, direction=None, count=2):
    """Add a small cluster of leaf quads at center."""
    for _ in range(count):
        # random orientation, biased downward / outward
        ax = Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-0.8, 0.4))).normalized()
        side = ax.cross(Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), rng.uniform(-1, 1)))).normalized()
        l = size * rng.uniform(0.7, 1.3)
        w = l * rng.uniform(0.28, 0.45)
        c = Vector(center)
        p0 = c - side * w / 2
        p1 = c + side * w / 2
        p2 = c + side * w / 2 + ax * l
        p3 = c - side * w / 2 + ax * l
        b = len(verts)
        verts.extend([p0, p1, p2, p3])
        faces.append((b, b + 1, b + 2, b + 3))


def willow(name, x, y, z, coll, mats, seed=0, height=9.0, lean=0.0, hang=True, density=1.0,
           leaf_mat=None, bark_mat=None, root_parent=None):
    rng = random.Random(seed or int(x * 11 + y * 7) + 1)
    leaf_mat = leaf_mat or mats["leaf_willow"]
    bark_mat = bark_mat or mats["bark"]
    root = empty(name, (x, y, z), (0, 0, 0), coll=coll, parent=root_parent)
    wood = Acc()
    # --- gnarled trunk (twisted polyline) ---
    trunk_h = height * rng.uniform(0.36, 0.46)
    base_r = 0.28 + height * 0.03
    pts = []
    p = Vector((0, 0, 0))
    ang = rng.uniform(0, 6.28)
    dirv = Vector((math.sin(ang) * 0.25 + lean, math.cos(ang) * 0.15, 1)).normalized()
    nseg = 5
    pts.append(p.copy())
    for i in range(nseg):
        dirv = (dirv + Vector((rng.uniform(-0.28, 0.28), rng.uniform(-0.28, 0.28), 0.35))).normalized()
        p = p + dirv * trunk_h / nseg
        pts.append(p.copy())
    for i in range(len(pts) - 1):
        r0 = base_r * (1.0 - 0.5 * i / nseg) * (1.25 if i == 0 else 1.0)
        r1 = base_r * (1.0 - 0.5 * (i + 1) / nseg)
        wood.add_cyl(pts[i], pts[i + 1], r0, r1, verts=8)
    top = pts[-1]
    # root flare
    for k in range(4):
        a = k * math.pi / 2 + rng.uniform(-0.3, 0.3)
        wood.add_cyl((math.cos(a) * 0.1, math.sin(a) * 0.1, 0.25),
                     (math.cos(a) * base_r * 2.0, math.sin(a) * base_r * 2.0, -0.05), 0.1, 0.03, verts=6)

    # --- main limbs ---
    nlimb = 5 if hang else 4
    twig_pts = []
    for k in range(nlimb):
        a = 2 * math.pi * k / nlimb + rng.uniform(-0.5, 0.5)
        el = rng.uniform(0.45, 1.0)
        d = Vector((math.cos(a) * 0.85, math.sin(a) * 0.85, el)).normalized()
        L = height * rng.uniform(0.3, 0.45)
        bpts = _branch_pts(top, d, L, droop=-0.18 if not hang else -0.1, n=5, rng=rng, jitter=0.35)
        for i in range(len(bpts) - 1):
            r0 = 0.17 * (1 - 0.55 * i / 5)
            r1 = 0.17 * (1 - 0.55 * (i + 1) / 5)
            wood.add_cyl(bpts[i], bpts[i + 1], r0, r1, verts=6)
        for i, bp in enumerate(bpts[1:]):
            ntw = 2 if i < 3 else 3
            for t in range(ntw):
                twig_pts.append((bp + Vector((rng.uniform(-0.25, 0.25), rng.uniform(-0.25, 0.25), rng.uniform(-0.1, 0.1))),
                                 bpts[min(i + 1, len(bpts) - 1)] - bp))
    # --- hanging twigs (垂柳) ---
    lverts, lfaces = [], []
    if hang:
        for (p0, _) in twig_pts:
            Lh = rng.uniform(1.8, 3.8) * (height / 9.0)
            n = 6
            cur = Vector(p0) + Vector((rng.uniform(-0.5, 0.5), rng.uniform(-0.5, 0.5), 0))
            prev = cur.copy()
            for i in range(n):
                step = Lh / n
                cur = cur + Vector((rng.uniform(-0.12, 0.12), rng.uniform(-0.12, 0.12), -step))
                if i in (0, 3):
                    wood.add_cyl(prev, cur, 0.014, verts=3, caps=False)
                if rng.random() < 0.92 * density:
                    _add_leaf_quads(lverts, lfaces, cur + Vector((rng.uniform(-0.05, 0.05), rng.uniform(-0.05, 0.05), 0)),
                                    rng, size=0.19 * rng.uniform(0.8, 1.25), count=rng.choice([3, 4, 4, 5]))
                prev = cur.copy()
    else:
        for (p0, _) in twig_pts:
            for _ in range(3):
                c = Vector(p0) + Vector((rng.uniform(-0.4, 0.4), rng.uniform(-0.4, 0.4), rng.uniform(-0.3, 0.3)))
                _add_leaf_quads(lverts, lfaces, c, rng, size=0.14, count=2)
    wm = wood.build(name + "_Wood", coll, bark_mat, smooth=True)
    if wm: wm.parent = root
    if lverts:
        lm = make_mesh(name + "_Leaves", lverts, lfaces, coll=coll, mat=leaf_mat, smooth=False)
        lm.parent = root
    return root


def elm(name, x, y, z, coll, mats, seed=0, height=12.0, leaf_mat=None, sparse=True):
    """Tall elm / scholar tree with sparse early-spring foliage."""
    rng = random.Random(seed or int(x * 13 + y * 3) + 2)
    leaf_mat = leaf_mat or mats["leaf_spring"]
    bark_mat = mats["bark"]
    root = empty(name, (x, y, z), (0, 0, 0), coll=coll)
    wood = Acc()
    th = height * 0.45
    p = Vector((0, 0, 0))
    d = Vector((rng.uniform(-0.1, 0.1), rng.uniform(-0.1, 0.1), 1)).normalized()
    for i in range(4):
        p2 = p + d * th / 4
        wood.add_cyl(p, p2, 0.24 * (1 - 0.13 * i), 0.24 * (1 - 0.13 * (i + 1)), verts=7)
        p = p2
    lverts, lfaces = [], []
    nb = 7
    for k in range(nb):
        a = 2 * math.pi * k / nb + rng.uniform(-0.4, 0.4)
        dd = Vector((math.cos(a) * 0.6, math.sin(a) * 0.6, 1.0)).normalized()
        L = height * rng.uniform(0.32, 0.5)
        bpts = _branch_pts(p, dd, L, droop=-0.22, n=5, rng=rng, jitter=0.3)
        for i in range(len(bpts) - 1):
            wood.add_cyl(bpts[i], bpts[i + 1], 0.13 * (1 - 0.5 * i / 5), 0.13 * (1 - 0.5 * (i + 1) / 5), verts=5)
        for bp in bpts[1:]:
            for t in range(3):
                sub = _branch_pts(bp, Vector((rng.uniform(-1, 1), rng.uniform(-1, 1), 0.4)), rng.uniform(1.0, 2.2),
                                  0.15, 3, rng, jitter=0.5)
                for i in range(len(sub) - 1):
                    wood.add_cyl(sub[i], sub[i + 1], 0.03, verts=3, caps=False)
                for sp in sub:
                    if rng.random() < (0.6 if sparse else 0.9):
                        _add_leaf_quads(lverts, lfaces, sp, rng, size=0.16, count=2)
    wm = wood.build(name + "_Wood", coll, bark_mat, smooth=True)
    if wm: wm.parent = root
    lm = make_mesh(name + "_Leaves", lverts, lfaces, coll=coll, mat=leaf_mat, smooth=False)
    lm.parent = root
    return root


def peach(name, x, y, z, coll, mats, seed=0, height=3.8):
    """Small blossoming peach tree."""
    rng = random.Random(seed or int(x * 5 + y * 9) + 3)
    root = empty(name, (x, y, z), (0, 0, 0), coll=coll)
    bark = mats["bark"]
    wood = Acc()
    p = Vector((0, 0, 0))
    d = Vector((rng.uniform(-0.15, 0.15), rng.uniform(-0.15, 0.15), 1)).normalized()
    for i in range(3):
        p2 = p + d * height * 0.16
        wood.add_cyl(p, p2, 0.11 * (1 - 0.2 * i), 0.11 * (1 - 0.2 * (i + 1)), verts=6)
        p = p2
    lverts, lfaces = [], []
    for k in range(6):
        a = 2 * math.pi * k / 6 + rng.uniform(-0.4, 0.4)
        dd = Vector((math.cos(a) * 0.8, math.sin(a) * 0.8, 0.8)).normalized()
        bpts = _branch_pts(p, dd, height * rng.uniform(0.3, 0.45), -0.15, 4, rng, jitter=0.4)
        for i in range(len(bpts) - 1):
            wood.add_cyl(bpts[i], bpts[i + 1], 0.055 * (1 - 0.3 * i / 4), 0.055 * (1 - 0.3 * (i + 1) / 4), verts=5)
        for bp in bpts[1:]:
            for _ in range(6):
                c = Vector(bp) + Vector((rng.uniform(-0.5, 0.5), rng.uniform(-0.5, 0.5), rng.uniform(-0.3, 0.35)))
                _add_leaf_quads(lverts, lfaces, c, rng, size=0.13, count=2)
    wm = wood.build(name + "_Wood", coll, bark, smooth=True)
    if wm: wm.parent = root
    lm = make_mesh(name + "_Blossom", lverts, lfaces, coll=coll, mat=mats["leaf_blossom"], smooth=False)
    lm.parent = root
    return root


def reeds(name, x, y, z, coll, mats, seed=0, w=3.0, d=1.2, n=60):
    """Patch of riverside reeds / tall grass (mixed dry ochre & fresh green)."""
    rng = random.Random(seed or int(x * 3 + y * 5) + 4)
    verts, faces_g, faces_d = [], [], []
    for i in range(n):
        bx = rng.uniform(-w / 2, w / 2)
        by = rng.uniform(-d / 2, d / 2)
        h = rng.uniform(0.45, 1.25)
        lean = rng.uniform(-0.3, 0.3)
        lean2 = rng.uniform(-0.25, 0.25)
        bw = rng.uniform(0.025, 0.045)
        b = len(verts)
        # bent blade in 3 segments
        p0 = Vector((bx, by, 0))
        p1 = Vector((bx + lean * 0.35, by + lean2 * 0.35, h * 0.55))
        p2 = Vector((bx + lean * 0.9, by + lean2 * 0.9, h))
        verts.extend([p0 + Vector((-bw / 2, 0, 0)), p0 + Vector((bw / 2, 0, 0)),
                      p1 + Vector((-bw / 2, 0, 0)), p1 + Vector((bw / 2, 0, 0)),
                      p2])
        f1 = (b, b + 1, b + 3, b + 2)
        f2 = (b + 2, b + 3, b + 4)
        if rng.random() < 0.5:
            faces_g.append(f1); faces_g.append(f2)
        else:
            faces_d.append(f1); faces_d.append(f2)
    for nm, fs, mat in ((name + "_Green", faces_g, mats["leaf_willow"]), (name + "_Dry", faces_d, mats["reeds_dry"])):
        if fs:
            ob = make_mesh(nm, verts, fs, coll=coll, mat=mat, smooth=False)
    return None


def grass_tufts(name, x, y, z, coll, mats, seed=0, w=4.0, d=1.0, n=40):
    reeds(name, x, y, z, coll, mats, seed=seed, w=w, d=d, n=n)


def bamboo(name, x, y, z, coll, mats, seed=0, w=1.6, d=1.2, n=18, height=4.5):
    rng = random.Random(seed or int(x * 7 + y * 2) + 6)
    root = empty(name, (x, y, z), (0, 0, 0), coll=coll)
    wood = Acc()
    lverts, lfaces = [], []
    for i in range(n):
        bx = rng.uniform(-w / 2, w / 2)
        by = rng.uniform(-d / 2, d / 2)
        h = height * rng.uniform(0.65, 1.0)
        p = Vector((bx, by, 0))
        dvec = Vector((rng.uniform(-0.15, 0.15), rng.uniform(-0.15, 0.15), 1)).normalized()
        for k in range(3):
            p2 = p + dvec * h / 3
            wood.add_cyl(p, p2, 0.032, verts=4, caps=False)
            p = p2
        for _ in range(10):
            c = p + Vector((rng.uniform(-0.5, 0.5), rng.uniform(-0.5, 0.5), rng.uniform(-0.6, 0.3)))
            _add_leaf_quads(lverts, lfaces, c, rng, size=0.22, count=2)
    wm = wood.build(name + "_Canes", coll, mats["mat_bamboo"], smooth=True)
    if wm: wm.parent = root
    lm = make_mesh(name + "_Leaves", lverts, lfaces, coll=coll, mat=mats["leaf_spring"], smooth=False)
    lm.parent = root
    return root


def far_tree(name, x, y, z, coll, mats, seed=0, h=9.0, mat=None):
    """Low-poly distant tree silhouette: trunk + flattened crown blobs."""
    rng = random.Random(seed or int(x * 3 + y) + 7)
    mat = mat or mats["far_leaf"]
    root = empty(name, (x, y, z), (0, 0, 0), coll=coll)
    cylinder(f"{name}_Trunk", radius=0.16, depth=h * 0.42, loc=(0, 0, h * 0.21), mat=mats["bark"],
             coll=coll, verts=5).parent = root
    from .util import ico_blob
    for i in range(6):
        ico_blob(f"{name}_Blob{i}", radius=h * rng.uniform(0.13, 0.2),
                 loc=(rng.uniform(-1.1, 1.1), rng.uniform(-1.1, 1.1), h * rng.uniform(0.58, 0.92)),
                 scale=(1.0, 1.0, rng.uniform(0.5, 0.8)), mat=mat, coll=coll, parent=root)
    return root
