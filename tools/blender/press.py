# Incline dumbbell press with the CC0 "realistic male" base mesh from Blender's Human Base Meshes.
# Run: xvfb-run -a blender -b --python tools/blender/press.py -- <out_dir> still <frame...> | anim
# Env: MRES=<multires level, 2 for the video>, WB=1 solid preview, SIDE=1 side view, CLOSE=1 hand close-up.
import bpy, sys, math, os
from mathutils import Vector, Matrix, Quaternion
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_body, cam_at
from joints import J

argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = argv[0] if argv else "/tmp/press"
MODE = argv[1] if len(argv) > 1 else "still"
FRAMES = 72
os.makedirs(OUT, exist_ok=True)

body = load_body()
sc = bpy.context.scene
for o in bpy.data.objects:
    if o.name.startswith("realistic_body"):
        bpy.data.objects.remove(o)
eyes = [o for o in bpy.data.objects if ".eye." in o.name]
mres = body.modifiers["Multires"]
mres.levels = 1
mres.render_levels = int(os.environ.get("MRES", "2"))

# ---------------- armature ----------------
BONES = [  # name, head, tail, parent, z-hint for roll
    ("pelvis", "root", "spine", None, (0, -1, 0)),
    ("spine", "spine", "chest", "pelvis", (0, -1, 0)),
    ("chest", "chest", "neck", "spine", (0, -1, 0)),
    ("neck", "neck", "head", "chest", (0, -1, 0)),
    ("head", "head", "headtop", "neck", (0, -1, 0)),
]
for s in "LR":
    BONES += [
        ("clav." + s, "clav." + s, "sh." + s, "chest", (0, -1, 0)),
        ("upperarm." + s, "sh." + s, "elb." + s, "clav." + s, (0, -1, 0)),
        ("forearm." + s, "elb." + s, "wr." + s, "upperarm." + s, (0, -1, 0)),
        ("hand." + s, "wr." + s, "knuck." + s, "forearm." + s, (0, -1, 0)),
        ("fingers." + s, "knuck." + s, "fmid." + s, "hand." + s, (0, -1, 0)),
        ("fingers2." + s, "fmid." + s, "fing." + s, "fingers." + s, (0, -1, 0)),
        ("thigh." + s, "hip." + s, "knee." + s, "pelvis", (0, -1, 0)),
        ("shin." + s, "knee." + s, "ank." + s, "thigh." + s, (0, -1, 0)),
        ("foot." + s, "ank." + s, "ball." + s, "shin." + s, (0, 0, 1)),
        ("toe." + s, "ball." + s, "toe." + s, "foot." + s, (0, 0, 1)),
    ]
J = dict(J)
for s, sx in (("L", 1), ("R", -1)):
    J["toe." + s] = (sx * 0.2, -0.13, 0.02)
    w, t = Vector(J["wr." + s]), Vector(J["fing." + s])
    J["knuck." + s] = tuple(w.lerp(t, 0.5))
    J["fmid." + s] = tuple(w.lerp(t, 0.75))

arm_d = bpy.data.armatures.new("rig")
rig = bpy.data.objects.new("rig", arm_d)
sc.collection.objects.link(rig)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.mode_set(mode="EDIT")
for name, h, t, parent, zh in BONES:
    eb = arm_d.edit_bones.new(name)
    eb.head, eb.tail = J[h], J[t]
    eb.align_roll(Vector(zh))
    if parent:
        eb.parent = arm_d.edit_bones[parent]
        eb.use_connect = False
bpy.ops.object.mode_set(mode="OBJECT")

# automatic (bone heat) weights for the body
bpy.ops.object.select_all(action="DESELECT")
body.select_set(True)
rig.select_set(True)
bpy.context.view_layer.objects.active = rig
bpy.ops.object.parent_set(type="ARMATURE_AUTO")
for e in eyes:
    g = e.vertex_groups.new(name="head")
    g.add(list(range(len(e.data.vertices))), 1.0, "REPLACE")
    m = e.modifiers.new("arm", "ARMATURE")
    m.object = rig

# ---------------- muscle highlight mask (pecs, front delts, triceps) ----------------
def smooth(e0, e1, x):
    t = min(max((x - e0) / (e1 - e0), 0), 1)
    return t * t * (3 - 2 * t)

