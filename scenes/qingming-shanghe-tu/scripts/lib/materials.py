"""Procedural PBR materials for the Northern Song Bianjing scene (EEVEE friendly)."""
import bpy

MATS = {}


def _new(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    out.location = (600, 0)
    bsdf = nt.nodes.new('ShaderNodeBsdfPrincipled')
    bsdf.location = (280, 0)
    nt.links.new(bsdf.outputs['BSDF'], out.inputs['Surface'])
    MATS[name] = m
    return m, nt, bsdf


def _set(bsdf, **kw):
    for k, v in kw.items():
        if k in bsdf.inputs:
            bsdf.inputs[k].default_value = v
        else:
            print("MAT INPUT MISSING", k)


def _texcoord(nt, loc=(-900, 0), kind='Object', scale=(1, 1, 1), rotation=(0, 0, 0)):
    tc = nt.nodes.new('ShaderNodeTexCoord')
    tc.location = loc
    mp = nt.nodes.new('ShaderNodeMapping')
    mp.location = (loc[0] + 180, loc[1])
    mp.inputs['Scale'].default_value = scale
    mp.inputs['Rotation'].default_value = rotation
    nt.links.new(tc.outputs[kind], mp.inputs['Vector'])
    return mp


def _noise(nt, vec, scale=5.0, detail=6.0, rough=0.6, distortion=0.0, loc=(-400, 0)):
    n = nt.nodes.new('ShaderNodeTexNoise')
    n.location = loc
    n.inputs['Scale'].default_value = scale
    n.inputs['Detail'].default_value = detail
    n.inputs['Roughness'].default_value = rough
    n.inputs['Distortion'].default_value = distortion
    if vec is not None:
        nt.links.new(vec, n.inputs['Vector'])
    return n


def _ramp(nt, fac, stops, loc=(-150, 0)):
    r = nt.nodes.new('ShaderNodeValToRGB')
    r.location = loc
    cr = r.color_ramp
    while len(cr.elements) > 1:
        cr.elements.remove(cr.elements[-1])
    cr.elements[0].position = stops[0][0]
    cr.elements[0].color = stops[0][1]
    for pos, col in stops[1:]:
        e = cr.elements.new(pos)
        e.color = col
    if fac is not None:
        nt.links.new(fac, r.inputs['Fac'])
    return r


def _bump(nt, height, strength=0.3, distance=0.1, loc=(60, -260)):
    b = nt.nodes.new('ShaderNodeBump')
    b.location = loc
    b.inputs['Strength'].default_value = strength
    b.inputs['Distance'].default_value = distance
    if height is not None:
        nt.links.new(height, b.inputs['Height'])
    return b


def _mix(nt, fac, c1, c2, loc=(60, 100), blend='MIX'):
    m = nt.nodes.new('ShaderNodeMix')
    m.data_type = 'RGBA'
    m.blend_type = blend
    m.location = loc
    if isinstance(fac, (int, float)):
        m.inputs['Factor'].default_value = fac
    else:
        nt.links.new(fac, m.inputs['Factor'])
    for key, val in (('A', c1), ('B', c2)):
        if isinstance(val, (tuple, list)):
            m.inputs[key].default_value = val
        else:
            nt.links.new(val, m.inputs[key])
    return m


def _uv_map(nt, loc=(-900, 0), scale=(1, 1, 1)):
    return _texcoord(nt, loc, kind='UV', scale=scale)


# ---------------------------------------------------------------- wood
def wood(name, c1, c2, grain_axis='Z', scale=1.0, rough=0.55, bump=0.35, gray=0.0):
    m, nt, b = _new(name)
    rot = {'X': (0, 0.0, 0), 'Y': (0.0, 0.0, 0), 'Z': (0, 0, 0)}[grain_axis]
    st = {'X': (14.0, 0.35, 0.35), 'Y': (0.35, 14.0, 0.35), 'Z': (0.35, 0.35, 14.0)}[grain_axis]
    mp = _texcoord(nt, scale=(st[0] * scale, st[1] * scale, st[2] * scale))
    wave = nt.nodes.new('ShaderNodeTexWave')
    wave.location = (-420, 120)
    wave.wave_type = 'BANDS'
    wave.bands_direction = grain_axis
    wave.inputs['Scale'].default_value = 2.4
    wave.inputs['Distortion'].default_value = 6.0
    wave.inputs['Detail'].default_value = 3.0
    wave.inputs['Detail Scale'].default_value = 1.6
    nt.links.new(mp.outputs['Vector'], wave.inputs['Vector'])
    n = _noise(nt, mp.outputs['Vector'], scale=6.0, detail=8, rough=0.65, distortion=0.4, loc=(-420, -180))
    fac = _mix(nt, 0.35, wave.outputs['Color'], n.outputs['Fac'], loc=(-160, 60), blend='MIX')
    r = _ramp(nt, fac.outputs['Result'] if 'Result' in fac.outputs else fac.outputs[2],
              [(0.15, c1), (0.55, c2), (0.92, tuple(min(1, c * 1.25) for c in c2))])
    nt.links.new(r.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough
    bp = _bump(nt, n.outputs['Fac'], strength=bump, distance=0.04)
    bp2 = _bump(nt, wave.outputs['Fac'], strength=bump * 0.5, distance=0.02, loc=(60, -420))
    nt.links.new(bp.outputs['Normal'], bp2.inputs['Normal'])
    nt.links.new(bp2.outputs['Normal'], b.inputs['Normal'])
    return m


def plaster(name, c1=(0.78, 0.74, 0.64, 1), c2=(0.58, 0.52, 0.42, 1), scale=1.0):
    m, nt, b = _new(name)
    mp = _texcoord(nt, scale=(0.35 * scale, 0.35 * scale, 0.35 * scale))
    n = _noise(nt, mp.outputs['Vector'], scale=3.2, detail=9, rough=0.62, distortion=1.2)
    n2 = _noise(nt, mp.outputs['Vector'], scale=18.0, detail=6, rough=0.6, loc=(-380, -260))
    r = _ramp(nt, n.outputs['Fac'], [(0.25, c2), (0.62, c1), (0.95, c1)])
    nt.links.new(r.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.86
    nt.links.new(_bump(nt, n2.outputs['Fac'], strength=0.22, distance=0.03).outputs['Normal'], b.inputs['Normal'])
    return m


def brick(name, c1, c2, mortar, bw=0.9, bh=0.32, rough=0.85, bump=0.6, scale=1.0, offset=0.5,
          vertical=False):
    """Ashlar / paving via brick texture on object coords. vertical=True maps courses onto Z."""
    m, nt, b = _new(name)
    mp = _texcoord(nt, scale=(1.0, 1.0, 1.0))
    if vertical:
        sep = nt.nodes.new('ShaderNodeSeparateXYZ')
        sep.location = (-840, 60)
        nt.links.new(mp.outputs['Vector'], sep.inputs['Vector'])
        addw = nt.nodes.new('ShaderNodeMath')
        addw.operation = 'ADD'
        addw.location = (-680, 120)
        nt.links.new(sep.outputs['X'], addw.inputs[0])
        nt.links.new(sep.outputs['Y'], addw.inputs[1])
        comb = nt.nodes.new('ShaderNodeCombineXYZ')
        comb.location = (-560, 60)
        nt.links.new(addw.outputs[0], comb.inputs['X'])
        nt.links.new(sep.outputs['Z'], comb.inputs['Y'])
        mp = comb
    br = nt.nodes.new('ShaderNodeTexBrick')
    br.location = (-420, 60)
    br.offset = offset
    br.offset_frequency = 2
    br.squash = 1.0
    br.inputs['Color1'].default_value = c1
    br.inputs['Color2'].default_value = c2
    br.inputs['Mortar'].default_value = mortar
    br.inputs['Scale'].default_value = scale
    br.inputs['Mortar Size'].default_value = 0.028
    br.inputs['Mortar Smooth'].default_value = 0.25
    br.inputs['Bias'].default_value = 0.0
    br.inputs['Brick Width'].default_value = bw
    br.inputs['Row Height'].default_value = bh
    nt.links.new(mp.outputs['Vector'], br.inputs['Vector'])
    n = _noise(nt, mp.outputs['Vector'], scale=2.5, detail=8, rough=0.6, distortion=0.5, loc=(-420, -300))
    fac = _mix(nt, 0.35, br.outputs['Color'], n.outputs['Color'], loc=(-120, 40), blend='SOFT_LIGHT')
    nt.links.new(fac.outputs[2], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough
    bp = _bump(nt, br.outputs['Fac'], strength=bump, distance=0.08)
    nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def tiles(name, c1=(0.12, 0.13, 0.14, 1), c2=(0.22, 0.22, 0.21, 1), moss=(0.16, 0.19, 0.11, 1)):
    m, nt, b = _new(name)
    mp = _texcoord(nt, scale=(1, 1, 1))
    n = _noise(nt, mp.outputs['Vector'], scale=5.0, detail=9, rough=0.6, distortion=0.6, loc=(-420, 60))
    n2 = _noise(nt, mp.outputs['Vector'], scale=1.6, detail=6, rough=0.55, loc=(-420, -260))
    r = _ramp(nt, n.outputs['Fac'], [(0.2, c1), (0.5, c2), (0.85, tuple(min(1, c * 1.15) for c in c2))])
    # patchy moss
    r2 = _ramp(nt, n2.outputs['Fac'], [(0.52, (0, 0, 0, 0)), (0.78, moss)])
    mx = _mix(nt, 0.5, r.outputs['Color'], r2.outputs['Color'], loc=(0, 40))
    nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.62
    nt.links.new(_bump(nt, n.outputs['Fac'], strength=0.45, distance=0.04).outputs['Normal'], b.inputs['Normal'])
    return m


def cloth(name, c1, c2=None, rough=0.85, scale=1.0, translucency=0.0, weave=0.25):
    c2 = c2 or tuple(min(1, c * 1.35) for c in c1[:3]) + (1,)
    m, nt, b = _new(name)
    mp = _uv_map(nt, scale=(6 * scale, 6 * scale, 6 * scale))
    n = _noise(nt, mp.outputs['Vector'], scale=1.2, detail=6, rough=0.6, loc=(-420, 80))
    w = nt.nodes.new('ShaderNodeTexWave')
    w.location = (-420, -180)
    w.wave_type = 'BANDS'
    w.bands_direction = 'X'
    w.inputs['Scale'].default_value = 40.0
    w.inputs['Distortion'].default_value = 0.2
    nt.links.new(mp.outputs['Vector'], w.inputs['Vector'])
    r = _ramp(nt, n.outputs['Fac'], [(0.25, c1), (0.7, c2)])
    nt.links.new(r.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough
    if 'Sheen Weight' in b.inputs:
        b.inputs['Sheen Weight'].default_value = 0.35
    bp = _bump(nt, w.outputs['Fac'], strength=weave, distance=0.005)
    nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    if translucency > 0:
        if 'Subsurface Weight' in b.inputs:
            b.inputs['Subsurface Weight'].default_value = translucency
            b.inputs['Subsurface Radius'].default_value = (0.2, 0.15, 0.1)
    m.use_backface_culling = False
    return m


def mat_weave(name, c1=(0.44, 0.33, 0.18, 1), c2=(0.28, 0.2, 0.1, 1)):
    """Bamboo / straw mat for awnings and boat cabin covers."""
    m, nt, b = _new(name)
    mp = _uv_map(nt, scale=(1, 1, 1))
    w1 = nt.nodes.new('ShaderNodeTexWave')
    w1.location = (-420, 120)
    w1.wave_type = 'BANDS'
    w1.bands_direction = 'X'
    w1.inputs['Scale'].default_value = 34.0
    w1.inputs['Distortion'].default_value = 1.0
    nt.links.new(mp.outputs['Vector'], w1.inputs['Vector'])
    w2 = nt.nodes.new('ShaderNodeTexWave')
    w2.location = (-420, -140)
    w2.wave_type = 'BANDS'
    w2.bands_direction = 'Y'
    w2.inputs['Scale'].default_value = 20.0
    w2.inputs['Distortion'].default_value = 1.0
    nt.links.new(mp.outputs['Vector'], w2.inputs['Vector'])
    n = _noise(nt, mp.outputs['Vector'], scale=2.0, detail=7, rough=0.65, loc=(-420, -400))
    r = _ramp(nt, w1.outputs['Fac'], [(0.2, c2), (0.65, c1), (0.95, c2)])
    mx = _mix(nt, 0.3, r.outputs['Color'], n.outputs['Color'], loc=(-100, 40), blend='OVERLAY')
    nt.links.new(mx.outputs[2], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.8
    bp = _bump(nt, w2.outputs['Fac'], strength=0.5, distance=0.01)
    nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    m.use_backface_culling = False
    return m


def pottery(name, c1=(0.2, 0.09, 0.05, 1), c2=(0.32, 0.15, 0.08, 1), rough=0.25, coat=0.3):
    m, nt, b = _new(name)
    mp = _texcoord(nt, scale=(3, 3, 3))
    n = _noise(nt, mp.outputs['Vector'], scale=4.0, detail=8, rough=0.6, loc=(-420, 60))
    r = _ramp(nt, n.outputs['Fac'], [(0.3, c1), (0.75, c2)])
    nt.links.new(r.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = rough
    if 'Coat Weight' in b.inputs:
        b.inputs['Coat Weight'].default_value = coat
    nt.links.new(_bump(nt, n.outputs['Fac'], strength=0.15, distance=0.01).outputs['Normal'], b.inputs['Normal'])
    return m


def metal(name, color=(0.55, 0.42, 0.18, 1), rough=0.35, metallic=1.0, bump=0.15):
    m, nt, b = _new(name)
    mp = _texcoord(nt, scale=(4, 4, 4))
    n = _noise(nt, mp.outputs['Vector'], scale=8.0, detail=7, rough=0.6, loc=(-420, 60))
    r = _ramp(nt, n.outputs['Fac'], [(0.3, tuple(c * 0.6 for c in color[:3]) + (1,)), (0.8, color)])
    nt.links.new(r.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Metallic'].default_value = metallic
    b.inputs['Roughness'].default_value = rough
    nt.links.new(_bump(nt, n.outputs['Fac'], strength=bump, distance=0.01).outputs['Normal'], b.inputs['Normal'])
    return m


def foliage(name, c1=(0.16, 0.26, 0.07, 1), c2=(0.42, 0.5, 0.16, 1), c3=(0.6, 0.58, 0.22, 1)):
    m, nt, b = _new(name)
    mp = _texcoord(nt, scale=(2.5, 2.5, 2.5))
    n = _noise(nt, mp.outputs['Vector'], scale=3.0, detail=8, rough=0.65, distortion=0.5, loc=(-420, 60))
    r = _ramp(nt, n.outputs['Fac'], [(0.25, c1), (0.6, c2), (0.9, c3)])
    nt.links.new(r.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.65
    if 'Subsurface Weight' in b.inputs:
        b.inputs['Subsurface Weight'].default_value = 0.25
        b.inputs['Subsurface Radius'].default_value = (0.08, 0.1, 0.03)
    nt.links.new(_bump(nt, n.outputs['Fac'], strength=0.3, distance=0.02).outputs['Normal'], b.inputs['Normal'])
    m.use_backface_culling = False
    return m


def bark(name, c1=(0.11, 0.09, 0.07, 1), c2=(0.29, 0.24, 0.17, 1)):
    m, nt, b = _new(name)
    mp = _texcoord(nt, scale=(3, 3, 0.8))
    n = _noise(nt, mp.outputs['Vector'], scale=2.5, detail=10, rough=0.7, distortion=0.4, loc=(-420, 60))
    r = _ramp(nt, n.outputs['Fac'], [(0.25, c1), (0.55, c2), (0.9, c1)])
    nt.links.new(r.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.9
    nt.links.new(_bump(nt, n.outputs['Fac'], strength=1.0, distance=0.08).outputs['Normal'], b.inputs['Normal'])
    return m


def ground(name, c1=(0.22, 0.19, 0.13, 1), c2=(0.34, 0.3, 0.2, 1), c3=(0.2, 0.24, 0.12, 1), scale=1.0):
    m, nt, b = _new(name)
    mp = _texcoord(nt, scale=(0.25 * scale, 0.25 * scale, 0.25 * scale))
    n = _noise(nt, mp.outputs['Vector'], scale=2.0, detail=10, rough=0.65, distortion=0.6, loc=(-420, 60))
    n2 = _noise(nt, mp.outputs['Vector'], scale=14.0, detail=6, rough=0.6, loc=(-420, -260))
    r = _ramp(nt, n.outputs['Fac'], [(0.25, c1), (0.55, c2), (0.82, c3)])
    nt.links.new(r.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.9
    bp = _bump(nt, n2.outputs['Fac'], strength=0.5, distance=0.08)
    nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    return m


def emission(name, color=(1.0, 0.55, 0.22, 1), strength=6.0, base=None):
    m, nt, b = _new(name)
    b.inputs['Base Color'].default_value = base or color
    b.inputs['Roughness'].default_value = 0.5
    if 'Emission Color' in b.inputs:
        b.inputs['Emission Color'].default_value = color
        b.inputs['Emission Strength'].default_value = strength
    return m


def water(name="water"):
    m, nt, b = _new(name)
    mp = _texcoord(nt, scale=(0.08, 0.08, 0.08))
    mp.name = "WaterMap"
    n1 = _noise(nt, mp.outputs['Vector'], scale=9.0, detail=6, rough=0.55, distortion=0.3, loc=(-420, 140))
    n2 = _noise(nt, mp.outputs['Vector'], scale=26.0, detail=4, rough=0.5, loc=(-420, -180))
    # dark olive-green silt-laden Bian river water
    r = _ramp(nt, n1.outputs['Fac'], [(0.2, (0.035, 0.042, 0.03, 1)), (0.8, (0.065, 0.072, 0.048, 1))])
    nt.links.new(r.outputs['Color'], b.inputs['Base Color'])
    b.inputs['Roughness'].default_value = 0.045
    b.inputs['IOR'].default_value = 1.333
    if 'Specular IOR Level' in b.inputs:
        b.inputs['Specular IOR Level'].default_value = 0.6
    bp = _bump(nt, n1.outputs['Fac'], strength=0.55, distance=0.18)
    bp2 = _bump(nt, n2.outputs['Fac'], strength=0.22, distance=0.06, loc=(60, -420))
    nt.links.new(bp.outputs['Normal'], bp2.inputs['Normal'])
    nt.links.new(bp2.outputs['Normal'], b.inputs['Normal'])
    return m


def build_all():
    wood("wood_beam", (0.1, 0.055, 0.03, 1), (0.22, 0.13, 0.07, 1), grain_axis='Z', rough=0.55)
    wood("wood_red", (0.24, 0.055, 0.03, 1), (0.4, 0.11, 0.055, 1), grain_axis='Z', rough=0.38, bump=0.2)
    wood("wood_plank", (0.25, 0.18, 0.11, 1), (0.45, 0.34, 0.22, 1), grain_axis='X', rough=0.68)
    wood("wood_grey", (0.17, 0.15, 0.13, 1), (0.36, 0.32, 0.27, 1), grain_axis='X', rough=0.75)
    wood("wood_dark", (0.06, 0.04, 0.025, 1), (0.13, 0.085, 0.05, 1), grain_axis='Z', rough=0.5)
    wood("wood_weathered", (0.22, 0.19, 0.15, 1), (0.34, 0.3, 0.24, 1), grain_axis='Z', rough=0.8)
    wood("wood_cinnabar", (0.25, 0.075, 0.04, 1), (0.44, 0.16, 0.085, 1), grain_axis='Z', rough=0.5, bump=0.12)
    wood("wood_cinnabar_x", (0.25, 0.075, 0.04, 1), (0.44, 0.16, 0.085, 1), grain_axis='X', rough=0.5, bump=0.12)
    wood("wood_sign", (0.035, 0.028, 0.02, 1), (0.09, 0.06, 0.035, 1), grain_axis='X', rough=0.32, bump=0.15)

    plaster("plaster_white", (0.72, 0.68, 0.58, 1), (0.5, 0.45, 0.35, 1))
    plaster("plaster_ochre", (0.56, 0.42, 0.26, 1), (0.35, 0.25, 0.14, 1))
    plaster("plaster_grey", (0.5, 0.48, 0.43, 1), (0.3, 0.28, 0.24, 1))

    brick("stone_ashlar", (0.38, 0.37, 0.34, 1), (0.3, 0.29, 0.27, 1), (0.14, 0.13, 0.12, 1),
          bw=0.85, bh=0.34, rough=0.8, bump=0.8, vertical=True)
    brick("stone_quay", (0.32, 0.31, 0.28, 1), (0.24, 0.23, 0.21, 1), (0.09, 0.085, 0.075, 1),
          bw=0.72, bh=0.3, rough=0.78, bump=0.9, vertical=True)
    brick("paving", (0.34, 0.32, 0.28, 1), (0.26, 0.25, 0.22, 1), (0.12, 0.11, 0.09, 1),
          bw=0.42, bh=0.32, rough=0.82, bump=0.7, offset=0.5)
    brick("city_brick", (0.33, 0.3, 0.26, 1), (0.27, 0.24, 0.2, 1), (0.12, 0.11, 0.09, 1),
          bw=0.5, bh=0.16, rough=0.85, bump=0.9, vertical=True)
    brick("stone_plain", (0.4, 0.39, 0.36, 1), (0.33, 0.32, 0.29, 1), (0.2, 0.19, 0.17, 1),
          bw=1.6, bh=1.0, rough=0.75, bump=0.35, offset=0.0)

    tiles("roof_tile", (0.075, 0.08, 0.085, 1), (0.16, 0.165, 0.16, 1), (0.13, 0.16, 0.09, 1))
    tiles("roof_tile_warm", (0.11, 0.1, 0.085, 1), (0.2, 0.18, 0.15, 1), (0.14, 0.16, 0.09, 1))

    cloth("cloth_cream", (0.62, 0.55, 0.4, 1), (0.78, 0.7, 0.52, 1))
    cloth("cloth_blue", (0.07, 0.12, 0.22, 1), (0.12, 0.19, 0.3, 1))
    cloth("cloth_indigo", (0.035, 0.06, 0.11, 1), (0.07, 0.11, 0.18, 1))
    cloth("cloth_red", (0.32, 0.055, 0.04, 1), (0.46, 0.09, 0.06, 1))
    cloth("cloth_ochre", (0.46, 0.3, 0.12, 1), (0.6, 0.42, 0.16, 1))
    cloth("cloth_brown", (0.2, 0.14, 0.085, 1), (0.3, 0.22, 0.13, 1))
    cloth("cloth_white", (0.68, 0.65, 0.58, 1), (0.82, 0.79, 0.7, 1), translucency=0.15)
    cloth("banner_silk", (0.55, 0.3, 0.1, 1), (0.72, 0.45, 0.18, 1), rough=0.6, weave=0.1)
    cloth("banner_blue", (0.07, 0.14, 0.28, 1), (0.11, 0.22, 0.4, 1), rough=0.6, weave=0.1)
    cloth("banner_dark", (0.06, 0.07, 0.09, 1), (0.12, 0.13, 0.16, 1), rough=0.65, weave=0.1)
    cloth("cloth_flag_white", (0.72, 0.68, 0.58, 1), (0.86, 0.82, 0.72, 1), rough=0.7, weave=0.1)
    cloth("awning_stripe", (0.3, 0.24, 0.15, 1), (0.44, 0.36, 0.22, 1), rough=0.85)
    cloth("cloth_burlap", (0.34, 0.27, 0.17, 1), (0.48, 0.4, 0.26, 1), rough=0.92, weave=0.5)
    cloth("banner_red", (0.34, 0.05, 0.035, 1), (0.5, 0.09, 0.05, 1), rough=0.62, weave=0.08)
    wood("boat_wood", (0.19, 0.115, 0.06, 1), (0.34, 0.22, 0.12, 1), grain_axis='X', rough=0.55, bump=0.4)
    ground("grain", (0.55, 0.44, 0.22, 1), (0.72, 0.6, 0.32, 1), (0.85, 0.75, 0.45, 1), scale=3.0)
    foliage("reeds_dry", (0.5, 0.42, 0.22, 1), (0.65, 0.55, 0.3, 1), (0.72, 0.62, 0.35, 1))
    foliage("far_leaf", (0.1, 0.14, 0.07, 1), (0.15, 0.2, 0.1, 1), (0.2, 0.24, 0.12, 1))

    mat_weave("mat_bamboo", (0.43, 0.32, 0.17, 1), (0.26, 0.19, 0.1, 1))
    mat_weave("mat_dark", (0.24, 0.19, 0.12, 1), (0.14, 0.11, 0.07, 1))

    pottery("pottery_brown", (0.14, 0.06, 0.03, 1), (0.26, 0.12, 0.06, 1), rough=0.24, coat=0.45)
    pottery("pottery_black", (0.025, 0.022, 0.02, 1), (0.06, 0.05, 0.04, 1), rough=0.18, coat=0.5)
    pottery("pottery_celadon", (0.22, 0.3, 0.26, 1), (0.36, 0.46, 0.4, 1), rough=0.2, coat=0.4)
    pottery("pottery_cream", (0.5, 0.44, 0.32, 1), (0.68, 0.6, 0.45, 1), rough=0.3, coat=0.3)

    metal("iron_dark", (0.09, 0.085, 0.08, 1), rough=0.55, metallic=0.7, bump=0.3)
    metal("brass", (0.62, 0.44, 0.16, 1), rough=0.32, metallic=1.0)
    metal("gold_text", (0.85, 0.62, 0.22, 1), rough=0.28, metallic=0.9, bump=0.05)
    metal("black_lacquer", (0.015, 0.013, 0.012, 1), rough=0.22, metallic=0.0, bump=0.05)

    foliage("leaf_willow", (0.2, 0.29, 0.08, 1), (0.44, 0.5, 0.15, 1), (0.66, 0.63, 0.25, 1))
    foliage("leaf_spring", (0.14, 0.24, 0.06, 1), (0.3, 0.42, 0.12, 1), (0.5, 0.56, 0.2, 1))
    foliage("leaf_blossom", (0.5, 0.32, 0.32, 1), (0.78, 0.55, 0.55, 1), (0.88, 0.72, 0.7, 1))
    bark("bark", (0.09, 0.075, 0.055, 1), (0.26, 0.21, 0.15, 1))
    ground("earth", (0.2, 0.17, 0.115, 1), (0.31, 0.27, 0.18, 1), (0.24, 0.25, 0.13, 1))
    ground("street_dirt", (0.26, 0.22, 0.155, 1), (0.35, 0.30, 0.21, 1), (0.3, 0.27, 0.18, 1), scale=1.5)
    ground("field_green", (0.17, 0.22, 0.09, 1), (0.27, 0.33, 0.13, 1), (0.36, 0.34, 0.19, 1), scale=1.6)
    ground("riverbed", (0.07, 0.06, 0.04, 1), (0.12, 0.1, 0.065, 1), (0.09, 0.085, 0.06, 1))
    ground("grass", (0.14, 0.2, 0.07, 1), (0.25, 0.32, 0.11, 1), (0.34, 0.34, 0.16, 1), scale=1.4)

    emission("lantern_glow", (1.0, 0.42, 0.14, 1), 7.0, base=(0.75, 0.3, 0.1, 1))
    emission("window_glow", (1.0, 0.6, 0.3, 1), 2.2, base=(0.6, 0.4, 0.2, 1))
    emission("hearth_glow", (1.0, 0.3, 0.08, 1), 10.0, base=(0.2, 0.05, 0.02, 1))
    emission("shop_interior", (1.0, 0.62, 0.3, 1), 1.4, base=(0.55, 0.38, 0.2, 1))
    water("water")
    return MATS
