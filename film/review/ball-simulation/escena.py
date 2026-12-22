"""P53: Pancracio (Rigify mannequin, 1.70 m, heavyset) straightens up after counting the balls, turns and starts
walking behind the table; as he passes, his hip brushes the table edge. Table and balls are rigid bodies
(Bullet); the mannequin's segments are kinematic colliders. Table coordinates: origin at the left corner of the
tabletop, x along the length (1.80 m), y across the width (0.893 m), z = 0 on the tabletop, floor at −0.78 m.
Usage: blender -b -P escena.py -- <parametros.json> <salida_dir>"""
import bpy, json, os, sys, math
from mathutils import Matrix, Vector, Euler
# the animatic (maniqui.py): ANIMATICA; otherwise the published copy's (film/animatic) or the simulation's
AQUI = os.path.dirname(os.path.realpath(__file__))
ANIMATICA = os.environ.get('ANIMATICA')
if ANIMATICA and not os.path.isdir(ANIMATICA):
    sys.exit(f'ANIMATICA no es una carpeta: {ANIMATICA}')
if not ANIMATICA:
    ANIMATICA = os.path.join(AQUI, '../../animatic')
    if not os.path.isdir(ANIMATICA):
        ANIMATICA = os.path.join(AQUI, '../../../../animatica')
sys.path.insert(0, os.path.abspath(ANIMATICA))
args = sys.argv[sys.argv.index('--') + 1:]
PR = json.load(open(args[0])); OUT = args[1]
bpy.ops.wm.read_factory_settings(use_empty=True)
import maniqui
S = bpy.context.scene; S.render.fps = 24; S.frame_start = 1; S.frame_end = PR.get('frames', 120)
col = S.collection
FPS = 24
def mat(n, rgb):
    m = bpy.data.materials.new(n); m.diffuse_color = (*rgb, 1); return m
M_MESA, M_PATA, M_SUELO = mat('mesa', (0.08, 0.25, 0.15)), mat('pata', (0.3, 0.18, 0.1)), mat('suelo', (0.6, 0.45, 0.25))
M_NEG, M_BLA, M_URNA = mat('negra', (0.02, 0.02, 0.02)), mat('blanca', (0.95, 0.95, 0.9)), mat('urna', (0.25, 0.12, 0.06))
def caja(nombre, p0, p1, m):
    bpy.ops.mesh.primitive_cube_add(location=[(a + b) / 2 for a, b in zip(p0, p1)])
    o = bpy.context.object; o.name = nombre; o.scale = [abs(b - a) / 2 for a, b in zip(p0, p1)]
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True); o.data.materials.append(m); return o
H, L, W = 0.78, 1.8, 0.893
# floor
suelo = caja('suelo', (-3, -3, -H - 0.1), (5, 5, -H), M_SUELO)
# table: tabletop + legs in a single mesh
top = caja('mesa', (0, 0, -0.035), (L, W, 0), M_MESA)
patas = [caja('p', (x, y, -H), (x + 0.06, y + 0.06, -0.035), M_PATA) for x, y in ((0.03, 0.03), (L - 0.09, 0.03), (0.03, W - 0.09), (L - 0.09, W - 0.09))]
bpy.ops.object.select_all(action='DESELECT')
for o in [top] + patas: o.select_set(True)
bpy.context.view_layer.objects.active = top; bpy.ops.object.join()
mesa = top
bpy.ops.object.origin_set(type='ORIGIN_CENTER_OF_VOLUME')
urna = caja('urna', (1.40, 0.15, 0), (1.68, 0.45, 0.30), M_URNA); urna.parent = mesa; urna.matrix_parent_inverse = mesa.matrix_world.inverted()
for cx_, cy_, mm in ((0.25, 0.25, M_BLA), (0.60, 0.22, M_NEG)):
    bpy.ops.mesh.primitive_cylinder_add(radius=0.075, depth=0.07, location=(cx_, cy_, 0.035)); cu = bpy.context.object; cu.data.materials.append(mm); cu.parent = mesa; cu.matrix_parent_inverse = mesa.matrix_world.inverted()
# rigid bodies
bpy.ops.rigidbody.world_add(); rw = S.rigidbody_world
rw.substeps_per_frame = PR.get('substeps', 40); rw.solver_iterations = 60
rw.point_cache.frame_start = 1; rw.point_cache.frame_end = S.frame_end
def rb(o, tipo, masa=1, forma='CONVEX_HULL', fr=0.5, rest=0.2, cin=False, lin=0.04, ang=0.1):
    bpy.context.view_layer.objects.active = o; o.select_set(True); bpy.ops.rigidbody.object_add()
    r = o.rigid_body; r.type = tipo; r.mass = masa; r.collision_shape = forma; r.friction = fr; r.restitution = rest
    r.kinematic = cin; r.linear_damping = lin; r.angular_damping = ang; r.use_margin = True; r.collision_margin = 0.0005
    o.select_set(False); return r