attr = body.data.attributes.new("hl", "FLOAT", "POINT")
for v in body.data.vertices:
    p, n = v.co, v.normal
    ax = abs(p.x)
    # pectoralis major: front of the chest, collarbone to the lower pec line, out to the armpit
    pec = smooth(-0.04, -0.075, p.y) * smooth(1.17, 1.21, p.z) * (1 - smooth(1.36, 1.41, p.z)) \
        * smooth(0.0, 0.025, ax) * (1 - smooth(0.165, 0.2, ax)) * smooth(-0.1, -0.45, n.y)
    # anterior deltoid
    dl = smooth(-0.0, -0.05, p.y) * smooth(1.24, 1.3, p.z) * (1 - smooth(1.42, 1.45, p.z)) \
        * smooth(0.15, 0.18, ax) * (1 - smooth(0.24, 0.26, ax)) * smooth(0.0, -0.4, n.y)
    # triceps: back of the upper arm
    tri = smooth(0.2, 0.23, ax) * smooth(1.08, 1.13, p.z) * (1 - smooth(1.3, 1.34, p.z)) * smooth(0.0, 0.5, n.y)
    attr.data[v.index].value = max(pec, 0.35 * dl)

# ---------------- materials ----------------
def node_mat(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    return m, nt

def xray_material():
    m, nt = node_mat("xray")
    N, L = nt.nodes, nt.links
    out = N.new("ShaderNodeOutputMaterial")
    lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.42
    ramp = N.new("ShaderNodeValToRGB")
    e = ramp.color_ramp.elements
    e[0].position, e[0].color = 0.0, (0.001, 0.006, 0.03, 1)
    e[1].position, e[1].color = 1.0, (0.35, 0.75, 1.0, 1)
    mid = e.new(0.62); mid.color = (0.015, 0.12, 0.55, 1)
    L.new(lw.outputs["Facing"], ramp.inputs["Fac"])
    bsdf = N.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.008, 0.035, 0.14, 1)
    bsdf.inputs["Roughness"].default_value = 0.5
    bsdf.inputs["Specular IOR Level"].default_value = 0.35
    bsdf.inputs["Coat Weight"].default_value = 0.0
    em = N.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 1.8
    L.new(ramp.outputs["Color"], em.inputs["Color"])
    # highlighted muscle: orange glow, brightest where the surface faces the camera
    at = N.new("ShaderNodeAttribute"); at.attribute_name = "hl"
    hl = N.new("ShaderNodeEmission")
    hl.inputs["Color"].default_value = (1.0, 0.2, 0.03, 1)
    mul = N.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = 9.0
    L.new(at.outputs["Fac"], mul.inputs[0])
    L.new(mul.outputs[0], hl.inputs["Strength"])
    add1 = N.new("ShaderNodeAddShader"); add2 = N.new("ShaderNodeAddShader")
    L.new(bsdf.outputs[0], add1.inputs[0]); L.new(em.outputs[0], add1.inputs[1])
    L.new(add1.outputs[0], add2.inputs[0]); L.new(hl.outputs[0], add2.inputs[1])
    # a little see-through, like an x-ray
    tr = N.new("ShaderNodeBsdfTransparent")
    mix = N.new("ShaderNodeMixShader"); mix.inputs[0].default_value = 0.8
    L.new(tr.outputs[0], mix.inputs[1]); L.new(add2.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], out.inputs["Surface"])
    m.blend_method = "BLEND"
    m.use_backface_culling = True
    m.show_transparent_back = False
    return m

def solid(name, color, rough=0.5, metal=0.0, emit=None):
    m, nt = node_mat(name)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if emit:
        b.inputs["Emission Color"].default_value = (*emit[0], 1)
        b.inputs["Emission Strength"].default_value = emit[1]
    nt.links.new(b.outputs[0], out.inputs["Surface"])
    return m

M_X = xray_material()
body.data.materials.append(M_X)
for e in eyes:
    e.data.materials.clear(); e.data.materials.append(M_X)
M_PAD = solid("pad", (0.012, 0.014, 0.02), 0.55)
M_FRAME = solid("frame", (0.05, 0.06, 0.08), 0.3, 0.8)
M_IRON = solid("iron", (0.03, 0.035, 0.045), 0.3, 0.85)
M_CHROME = solid("chrome", (0.5, 0.55, 0.6), 0.15, 1.0)
M_FLOOR = solid("floor", (0.004, 0.007, 0.015), 0.4)

