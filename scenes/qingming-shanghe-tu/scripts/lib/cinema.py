"""Cinematic multi-shot camera rig + world animation (water, flags, boats, smoke)."""
import math
import random
import bpy
from mathutils import Vector

FPS = 24
TOTAL_FRAMES = 1440  # 60 s @ 24 fps

SHOTS = [
    dict(name="Shot01_DawnWillows", start=1, end=216, lens=30,
         cam=[(-152, 30, 24), (-136, 26, 20), (-118, 20, 14)],
         look=[(-72, 0, 2.5), (-58, 0, 3.0), (-44, 0, 3.2)], fstop=8.0, dof=False),
    dict(name="Shot02_FollowBarge", start=216, end=432, lens=38,
         cam=[(-60, -2.4, 3.0), (-44, -2.8, 2.8), (-24, -2.0, 2.55)],
         look=[(-36, -2.6, 2.4), (-20, -2.0, 3.0), (0, -0.8, 4.0)], fstop=4.0, dof=True),
    dict(name="Shot03_OverBridge", start=432, end=648, lens=30,
         cam=[(-17, -9.5, 8.0), (-13, -3.0, 9.8), (-8.5, 3.0, 11.8)],
         look=[(0, -1, 6.4), (0, 1, 6.2), (2.5, 4, 6.0)], fstop=5.6, dof=False),
    dict(name="Shot04_UnderArch", start=648, end=864, lens=32,
         cam=[(-24, 9.2, 3.0), (-17.5, 9.0, 2.3), (-13.0, 4.0, 1.95)],
         look=[(0, -1.0, 3.6), (0, 0.0, 3.3), (0, 1.2, 3.1)], fstop=4.0, dof=True),
    dict(name="Shot05_StreetDolly", start=864, end=1080, lens=42,
         cam=[(34, 17.6, 3.25), (47, 17.5, 3.3), (60, 17.2, 3.25)],
         look=[(48, 17.4, 3.1), (61, 17.4, 3.2), (74, 17.3, 3.5)], fstop=2.4, dof=True),
    dict(name="Shot06_CityGate", start=1080, end=1260, lens=24,
         cam=[(56, 17.5, 2.8), (66, 17.4, 3.2), (75, 17.4, 4.2)],
         look=[(96, 17.4, 8.0), (96, 17.4, 9.0), (96, 17.4, 10.0)], fstop=5.6, dof=False),
    dict(name="Shot07_CraneOut", start=1260, end=1440, lens=28,
         cam=[(94, 10, 12.5), (86, 7, 18.5), (70, 4, 27)],
         look=[(24, 0, 4.5), (12, 0, 4.0), (0, 0, 4.0)], fstop=8.0, dof=False),
]


def _interp_keyframes(ob, path, values, frames, index=-1):
    for val, f in zip(values, frames):
        if index >= 0:
            getattr(ob, path)[index] = val
        else:
            setattr(ob, path, val)
        ob.keyframe_insert(data_path=path, frame=f, index=index)