rb(suelo, 'PASSIVE', forma='BOX', fr=0.6, rest=PR.get('rest_suelo', 0.45))
rb(mesa, 'ACTIVE', masa=PR.get('masa_mesa', 18), forma='CONVEX_HULL', fr=PR.get('fr_mesa', 0.35), rest=0.05)
bolas = []
for nombre, p, m in PR['bolas']:
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.016, location=(p[0], p[1], 0.0165), segments=20, ring_count=10)
    b = bpy.context.object; b.name = nombre; b.data.materials.append(M_NEG if m == 'n' else M_BLA)
    bpy.ops.object.shade_smooth()
    rb(b, 'ACTIVE', masa=0.012, forma='SPHERE', fr=PR.get('fr_bola', 0.5), rest=0.35, lin=PR.get('lin_bola', 0.25), ang=PR.get('ang_bola', 0.5))
    bolas.append(b)
# mannequin
datos = {'color': '#4d3a30', 'figura': 'corpulento'}
arm, _ = maniqui.crear('Pancracio', datos, col, rotulo_visible=False)
esc = 1.70 / 1.98; arm.scale = (esc, esc, esc)
for pb in arm.pose.bones: pb.rotation_mode = 'XYZ'
# colliders: hip and thigh capsules
for o in list(col.objects):
    if not PR.get('sin_colision') and o.name.startswith('Pancracio ') and any(h in o.name for h in PR.get('colisionan', ['spine', 'spine.001', 'thigh'])) and o.type == 'MESH' and o.name.split(' ',1)[1] in PR.get('colisionan', ['spine', 'spine.001', 'thigh.L', 'thigh.R']):
        rb(o, 'PASSIVE', forma='CONVEX_HULL', cin=True, fr=0.4, rest=0.0)
# animation: keyframes (frame, x, y, heading_deg, torso_bend, step_phase)
IKL = bpy.data.objects['Pancracio mano.L']; IKR = bpy.data.objects['Pancracio mano.R']
MANO_MESA = {'L': PR['mano_mesa_L'], 'R': PR['mano_mesa_R']}
PIES = {}; PUNTAS = {}
if PR.get('pies_ik'):
    for lado, sg in (('L', 1), ('R', -1)):
        e = bpy.data.objects.new(f'Pancracio pie.{lado}', None); col.objects.link(e); PIES[lado] = e
        polo = bpy.data.objects.new(f'Pancracio rodilla.{lado}', None); col.objects.link(polo); polo.parent = arm
        polo.location = (sg * 0.15, -0.8, 0.55)          # in front of the knee (the mannequin faces −Y)
        ik = arm.pose.bones[f'shin.{lado}'].constraints.new('IK'); ik.target = e; ik.pole_target = polo; ik.pole_angle = -1.5708; ik.chain_count = 2
        if PR.get('puntas'):
            pt = bpy.data.objects.new(f'Pancracio punta.{lado}', None); col.objects.link(pt); PUNTAS[lado] = pt
            dt = arm.pose.bones[f'foot.{lado}'].constraints.new('DAMPED_TRACK'); dt.target = pt; dt.track_axis = 'TRACK_Y'
def clave(f, x, y, rumbo, flex, fase, manos, pieL=None, pieR=None, puntaL=None, puntaR=None, dz=0.0):
    arm.location = (x, y, -H + dz); arm.rotation_euler = (0, 0, math.radians(rumbo)); arm.keyframe_insert('location', frame=f); arm.keyframe_insert('rotation_euler', frame=f)
    pb = arm.pose.bones
    for h in ('spine.001', 'spine.002', 'spine.003'):
        pb[h].rotation_euler = (math.radians(flex / 3), 0, 0); pb[h].keyframe_insert('rotation_euler', frame=f)
    a = PR.get('amp_paso', 24) * math.sin(fase) * (1 - manos)
    for lado, s_ in (('L', 1), ('R', -1)):
        pb[f'thigh.{lado}'].rotation_euler = (math.radians(s_ * a), 0, 0); pb[f'thigh.{lado}'].keyframe_insert('rotation_euler', frame=f)
        rod = max(0.0, -s_ * math.cos(fase)) * 35 * (1 - manos)
        pb[f'shin.{lado}'].rotation_euler = (math.radians(rod), 0, 0); pb[f'shin.{lado}'].keyframe_insert('rotation_euler', frame=f)
        ik = pb[f'forearm.{lado}'].constraints['IK']; ik.influence = 1.0; ik.keyframe_insert('influence', frame=f)
        emp = IKL if lado == 'L' else IKR
        r = math.radians(rumbo); ca, sa = math.cos(r), math.sin(r)
        lx, ly = s_ * 0.21, s_ * a / 100.0 * 0.5     # side; swing opposite to the leg
        lado_pos = Vector((x + ca * lx - sa * ly, y + sa * lx + ca * ly, -H + 0.86 + dz))
        mesa_pos = Vector(MANO_MESA[lado])
        emp.location = mesa_pos * manos + lado_pos * (1 - manos); emp.keyframe_insert('location', frame=f)
    if PIES:
        for lado, p in (('L', pieL), ('R', pieR)):
            PIES[lado].location = p; PIES[lado].keyframe_insert('location', frame=f)
    if PUNTAS:
        for lado, p in (('L', puntaL), ('R', puntaR)):
            PUNTAS[lado].location = p; PUNTAS[lado].keyframe_insert('location', frame=f)