# ---------------- world, lights, bench ----------------
world = bpy.data.worlds.new("w"); sc.world = world; world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.002, 0.004, 0.01, 1)
sc.render.engine = "BLENDER_EEVEE"
sc.eevee.taa_render_samples = 24
sc.eevee.use_bloom = True
sc.eevee.bloom_threshold = 0.9
sc.eevee.bloom_intensity = 0.06
sc.eevee.bloom_radius = 5.0
sc.eevee.use_gtao = True
sc.eevee.use_soft_shadows = True
sc.view_settings.view_transform = "Filmic"
sc.view_settings.look = "Medium High Contrast"

def light(kind, loc, energy, size, color, target=(0, 0.3, 0.8)):
    d = bpy.data.lights.new(kind, kind); d.energy = energy; d.color = color
    if kind == "AREA": d.size = size
    o = bpy.data.objects.new(kind, d); o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(o)

light("AREA", (-1.8, -1.6, 2.4), 150, 1.8, (0.75, 0.85, 1.0))
light("AREA", (1.6, 1.6, 2.2), 420, 1.2, (0.35, 0.65, 1.0))     # rim from behind-right
light("AREA", (-1.4, 1.9, 1.6), 300, 1.0, (0.3, 0.7, 1.0))      # rim from behind-left
light("AREA", (0.0, -2.2, 0.3), 60, 2.0, (0.4, 0.6, 1.0))       # low fill

bpy.ops.mesh.primitive_plane_add(size=60); bpy.context.object.data.materials.append(M_FLOOR)

INC = math.radians(30)   # backrest 30 degrees, seat 15 degrees, as in the guide
D = Vector((0, math.cos(INC), math.sin(INC)))      # up the backrest
NRM = Vector((0, -math.sin(INC), math.cos(INC)))   # out of the backrest
SEAT_TOP, HINGE_Y = 0.42, 0.14

def box(name, size, loc, rot=(0, 0, 0), mat=None, bevel=0.02):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    b = o.modifiers.new("bev", "BEVEL"); b.width = bevel; b.segments = 3
    bpy.ops.object.shade_smooth()
    o.data.materials.append(mat)
    return o

def tube(a, b, r, mat, verts=16):
    a, b = Vector(a), Vector(b)
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=(b - a).length, location=(a + b) / 2)
    o = bpy.context.object
    o.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler()
    bpy.ops.object.shade_smooth(); o.data.materials.append(mat)
    return o

SEAT_TILT = math.radians(15)
box("seat", (0.3, 0.36, 0.07), (0, HINGE_Y - 0.17, SEAT_TOP - 0.035 + 0.17 * math.sin(SEAT_TILT)), rot=(-SEAT_TILT, 0, 0), mat=M_PAD, bevel=0.025)
pad_c = Vector((0, HINGE_Y, SEAT_TOP)) + D * 0.44 - NRM * 0.035
box("back", (0.28, 0.86, 0.07), pad_c, rot=(INC, 0, 0), mat=M_PAD, bevel=0.025)
# frame: rail on the floor, posts, the backrest strut
tube((0, -0.55, 0.04), (0, 0.95, 0.04), 0.03, M_FRAME)
tube((-0.25, -0.55, 0.03), (0.25, -0.55, 0.03), 0.03, M_FRAME)
tube((-0.25, 0.95, 0.03), (0.25, 0.95, 0.03), 0.03, M_FRAME)
tube((0, -0.05, 0.04), (0, -0.05, SEAT_TOP - 0.07), 0.028, M_FRAME)
tube((0, 0.62, 0.04), (0, 0.42, 0.62), 0.025, M_FRAME)

def dumbbell(name):
    root = bpy.data.objects.new(name, None); sc.collection.objects.link(root)
    parts = [tube((-0.075, 0, 0), (0.075, 0, 0), 0.016, M_CHROME, 24)]
    for sx in (-1, 1):
        parts.append(tube((sx * 0.08, 0, 0), (sx * 0.15, 0, 0), 0.06, M_IRON, 6))
    for p in parts:
        p.parent = root
    return root

DB = {"L": dumbbell("dbL"), "R": dumbbell("dbR")}

# ---------------- posing ----------------
pb = rig.pose.bones
REST = {b.name: b.matrix_local.copy() for b in arm_d.bones}
LEN = {b.name: b.length for b in arm_d.bones}

