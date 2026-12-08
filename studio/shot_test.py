# Blender 4.2 test shot: a toy-style boy walks up a foggy night street to a ringing red payphone.
import bpy, math, sys, os
from mathutils import Vector
argv = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
OUT = argv[0] if argv else '/tmp/out/'
ENGINE = argv[1] if len(argv) > 1 else 'CYCLES'
FA = int(argv[2]) if len(argv) > 2 else 0
FB = int(argv[3]) if len(argv) > 3 else 0
FAST = ENGINE == 'FAST'
if FAST: ENGINE = 'CYCLES'
FPS, SECS = 24, 5
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = FPS; sc.frame_start = 1; sc.frame_end = FPS * SECS
sc.render.resolution_x, sc.render.resolution_y = 720, 1280
sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 92
sc.render.filepath = OUT
if ENGINE == 'CYCLES':
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 12 if FAST else 24; sc.cycles.use_denoising = True
    sc.cycles.use_adaptive_sampling = True; sc.render.use_persistent_data = True
    if FAST: sc.render.resolution_percentage = 75
    sc.cycles.max_bounces = 4; sc.cycles.volume_bounces = 0
else:
    sc.render.engine = 'BLENDER_EEVEE_NEXT'; sc.eevee.taa_render_samples = 32
    sc.eevee.use_volumetric_shadows = True if hasattr(sc.eevee, 'use_volumetric_shadows') else False
sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Punchy'

def mat(name, col, rough=.5, emit=None, strength=0, metal=0, alpha=1):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metal
    if emit: b.inputs['Emission Color'].default_value = (*emit, 1); b.inputs['Emission Strength'].default_value = strength
    if alpha < 1:
        b.inputs['Alpha'].default_value = alpha
        b.inputs['Transmission Weight'].default_value = 0.9
    return m
def box(name, loc, size, m, bevel=0.0, parent=None):
    bpy.ops.mesh.primitive_cube_add(location=loc); o = bpy.context.object; o.name = name
    o.scale = (size[0] / 2, size[1] / 2, size[2] / 2); bpy.ops.object.transform_apply(scale=True)
    if bevel:
        bv = o.modifiers.new('bev', 'BEVEL'); bv.width = bevel; bv.segments = 4
    o.data.materials.append(m)
    if parent: setp(o, parent)
    bpy.ops.object.shade_smooth() if bevel else None
    return o
def cyl(name, loc, r, h, m, verts=32, rot=(0, 0, 0), parent=None):
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=h, location=loc, rotation=rot); o = bpy.context.object; o.name = name
    o.data.materials.append(m); bpy.ops.object.shade_smooth()
    bv = o.modifiers.new('bev', 'BEVEL'); bv.width = r * 0.25; bv.segments = 4
    if parent: setp(o, parent)
    return o
def sph(name, loc, r, m, parent=None):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc); o = bpy.context.object; o.name = name
    o.data.materials.append(m); bpy.ops.object.shade_smooth()
    if parent: setp(o, parent)
    return o
def setp(o, parent):
    bpy.context.view_layer.update(); o.parent = parent; o.matrix_parent_inverse = parent.matrix_world.inverted()
def empty(name, loc, parent=None):
    o = bpy.data.objects.new(name, None); bpy.context.collection.objects.link(o); o.location = loc
    if parent: setp(o, parent)
    return o

# ---------- world: night sky + fog ----------
w = bpy.data.worlds.new('night'); sc.world = w; w.use_nodes = True
w.node_tree.nodes['Background'].inputs['Color'].default_value = (0.01, 0.018, 0.04, 1)
w.node_tree.nodes['Background'].inputs['Strength'].default_value = 1.0
# fog volume box
fogm = bpy.data.materials.new('fog'); fogm.use_nodes = True; nt = fogm.node_tree
nt.nodes.remove(nt.nodes['Principled BSDF']); vs = nt.nodes.new('ShaderNodeVolumeScatter')
vs.inputs['Density'].default_value = 0.035; vs.inputs['Color'].default_value = (0.6, 0.7, 0.9, 1)
nt.links.new(vs.outputs[0], nt.nodes['Material Output'].inputs['Volume'])
fog = None if FAST else box('fog', (0, 10, 6), (40, 60, 12), fogm)