for k in PR['claves']:
    clave(*k)
for fc in (arm.animation_data.action.fcurves if hasattr(arm.animation_data.action, 'fcurves') else []):
    for kp in fc.keyframe_points: kp.interpolation = 'BEZIER'
# calibrated camera
c = json.load(open('camara.json')); R = c['R']; t = c['tvec']
import numpy as np
Rn = np.array(R); C = (-Rn.T @ np.array(t)).ravel(); Rb = Rn.T @ np.diag([1, -1, -1])
cam = bpy.data.cameras.new('c'); cam.sensor_fit = 'HORIZONTAL'; cam.sensor_width = 36; cam.lens = c['f'] * 36 / 1920
co = bpy.data.objects.new('cam', cam); col.objects.link(co)
co.matrix_world = Matrix([[*Rb[0], C[0]], [*Rb[1], C[1]], [*Rb[2], C[2]], [0, 0, 0, 1]]); S.camera = co
# top-down
cam2 = bpy.data.cameras.new('c2'); cam2.type = 'ORTHO'; cam2.ortho_scale = 3.6
co2 = bpy.data.objects.new('cenital', cam2); col.objects.link(co2); co2.location = (1.0, 0.9, 3); co2.rotation_euler = (0, 0, 0)
sun = bpy.data.lights.new('s', 'SUN'); sun.energy = 3; so = bpy.data.objects.new('s', sun); col.objects.link(so); so.rotation_euler = (0.7, 0.2, 2.4)
S.render.engine = 'BLENDER_WORKBENCH'; S.display.shading.light = 'STUDIO'; S.display.shading.color_type = 'MATERIAL'
S.display.shading.show_shadows = True
S.render.film_transparent = True; S.render.resolution_x = 960; S.render.resolution_y = 540
# simulate
bpy.ops.ptcache.free_bake_all(); 
for f in range(1, S.frame_end + 1): S.frame_set(f)
# record trajectories
reg = {'mesa': [], 'bolas': {b.name: [] for b in bolas}, 'cadera': [], 'pieL': [], 'pieR': []}
for f in range(1, S.frame_end + 1):
    S.frame_set(f)
    reg['mesa'].append(list(mesa.matrix_world.translation))
    for b in bolas: reg['bolas'][b.name].append(list(b.matrix_world.translation))
    reg['cadera'].append(list((arm.matrix_world @ arm.pose.bones['spine'].head)))
    reg['pieL'].append(list(arm.matrix_world @ arm.pose.bones['foot.L'].tail)); reg['pieR'].append(list(arm.matrix_world @ arm.pose.bones['foot.R'].tail))
    for lado in 'LR':
        th, sh = arm.pose.bones[f'thigh.{lado}'], arm.pose.bones[f'shin.{lado}']
        M = arm.matrix_world
        reg.setdefault('pierna' + lado, []).append([list(M @ th.head), list(M @ th.tail), list(M @ sh.tail), list(PIES[lado].location) if PIES else None])
json.dump(reg, open(OUT + '/registro.json', 'w'))
if PR.get('render', True):
    cam3 = bpy.data.cameras.new('c3'); cam3.type = 'ORTHO'; cam3.ortho_scale = 2.4
    co3 = bpy.data.objects.new('lateral', cam3); col.objects.link(co3); co3.location = (1.15, 3.5, -0.25); co3.rotation_euler = (math.radians(90), 0, math.radians(180))
    camaras = {'cam': co, 'cen': co2, 'lat': co3}
    for vista in PR.get('vistas', ['cam', 'cen']):
        camobj = camaras[vista]
        S.camera = camobj; S.render.resolution_y = 540 if vista == 'cam' else 540
        for f in PR.get('solo', range(1, S.frame_end + 1, PR.get('cada', 1))):
            S.frame_set(f); S.render.filepath = f'{OUT}/{vista}/{f:04d}.png'; bpy.ops.render.render(write_still=True)
print('ok')