def ease(t):
    return 0.5 - 0.5 * math.cos(math.pi * t)

def depth(f):
    # 1 = arms straight (top), 0 = dumbbells at the chest
    f %= FRAMES
    if f < 8: return 1.0
    if f < 40: return 1 - ease((f - 8) / 32)
    if f < 46: return 0.0
    return ease((f - 46) / 26)

def two_bone(a, target, l1, l2, pole):
    d = target - a
    dist = min(d.length, l1 + l2 - 1e-4)
    d = d.normalized()
    x = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
    h = math.sqrt(max(l1 * l1 - x * x, 0))
    side = (pole - a) - d * (pole - a).dot(d)
    return a + d * x + side.normalized() * h

def rot_between(a, b):
    return a.normalized().rotation_difference(b.normalized()).to_matrix()

# torso frame: rest axes X, -Y (front), Z (up) -> X, NRM, D
F = Matrix(((1, 0, 0), (0, -NRM.y, D.y), (0, -NRM.z, D.z)))
F = Matrix((Vector((1, 0, 0)), -NRM, D)).transposed()

def solve(f):
    t = depth(f)
    W = {}   # bone -> world rotation (3x3) and head
    root = Vector((0, HINGE_Y, SEAT_TOP)) + D * 0.07 + NRM * 0.105
    def place(name, rot, head):
        W[name] = (rot, head)
    def child_head(name, parent):
        prot, phead = W[parent]
        rest_off = REST[name].translation - REST[parent].translation
        return phead + prot @ rest_off
    def tail(name):
        rot, head = W[name]
        return head + (rot @ REST[name].to_3x3() @ Vector((0, 1, 0))) * LEN[name]
    # torso: rigid on the pad, a slight chest lift as the weights come down (scapulae back)
    arch = Matrix.Rotation(math.radians(-4 * (1 - t)), 3, "X")
    place("pelvis", F, root)
    place("spine", F, child_head("spine", "pelvis"))
    place("chest", F @ arch, child_head("chest", "spine"))
    place("neck", F @ Matrix.Rotation(math.radians(-6), 3, "X"), child_head("neck", "chest"))
    place("head", F @ Matrix.Rotation(math.radians(-9), 3, "X"), child_head("head", "neck"))
    for s, sx in (("L", 1), ("R", -1)):
        X = Vector((sx, 0, 0))
        place("clav." + s, W["chest"][0] @ Matrix.Rotation(math.radians(sx * 6 * (1 - t)), 3, "Y"), child_head("clav." + s, "chest"))
        sh = tail("clav." + s)
        # forearms stay vertical; the upper arm swings from out-and-down beside the chest (bottom)
        # to straight up above the shoulder (top), so the dumbbells move over the upper chest
        l1, l2 = LEN["upperarm." + s], LEN["forearm." + s]
        UP = Vector((0, 0, 1))
        d_bot = (X * 0.62 - NRM * 0.3 - D * 0.6).normalized()   # elbows ~45 degrees from the body
        d_top = (UP + X * 0.03).normalized()
        q = d_bot.rotation_difference(d_top)
        d_up = (Quaternion().slerp(q, t)) @ d_bot
        elb = sh + d_up * l1
        wrist = elb + UP * l2
        for bone, a, b in (("upperarm." + s, sh, elb), ("forearm." + s, elb, wrist)):
            base = F @ REST[bone].to_3x3()
            r = rot_between(base @ Vector((0, 1, 0)), b - a) @ F
            place(bone, r, a)
        # forearm twist so the palms face the feet; hand in line with the forearm, wrist slightly back
        fr, fh = W["forearm." + s]
        axis = (wrist - elb).normalized()
        palm = sx * (fr @ REST["hand." + s].to_3x3() @ Vector((1, 0, 0)))
        want = -D
        pa = (palm - axis * palm.dot(axis)).normalized()
        wa = (want - axis * want.dot(axis)).normalized()
        ang = math.atan2(axis.dot(pa.cross(wa)), pa.dot(wa))
        tw = Matrix.Rotation(ang, 3, axis)
        if os.environ.get("DBG"): print("TWIST", f, s, round(math.degrees(ang)))
        W["forearm." + s] = (tw @ fr, fh)
        place("hand." + s, tw @ fr, wrist)
        hrot = W["hand." + s][0]
        RF = REST["fingers." + s].to_3x3()
        place("fingers." + s, hrot @ RF @ Matrix.Rotation(math.radians(-sx * 80), 3, "Z") @ RF.inverted(), tail("hand." + s))
        frot = W["fingers." + s][0]
        RF2 = REST["fingers2." + s].to_3x3()
        place("fingers2." + s, frot @ RF2 @ Matrix.Rotation(math.radians(-sx * 95), 3, "Z") @ RF2.inverted(), tail("fingers." + s))
        # legs: feet flat on the floor, knees out
        hip = child_head("thigh." + s, "pelvis")
        place("thigh." + s, F, hip)
        ank = Vector((sx * 0.26, -0.33, 0.085))
        knee = two_bone(hip, ank, LEN["thigh." + s], LEN["shin." + s], hip + Vector((sx * 0.3, -0.8, 0.6)))
        for bone, a, b in (("thigh." + s, hip, knee), ("shin." + s, knee, ank)):
            base = F @ REST[bone].to_3x3()
            place(bone, rot_between(base @ Vector((0, 1, 0)), b - a) @ F, a)
        for bone in ("foot." + s, "toe." + s):
            fwd = Vector((sx * 0.25, -1, 0)).normalized()
            rest = REST[bone].to_3x3()
            r = rot_between(rest @ Vector((0, 1, 0)), Vector((fwd.x, fwd.y, -0.35 if bone[0] == "f" else 0)))
            place(bone, r, ank if bone[0] == "f" else tail("foot." + s))
        # the dumbbell sits in the palm, its handle across the hand
        hr, hh = W["hand." + s]
        RH = hr @ REST["hand." + s].to_3x3()
        grip = tail("hand." + s) + (RH @ Vector((1, 0, 0))) * sx * 0.035 - (RH @ Vector((0, 1, 0))) * 0.01
        across = (RH @ Vector((0, 0, 1))).normalized()
        if os.environ.get("DBG"):
            print("HAND", f, s, "x", tuple(round(c, 2) for c in RH.col[0]), "y", tuple(round(c, 2) for c in RH.col[1]),
                  "z", tuple(round(c, 2) for c in RH.col[2]), "restx", tuple(round(c, 2) for c in REST["hand." + s].to_3x3().col[0]),
                  "restz", tuple(round(c, 2) for c in REST["hand." + s].to_3x3().col[2]))
        DB[s].location = grip
        DB[s].rotation_euler = Vector((1, 0, 0)).rotation_difference(across).to_euler()
    return W

