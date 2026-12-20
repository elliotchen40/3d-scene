"""Lighting, sky, atmosphere and render/compositor setup."""
import math
import bpy
from mathutils import Vector


def setup_world(sun_elev=24.0, sun_az=38.0, strength=0.78, haze=(0.80, 0.73, 0.62)):
    scene = bpy.context.scene
    w = bpy.data.worlds.new("BianjingSky")
    scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputWorld')
    out.location = (600, 0)
    bg = nt.nodes.new('ShaderNodeBackground')
    bg.location = (380, 0)
    bg.inputs['Strength'].default_value = strength
    # sky gradient: warm hazy horizon -> pale blue-grey zenith
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    nt.links.new(tc.outputs['Generated'], sep.inputs['Vector'])
    # Generated z for world is direction z (-1..1)
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.location = (100, 60)
    cr = ramp.color_ramp
    cr.elements[0].position = 0.0
    cr.elements[0].color = (0.95, 0.80, 0.60, 1)
    cr.elements[1].position = 0.62
    cr.elements[1].color = (0.16, 0.33, 0.62, 1)
    e2 = cr.elements.new(0.10)
    e2.color = (0.78, 0.78, 0.74, 1)
    e3 = cr.elements.new(0.26)
    e3.color = (0.42, 0.58, 0.80, 1)
    nt.links.new(sep.outputs['Z'], ramp.inputs['Fac'])
    nt.links.new(tc.outputs['Generated'], ramp.inputs['Fac'])
    # use Z channel mapped 0..1 (world direction z is -1..1, remap)
    mr = nt.nodes.new('ShaderNodeMapRange')
    mr.location = (-100, 60)
    mr.inputs['From Min'].default_value = -0.05
    mr.inputs['From Max'].default_value = 1.0
    nt.links.new(sep.outputs['Z'], mr.inputs['Value'])
    nt.links.new(mr.outputs['Result'], ramp.inputs['Fac'])
    nt.links.new(ramp.outputs['Color'], bg.inputs['Color'])
    nt.links.new(bg.outputs['Background'], out.inputs['Surface'])

    # sun lamp
    sd = bpy.data.lights.new("Sun", 'SUN')
    sd.energy = 4.6
    sd.color = (1.0, 0.84, 0.66)
    sd.angle = math.radians(2.2)
    so = bpy.data.objects.new("Sun", sd)
    scene.collection.objects.link(so)
    el = math.radians(sun_elev)
    az = math.radians(sun_az)
    # sun direction: from az/elev towards scene; lamp points along -Z local
    d = Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)))
    so.rotation_mode = 'QUATERNION'
    so.rotation_quaternion = (-d).to_track_quat('-Z', 'Y')
    so.location = d * 120
    return so, w


def setup_render(res_x=1920, res_y=1080, samples=16, raytracing=False, shadows=True, fps=24):
    scene = bpy.context.scene
    r = scene.render
    r.engine = 'BLENDER_EEVEE_NEXT'
    r.resolution_x = res_x
    r.resolution_y = res_y
    r.resolution_percentage = 100
    r.fps = fps
    r.image_settings.file_format = 'PNG'
    r.image_settings.color_mode = 'RGB'
    r.film_transparent = False
    r.use_motion_blur = False
    ee = scene.eevee
    ee.taa_render_samples = samples
    ee.use_shadows = shadows
    ee.use_raytracing = raytracing
    try:
        ee.use_gtao = True
    except Exception:
        pass
    try:
        ee.use_volumetric_shadows = False
    except Exception:
        pass
    try:
        ee.use_bloom = True
    except Exception:
        pass
    # colour management
    scene.view_settings.view_transform = 'AgX'
    try:
        scene.view_settings.look = 'AgX - Medium High Contrast'
    except Exception:
        try:
            scene.view_settings.look = 'AgX - Base Contrast'
        except Exception:
            pass
    scene.view_settings.exposure = 0.22
    # depth pass for haze compositing
    vl = scene.view_layers[0]
    vl.use_pass_z = True
    vl.use_pass_mist = True


def setup_compositor(haze=(0.84, 0.80, 0.72), fog_density=0.0026, fog_max=0.24,
                     bloom_threshold=0.9, bloom_size=7, vignette=True, grain=False):
    scene = bpy.context.scene
    scene.use_nodes = True
    nt = scene.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    rl = nt.nodes.new('CompositorNodeRLayers')
    rl.location = (-800, 0)
    comp = nt.nodes.new('CompositorNodeComposite')
    comp.location = (900, 0)

    # ---- distance haze from Z pass ----
    mr = nt.nodes.new('CompositorNodeMapRange')
    mr.location = (-560, 160)
    mr.inputs['From Min'].default_value = 6.0
    mr.inputs['From Max'].default_value = 1100.0
    mr.inputs['To Min'].default_value = 0.0
    mr.inputs['To Max'].default_value = 1.0
    nt.links.new(rl.outputs['Depth'], mr.inputs['Value'])
    pw = nt.nodes.new('CompositorNodeMath')
    pw.operation = 'POWER'
    pw.location = (-360, 160)
    pw.inputs[1].default_value = 0.72
    nt.links.new(mr.outputs['Value'], pw.inputs[0])
    mul = nt.nodes.new('CompositorNodeMath')
    mul.operation = 'MULTIPLY'
    mul.location = (-180, 160)
    mul.inputs[1].default_value = fog_max
    nt.links.new(pw.outputs[0], mul.inputs[0])
    fogmix = nt.nodes.new('CompositorNodeMixRGB')
    fogmix.blend_type = 'MIX'
    fogmix.location = (40, 80)
    fogmix.inputs[2].default_value = (haze[0], haze[1], haze[2], 1)
    nt.links.new(mul.outputs[0], fogmix.inputs[0])
    nt.links.new(rl.outputs['Image'], fogmix.inputs[1])

    # ---- warm bloom ----
    glare = nt.nodes.new('CompositorNodeGlare')
    glare.location = (280, 80)
    glare.glare_type = 'BLOOM'
    try:
        glare.quality = 'MEDIUM'
    except Exception:
        pass
    for key, val in (('Threshold', bloom_threshold), ('Strength', 0.35), ('Size', 0.55),
                     ('Saturation', 0.9)):
        if key in glare.inputs:
            try:
                glare.inputs[key].default_value = val
            except Exception:
                pass
    nt.links.new(fogmix.outputs['Image'], glare.inputs['Image'])

    last = glare.outputs['Image']
    if vignette:
        ell = nt.nodes.new('CompositorNodeEllipseMask')
        ell.location = (500, -240)
        try:
            ell.inputs['Size'].default_value = (0.98, 0.98)
        except Exception:
            pass
        blur = nt.nodes.new('CompositorNodeBlur')
        blur.location = (700, -240)
        try:
            blur.inputs['Size'].default_value = (260.0, 260.0)
        except Exception:
            try:
                blur.inputs['Size'].default_value = 260.0
            except Exception:
                pass
        nt.links.new(ell.outputs['Mask'], blur.inputs['Image'])
        vm = nt.nodes.new('CompositorNodeMixRGB')
        vm.blend_type = 'MULTIPLY'
        vm.location = (760, 60)
        vm.inputs[0].default_value = 0.30
        nt.links.new(last, vm.inputs[1])
        nt.links.new(blur.outputs['Image'], vm.inputs[2])
        last = vm.outputs['Image']

    nt.links.new(last, comp.inputs['Image'])
    return nt