# ---------- street ----------
road = mat('road', (0.02, 0.022, 0.026), rough=0.18)
walk = mat('walk', (0.06, 0.06, 0.065), rough=0.45)
box('road', (0, 15, -0.05), (8, 60, 0.1), road)
for sx in (-5.5, 5.5): box('walk' + str(sx), (sx, 15, 0.05), (3, 60, 0.2), walk)
line = mat('line', (0.8, 0.6, 0.1), rough=0.4)
for i in range(12): box(f'dash{i}', (0, -2 + i * 4.5, 0.01), (0.15, 2, 0.02), line)
# houses with glowing windows
wall_cols = [(0.18, 0.1, 0.08), (0.12, 0.13, 0.16), (0.2, 0.17, 0.12), (0.1, 0.12, 0.1)]
win = mat('win', (0.9, 0.6, 0.3), emit=(1.0, 0.62, 0.28), strength=6)
dark = mat('darkwin', (0.02, 0.02, 0.03), rough=0.1)
roofm = mat('roof', (0.05, 0.05, 0.06), rough=0.7)
for side in (-1, 1):
    for i in range(6):
        x = side * 10.5; y = 2 + i * 8; h = 5 + (i * 37 % 3)
        box(f'house{side}{i}', (x, y, h / 2), (6, 7, h), mat(f'wall{side}{i}', wall_cols[(i + side) % 4], rough=0.8))
        bpy.ops.mesh.primitive_cone_add(vertices=4, radius1=5.2, depth=2.2, location=(x, y, h + 1.1), rotation=(0, 0, math.pi / 4))
        r = bpy.context.object; r.scale = (0.8, 1.05, 1); r.data.materials.append(roofm)
        for wz in (1.6, 3.6):
            for wy in (-1.6, 1.6):
                lit = (i * 7 + int(wz) + int(wy * 3) + side) % 4 == 0
                box(f'win{side}{i}{wz}{wy}', (x - side * 3.01, y + wy, wz), (0.05, 1.1, 1.3), win if lit else dark)
# street lamps
pole = mat('pole', (0.03, 0.03, 0.035), metal=0.8, rough=0.35)
bulb = mat('bulb', (1, 0.8, 0.5), emit=(1, 0.7, 0.4), strength=40)
for i, (x, y) in enumerate([(-4.6, 4), (4.6, 12), (-4.6, 22), (4.6, 32)]):
    cyl(f'pole{i}', (x, y, 2.5), 0.08, 5, pole)
    sph(f'bulb{i}', (x, y, 5.1), 0.25, bulb)
    bpy.ops.object.light_add(type='POINT', location=(x, y, 4.8)); L = bpy.context.object; L.data.energy = 900; L.data.color = (1, 0.72, 0.42); L.data.shadow_soft_size = 0.4
# moon + moonlight
sph('moon', (-8, 70, 26), 3.2, mat('moon', (1, 1, 1), emit=(0.75, 0.85, 1.0), strength=12))
bpy.ops.object.light_add(type='SUN', rotation=(math.radians(55), 0, math.radians(200))); s = bpy.context.object; s.data.energy = 0.35; s.data.color = (0.55, 0.7, 1.0)