def apply(f):
    W = solve(f)
    order = [b[0] for b in BONES]
    for name in order:
        rot, head = W[name]
        M = Matrix.Translation(head) @ (rot @ REST[name].to_3x3()).to_4x4()
        parent = arm_d.bones[name].parent
        if parent:
            prot, phead = W[parent.name]
            PM = Matrix.Translation(phead) @ (prot @ REST[parent.name].to_3x3()).to_4x4()
            basis = (REST[parent.name].inverted() @ REST[name]).inverted() @ PM.inverted() @ M
        else:
            basis = REST[name].inverted() @ M
        pb[name].matrix_basis = basis

if os.environ.get("CLOSE"):
    W0 = solve(int(os.environ.get("CLOSEF", "0")))
    hand = W0["hand.L"][1]
    c = Vector(hand) + Vector((0, 0, 0.05))
    off = Vector([float(x) for x in os.environ.get("CLOSEDIR", "0.55,-0.75,0.25").split(",")])
    cam_at(tuple(c + off), tuple(c), lens=60)
elif os.environ.get("SIDE"):
    cam_at((-3.5, 0.2, 0.8), (0, 0.2, 0.8), ortho=2.2)
else:
    cam_at((-2.05, -1.6, 1.72), (0.02, 0.32, 0.98), lens=40)
sc.render.resolution_x, sc.render.resolution_y = 640, 480

if os.environ.get("WB"):
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light = "STUDIO"
    sc.display.shading.color_type = "MATERIAL"

def render(f, path):
    sc.frame_set(f)
    apply(f)
    sc.render.filepath = path
    bpy.ops.render.render(write_still=True)

if MODE == "none":
    apply(0); apply(42)
elif MODE == "still":
    for f in (argv[2:] or ["0", "42"]):
        render(int(f), os.path.join(OUT, "press_%02d.png" % int(f)))
else:
    for f in range(FRAMES):
        render(f, os.path.join(OUT, "p_%03d.png" % f))