def build_cameras(scene=None):
    scene = scene or bpy.context.scene
    coll = bpy.data.collections.new("Cameras")
    scene.collection.children.link(coll)
    cams = []
    for i, shot in enumerate(SHOTS):
        cd = bpy.data.cameras.new(shot["name"])
        cd.lens = shot["lens"]
        cd.sensor_width = 36.0
        cd.sensor_fit = 'HORIZONTAL'
        cd.clip_start = 0.1
        cd.clip_end = 2000.0
        cam = bpy.data.objects.new("CAM_" + shot["name"], cd)
        coll.objects.link(cam)
        # target empty
        tgt = bpy.data.objects.new("TGT_" + shot["name"], None)
        tgt.empty_display_size = 1.0
        coll.objects.link(tgt)

        frames = [shot["start"], (shot["start"] + shot["end"]) // 2, shot["end"]]
        for f, p in zip(frames, shot["cam"]):
            cam.location = p
            cam.keyframe_insert(data_path="location", frame=f)
        for f, p in zip(frames, shot["look"]):
            tgt.location = p
            tgt.keyframe_insert(data_path="location", frame=f)
        # linear-ish smooth bezier
        for ob in (cam, tgt):
            if ob.animation_data and ob.animation_data.action:
                for fc in ob.animation_data.action.fcurves:
                    for kp in fc.keyframe_points:
                        kp.interpolation = 'BEZIER'
                        kp.handle_left_type = 'AUTO_CLAMPED'
                        kp.handle_right_type = 'AUTO_CLAMPED'

        con = cam.constraints.new('TRACK_TO')
        con.target = tgt
        con.track_axis = 'TRACK_NEGATIVE_Z'
        con.up_axis = 'UP_Y'
        if shot["dof"]:
            cd.dof.use_dof = True
            cd.dof.focus_object = tgt
            cd.dof.aperture_fstop = shot["fstop"]
            cd.dof.aperture_blades = 7
        # timeline marker for playback
        m = scene.timeline_markers.new(shot["name"], frame=shot["start"])
        m.camera = cam
        cams.append({"shot": shot, "cam": cam, "target": tgt})
    scene.camera = cams[0]["cam"]
    return cams


def animate_water(mats, frames=(1, TOTAL_FRAMES)):
    mat = mats["water"]
    nt = mat.node_tree
    mp = nt.nodes.get("WaterMap")
    if mp is None:
        return
    loc = mp.inputs['Location']
    # flow towards +X (downstream/east); animate mapping location negated
    loc.default_value = (0.0, 0.0, 0.0)
    loc.keyframe_insert(data_path="default_value", frame=frames[0])
    loc.default_value = (-7.0, -2.5, 0.0)
    loc.keyframe_insert(data_path="default_value", frame=frames[1])
    if nt.animation_data and nt.animation_data.action:
        for fc in nt.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = 'LINEAR'


def animate_flags(flag_objs):
    """flag_objs: list of cloth mesh objects; add wind wave modifiers."""
    for i, cl in enumerate(flag_objs):
        if cl is None or cl.type != 'MESH':
            continue
        # ensure enough subdivision for wave
        w = cl.modifiers.new("WindWave", 'WAVE')
        w.use_x = True
        w.use_y = False
        w.use_cyclic = False
        w.use_normal = True
        w.height = 0.10
        w.width = 0.85
        w.narrowness = 1.4
        w.speed = 0.045
        w.time_offset = -i * 7.0
        w.start_position_x = -0.2
        w.start_position_y = 0.0
        # keep the pole edge fixed
        vg = cl.vertex_groups.new(name="edge_fixed")
        me = cl.data
        # UV u=0 is left edge; weight by x
        xs = [(v.co.x, v.index) for v in me.vertices]
        if xs:
            minx = min(x[0] for x in xs)
            maxx = max(x[0] for x in xs)
        # wave along x direction across the flag's width; blend so that top corner fixed
        for v in me.vertices:
            # weight smaller near top edge (z high)
            verts = me.vertices
        w.vertex_group = ""
        # subtle vertex-group-free approach: just reduce height
        w.height = 0.075


def animate_boats(boats, total_frames=TOTAL_FRAMES, fps=FPS):
    """Add natural rocking/bobbing keyframes to boat root empties."""
    rng = random.Random(2026)
    for kind, root, pitch_amp, roll_amp in boats:
        try:
            root.rotation_mode = 'XYZ'
        except Exception:
            pass
        base_z = 0.0
        # amplitudes (radians)
        A_pitch = math.radians(0.9 * pitch_amp)
        A_roll = math.radians(2.2 * roll_amp)
        A_heave = 0.035 * pitch_amp + 0.01
        ph1 = rng.uniform(0, 6.28)
        ph2 = rng.uniform(0, 6.28)
        ph3 = rng.uniform(0, 6.28)
        w1 = 2 * math.pi / rng.uniform(110, 170)   # frames per cycle (4.5-7 s)
        w2 = 2 * math.pi / rng.uniform(90, 140)
        w3 = 2 * math.pi / rng.uniform(120, 190)
        step = 18
        for f in range(1, total_frames + 1, step):
            t = f - 1
            root.rotation_euler = (A_pitch * math.sin(w1 * t + ph1),
                                   A_roll * math.sin(w2 * t + ph2),
                                   root.rotation_euler[2])
            root.location.z = base_z + A_heave * math.sin(w3 * t + ph3)
            root.keyframe_insert(data_path="rotation_euler", frame=f)
            root.keyframe_insert(data_path="location", frame=f)
        if root.animation_data and root.animation_data.action:
            for fc in root.animation_data.action.fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation = 'BEZIER'


def animate_smoke(smoke_empties, total_frames=TOTAL_FRAMES):
    for i, e in enumerate(smoke_empties):
        base = e.location.copy()
        e.keyframe_insert(data_path="location", frame=1)
        e.location = (base.x + 0.6, base.y + 0.3, base.z + 0.4)
        e.keyframe_insert(data_path="location", frame=total_frames)
        if e.animation_data and e.animation_data.action:
            for fc in e.animation_data.action.fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation = 'LINEAR'