# ---------- red payphone booth ----------
red = mat('red', (0.55, 0.03, 0.03), rough=0.35)
glass = mat('glass', (0.7, 0.8, 0.9), rough=0.05, alpha=0.2)
booth = empty('booth', (3.6, 16, 0.15))
box('b_back', (3.6, 16.55, 1.4), (1.2, 0.1, 2.6), red, 0.02, booth)
for dx in (-0.55, 0.55): box(f'b_side{dx}', (3.6 + dx, 16, 1.4), (0.1, 1.2, 2.6), red, 0.02, booth)
box('b_top', (3.6, 16, 2.8), (1.3, 1.3, 0.3), red, 0.04, booth)
box('b_glass', (3.6, 15.45, 1.4), (1.0, 0.04, 2.4), glass)
boothlight = mat('blight', (1, 0.9, 0.7), emit=(0.8, 0.9, 1.0), strength=25)
box('b_lamp', (3.6, 16, 2.6), (0.6, 0.6, 0.05), boothlight)
bpy.ops.object.light_add(type='POINT', location=(3.6, 16, 2.3)); bl = bpy.context.object; bl.data.energy = 120; bl.data.color = (0.7, 0.85, 1.0)
phone = box('phone', (3.6, 16.45, 1.6), (0.35, 0.12, 0.55), mat('silver', (0.6, 0.62, 0.65), metal=0.9, rough=0.3), 0.02)
# ringing shake on the phone
for f in range(1, FPS * SECS + 1):
    ring = (f // 12) % 2 == 0
    phone.rotation_euler = (0, math.radians(4 if (ring and f % 2) else -4 if ring else 0), 0)
    phone.keyframe_insert('rotation_euler', frame=f)

# ---------- toy character ----------
skin = mat('skin', (0.85, 0.62, 0.48), rough=0.6)
hood = mat('hood', (0.55, 0.04, 0.05), rough=0.7)
jean = mat('jean', (0.08, 0.15, 0.35), rough=0.8)
shoe = mat('shoe', (0.05, 0.05, 0.05), rough=0.6)
hair = mat('hair', (0.16, 0.08, 0.04), rough=0.8)
eyew = mat('eyew', (0.95, 0.95, 0.95), rough=0.3)
eyeb = mat('eyeb', (0.02, 0.02, 0.02), rough=0.1)
def character(name, loc):
    root = empty(name, loc)
    hips = empty(name + '_hips', (loc[0], loc[1], loc[2] + 0.95), root)
    box(name + '_torso', (loc[0], loc[1], loc[2] + 1.35), (0.7, 0.42, 0.8), hood, 0.08, hips)
    head = empty(name + '_neck', (loc[0], loc[1], loc[2] + 1.75), hips)
    cyl(name + '_head', (loc[0], loc[1], loc[2] + 2.1), 0.36, 0.62, skin, parent=head)
    box(name + '_hair', (loc[0], loc[1] + 0.04, loc[2] + 2.42), (0.78, 0.76, 0.18), hair, 0.08, head)
    for ex in (-0.13, 0.13):
        sph(name + f'_eye{ex}', (loc[0] + ex, loc[1] - 0.33, loc[2] + 2.15), 0.085, eyew, head)
        sph(name + f'_pupil{ex}', (loc[0] + ex, loc[1] - 0.405, loc[2] + 2.15), 0.045, eyeb, head)
        box(name + f'_brow{ex}', (loc[0] + ex, loc[1] - 0.36, loc[2] + 2.3), (0.16, 0.03, 0.035), hair, 0, head)
    box(name + '_mouth', (loc[0], loc[1] - 0.36, loc[2] + 1.97), (0.12, 0.02, 0.03), eyeb, 0, head)
    limbs = {}
    for sx, nm in ((-0.48, 'armL'), (0.48, 'armR')):
        p = empty(name + '_' + nm, (loc[0] + sx, loc[1], loc[2] + 1.68), hips)
        box(name + '_' + nm + 'm', (loc[0] + sx, loc[1], loc[2] + 1.36), (0.24, 0.24, 0.66), hood, 0.06, p)
        sph(name + '_' + nm + 'h', (loc[0] + sx, loc[1], loc[2] + 0.98), 0.12, skin, p)
        limbs[nm] = p
    for sx, nm in ((-0.17, 'legL'), (0.17, 'legR')):
        p = empty(name + '_' + nm, (loc[0] + sx, loc[1], loc[2] + 0.95), hips)
        box(name + '_' + nm + 'm', (loc[0] + sx, loc[1], loc[2] + 0.55), (0.3, 0.32, 0.8), jean, 0.05, p)
        box(name + '_' + nm + 's', (loc[0] + sx, loc[1] - 0.05, loc[2] + 0.1), (0.32, 0.46, 0.2), shoe, 0.06, p)
        limbs[nm] = p
    return root, hips, head, limbs
kid, hips, head, limbs = character('kid', (1.2, 6, 0.15))
# walk toward the booth for 3.2 s, then stop and look at it
walk_end = int(FPS * 3.4)
for f in range(1, FPS * SECS + 1):
    t = (f - 1) / FPS
    walking = f <= walk_end
    ph = t * 2 * math.pi * 1.6
    k = 1.0 if walking else max(0, 1 - (f - walk_end) / 8)
    kid.location = (1.2 + 1.6 * min(t, 3.4) / 3.4, 6 + 8.2 * min(t, 3.4) / 3.4 * (1 - 0.08 * (t > 3.4)), 0.15)
    kid.rotation_euler = (0, 0, math.radians(180 + 14 * min(1, t / 3.4)))
    hips.location.z = 0.95 + 0.15 + abs(math.sin(ph)) * 0.06 * k
    limbs['legL'].rotation_euler = (math.sin(ph) * 0.6 * k, 0, 0)
    limbs['legR'].rotation_euler = (-math.sin(ph) * 0.6 * k, 0, 0)
    limbs['armL'].rotation_euler = (-math.sin(ph) * 0.5 * k, 0, 0)
    limbs['armR'].rotation_euler = (math.sin(ph) * 0.5 * k, 0, 0)
    look = 0 if walking else min(1, (f - walk_end) / 10)
    head.rotation_euler = (math.radians(6 * look), 0, math.radians(-25 * look))
    for o in (kid, hips, limbs['legL'], limbs['legR'], limbs['armL'], limbs['armR'], head):
        o.keyframe_insert('location' if o in (kid, hips) else 'rotation_euler', frame=f)
        if o is kid: o.keyframe_insert('rotation_euler', frame=f)

# ---------- camera: low tracking shot behind/side the boy ----------
bpy.ops.object.camera_add(); cam = bpy.context.object; sc.camera = cam
cam.data.lens = 32; cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 2.2
tgt = empty('camtarget', (2, 10, 1.6)); cam.data.dof.focus_object = tgt
tc = cam.constraints.new('TRACK_TO'); tc.target = tgt; tc.track_axis = 'TRACK_NEGATIVE_Z'; tc.up_axis = 'UP_Y'
for f, (cp, tp) in {1: ((-1.8, 1.0, 1.4), (1.6, 7.5, 1.6)), FPS * SECS: ((-0.6, 9.0, 1.7), (3.4, 15.6, 1.7))}.items():
    cam.location = cp; tgt.location = tp
    cam.keyframe_insert('location', frame=f); tgt.keyframe_insert('location', frame=f)
os.makedirs(os.path.dirname(OUT), exist_ok=True)
if FA: sc.frame_start = FA
if FB: sc.frame_end = FB
bpy.ops.render.render(animation=True)
