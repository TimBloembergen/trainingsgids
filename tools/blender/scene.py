"""Shared set-up for the exercise videos.

An exercise script imports this module, builds its props, defines solve(pose, t) and calls run():

    import scene as S
    S.setup(hl={"quads": 1.0, "glutes": 0.8})
    S.camera((-3, -1.6, 1.2), (0, 0.1, 0.8))
    def solve(P, t): ...            # t = 0 start position, 1 end position
    S.run(solve, timing=[(0.4, None), (2.0, 1), (0.4, None), (1.0, 0)])

Command line (after `--`): <out_dir> still [t ...] | anim | none
Env: MRES=<multires level> (2 for the video), WB=1 fast solid preview.
"""
import bpy, sys, math, os
from mathutils import Vector, Matrix, Quaternion
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import load_body, cam_at
from joints import J as J_REST

ARGV = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
OUT = ARGV[0] if ARGV else "/tmp/render"
MODE = ARGV[1] if len(ARGV) > 1 else "still"
FPS = 24
X, Y, Z = Vector((1, 0, 0)), Vector((0, 1, 0)), Vector((0, 0, 1))
SIDES = (("L", 1), ("R", -1))   # L = his left = +X; the body faces -Y in the rest pose


def smooth(e0, e1, x):
    t = min(max((x - e0) / (e1 - e0), 0), 1)
    return t * t * (3 - 2 * t)


def band(x, a0, a1, b0, b1):
    """1 between a1 and b0, fading in from a0 and out towards b1."""
    return smooth(a0, a1, x) * (1 - smooth(b0, b1, x))


def ease(t):
    return 0.5 - 0.5 * math.cos(math.pi * min(max(t, 0), 1))


def lerp(a, b, t):
    if isinstance(a, (int, float)):
        return a + (b - a) * t
    return Vector(a).lerp(Vector(b), t)


def rot_x(deg):
    """Rotation about the X axis; positive tips the body's up axis towards its front (-Y)."""
    return Matrix.Rotation(math.radians(deg), 3, "X")


def rot_z(deg):
    return Matrix.Rotation(math.radians(deg), 3, "Z")


# ---------------- muscle masks on the rest mesh (p position, n normal, ax = |x|) ----------------
def _side(p, n):
    return n.x * (1 if p.x >= 0 else -1)   # >0: the normal points away from the midline


MUSCLES = {
    "chest": lambda p, n, ax: smooth(-0.04, -0.075, p.y) * band(p.z, 1.17, 1.21, 1.36, 1.41)
    * band(ax, 0.0, 0.025, 0.165, 0.2) * smooth(-0.1, -0.45, n.y),
    "delts": lambda p, n, ax: smooth(-0.0, -0.05, p.y) * band(p.z, 1.24, 1.3, 1.42, 1.45)
    * band(ax, 0.15, 0.18, 0.24, 0.26) * smooth(0.0, -0.4, n.y),
    "triceps": lambda p, n, ax: smooth(0.2, 0.23, ax) * band(p.z, 1.08, 1.13, 1.3, 1.34) * smooth(0.0, 0.5, n.y),
    "quads": lambda p, n, ax: band(p.z, 0.5, 0.56, 0.8, 0.87) * band(ax, 0.02, 0.05, 0.2, 0.23)
    * smooth(0.05, 0.45, -n.y + 0.45 * _side(p, n)),
    "glutes": lambda p, n, ax: band(p.z, 0.74, 0.79, 0.97, 1.02) * band(ax, 0.0, 0.02, 0.17, 0.2)
    * smooth(0.15, 0.5, n.y + 0.3 * _side(p, n)) * smooth(0.0, 0.05, p.y),
    "hams": lambda p, n, ax: band(p.z, 0.5, 0.55, 0.76, 0.8) * band(ax, 0.03, 0.05, 0.19, 0.22)
    * smooth(0.15, 0.5, n.y),
    "calves": lambda p, n, ax: band(p.z, 0.17, 0.23, 0.43, 0.48) * band(ax, 0.05, 0.08, 0.23, 0.26)
    * smooth(0.05, 0.45, n.y),
    "abs": lambda p, n, ax: band(p.z, 0.92, 0.97, 1.18, 1.22) * (1 - smooth(0.1, 0.13, ax))
    * smooth(-0.25, -0.55, n.y),
}


def _seg(p, a, b):
    """Position along a limb segment (0 at a, 1 at b) and distance from its axis; p mirrored to +X."""
    q = Vector((abs(p.x), p.y, p.z))
    a, b = Vector(a), Vector(b)
    ab = b - a
    u = (q - a).dot(ab) / ab.length_squared
    return u, (q - (a + ab * u)).length


_SH, _ELB, _WR = (0.175, 0.015, 1.375), (0.29, 0.03, 1.08), (0.37, -0.03, 0.865)


def _upperarm(p, n, ax, facing):
    u, r = _seg(p, _SH, _ELB)
    return band(u, 0.1, 0.22, 0.8, 0.92) * (1 - smooth(0.075, 0.1, r)) * smooth(-0.15, 0.35, facing)


def _deltcap(p, n, ax):
    d = (Vector((ax, p.y, p.z)) - Vector((0.19, 0.012, 1.335))).length
    return (1 - smooth(0.075, 0.105, d)) * smooth(0.13, 0.16, ax) * smooth(1.2, 1.25, p.z) * smooth(-0.6, -0.2, n.z)


MUSCLES.update({
    "deltsall": _deltcap,
    "reardelts": lambda p, n, ax: _deltcap(p, n, ax) * smooth(-0.05, 0.35, n.y),
    "biceps": lambda p, n, ax: _upperarm(p, n, ax, -n.y),
    "forearm": lambda p, n, ax: band(_seg(p, _ELB, _WR)[0], -0.08, 0.05, 0.6, 0.78)
    * (1 - smooth(0.06, 0.085, _seg(p, _ELB, _WR)[1])) * smooth(-0.4, 0.2, -n.y + 0.5 * _side(p, n)),
    "upperback": lambda p, n, ax: band(p.z, 1.16, 1.22, 1.44, 1.5) * (1 - smooth(0.12, 0.16, ax))
    * smooth(0.25, 0.55, n.y) * smooth(0.02, 0.05, p.y),
    "lats": lambda p, n, ax: band(p.z, 0.98, 1.04, 1.24, 1.3)
    * band(ax, 0.03 + 0.25 * (p.z - 1.0), 0.06 + 0.25 * (p.z - 1.0), 0.17, 0.2)
    * smooth(0.15, 0.45, 0.7 * n.y + 0.7 * _side(p, n)) * smooth(-0.04, 0.0, p.y),
})

# ---------------- skeleton ----------------
BONES = [  # name, head, tail, parent, z-hint for roll
    ("pelvis", "root", "spine", None, (0, -1, 0)),
    ("spine", "spine", "chest", "pelvis", (0, -1, 0)),
    ("chest", "chest", "neck", "spine", (0, -1, 0)),
    ("neck", "neck", "head", "chest", (0, -1, 0)),
    ("head", "head", "headtop", "neck", (0, -1, 0)),
]
for _s in "LR":
    BONES += [
        ("clav." + _s, "clav." + _s, "sh." + _s, "chest", (0, -1, 0)),
        ("upperarm." + _s, "sh." + _s, "elb." + _s, "clav." + _s, (0, -1, 0)),
        ("forearm." + _s, "elb." + _s, "wr." + _s, "upperarm." + _s, (0, -1, 0)),
        ("hand." + _s, "wr." + _s, "knuck." + _s, "forearm." + _s, (0, -1, 0)),
        ("fingers." + _s, "knuck." + _s, "fmid." + _s, "hand." + _s, (0, -1, 0)),
        ("fingers2." + _s, "fmid." + _s, "fing." + _s, "fingers." + _s, (0, -1, 0)),
        ("thigh." + _s, "hip." + _s, "knee." + _s, "pelvis", (0, -1, 0)),
        ("shin." + _s, "knee." + _s, "ank." + _s, "thigh." + _s, (0, -1, 0)),
        ("foot." + _s, "ank." + _s, "ball." + _s, "shin." + _s, (0, 0, 1)),
        ("toe." + _s, "ball." + _s, "toe." + _s, "foot." + _s, (0, 0, 1)),
    ]
PARENT = {b[0]: b[3] for b in BONES}
J = dict(J_REST)
for _s, _sx in SIDES:
    J["toe." + _s] = (_sx * 0.2, -0.13, 0.02)
    _w, _t = Vector(J["wr." + _s]), Vector(J["fing." + _s])
    J["knuck." + _s] = tuple(_w.lerp(_t, 0.5))
    J["fmid." + _s] = tuple(_w.lerp(_t, 0.75))

sc = body = rig = arm_d = None
REST, REST3, LEN = {}, {}, {}
M = {}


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
    # trained muscles: orange glow from the 'hl' attribute
    at = N.new("ShaderNodeAttribute"); at.attribute_name = "hl"
    hl = N.new("ShaderNodeEmission")
    hl.inputs["Color"].default_value = (1.0, 0.2, 0.03, 1)
    mul = N.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = 9.0
    L.new(at.outputs["Fac"], mul.inputs[0])
    L.new(mul.outputs[0], hl.inputs["Strength"])
    add1 = N.new("ShaderNodeAddShader"); add2 = N.new("ShaderNodeAddShader")
    L.new(bsdf.outputs[0], add1.inputs[0]); L.new(em.outputs[0], add1.inputs[1])
    L.new(add1.outputs[0], add2.inputs[0]); L.new(hl.outputs[0], add2.inputs[1])
    tr = N.new("ShaderNodeBsdfTransparent")
    mix = N.new("ShaderNodeMixShader"); mix.inputs[0].default_value = 0.8
    L.new(tr.outputs[0], mix.inputs[1]); L.new(add2.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], out.inputs["Surface"])
    m.blend_method = "BLEND"
    m.use_backface_culling = True
    m.show_transparent_back = False
    return m


def solid(name, color, rough=0.5, metal=0.0):
    m, nt = node_mat(name)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    b.inputs["Base Color"].default_value = (*color, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    nt.links.new(b.outputs[0], out.inputs["Surface"])
    return m


def setup(hl, lights_at=(0, 0.3, 0.8)):
    """Load the body, rig it, paint the muscle mask (hl = {muscle: strength}), materials, world, floor."""
    global sc, body, rig, arm_d
    body = load_body()
    sc = bpy.context.scene
    for o in list(bpy.data.objects):
        if o.name.startswith("realistic_body"):
            bpy.data.objects.remove(o)
    eyes = [o for o in bpy.data.objects if ".eye." in o.name]
    mres = body.modifiers["Multires"]
    mres.levels = 1
    mres.render_levels = int(os.environ.get("MRES", "2"))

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
    bpy.ops.object.select_all(action="DESELECT")
    body.select_set(True)
    rig.select_set(True)
    bpy.context.view_layer.objects.active = rig
    bpy.ops.object.parent_set(type="ARMATURE_AUTO")
    for e in eyes:
        g = e.vertex_groups.new(name="head")
        g.add(list(range(len(e.data.vertices))), 1.0, "REPLACE")
        mo = e.modifiers.new("arm", "ARMATURE")
        mo.object = rig
    for b in arm_d.bones:
        REST[b.name] = b.matrix_local.copy()
        REST3[b.name] = b.matrix_local.to_3x3()
        LEN[b.name] = b.length

    if os.environ.get("HL"):   # e.g. HL=lats,biceps to check masks
        hl = {k: 1.0 for k in os.environ["HL"].split(",")}
    attr = body.data.attributes.new("hl", "FLOAT", "POINT")
    fns = [(MUSCLES[k], w) for k, w in hl.items()]
    for v in body.data.vertices:
        p, n = v.co, v.normal
        ax = abs(p.x)
        attr.data[v.index].value = max(w * f(p, n, ax) for f, w in fns)

    M["xray"] = xray_material()
    body.data.materials.append(M["xray"])
    for e in eyes:
        e.data.materials.clear(); e.data.materials.append(M["xray"])
    M["pad"] = solid("pad", (0.012, 0.014, 0.02), 0.55)
    M["frame"] = solid("frame", (0.05, 0.06, 0.08), 0.3, 0.8)
    M["iron"] = solid("iron", (0.03, 0.035, 0.045), 0.3, 0.85)
    M["chrome"] = solid("chrome", (0.5, 0.55, 0.6), 0.15, 1.0)
    M["floor"] = solid("floor", (0.004, 0.007, 0.015), 0.6)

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
    sc.eevee.shadow_cube_size = "1024"
    sc.eevee.shadow_cascade_size = "2048"
    sc.view_settings.view_transform = "Filmic"
    sc.view_settings.look = "Medium High Contrast"
    sc.render.resolution_x, sc.render.resolution_y = 640, 480

    c = Vector(lights_at) - Vector((0, 0.3, 0.8))   # the press rig, shifted to this scene
    light("AREA", c + Vector((-1.8, -1.6, 2.4)), 150, 1.8, (0.75, 0.85, 1.0), lights_at)
    light("AREA", c + Vector((1.6, 1.6, 2.2)), 420, 1.2, (0.35, 0.65, 1.0), lights_at)   # rim, behind-right
    light("AREA", c + Vector((-1.4, 1.9, 1.6)), 300, 1.0, (0.3, 0.7, 1.0), lights_at)    # rim, behind-left
    light("AREA", c + Vector((0.0, -2.2, 0.3)), 60, 2.0, (0.4, 0.6, 1.0), lights_at)     # low fill
    bpy.ops.mesh.primitive_plane_add(size=60)
    bpy.context.object.data.materials.append(M["floor"])


def light(kind, loc, energy, size, color, target):
    d = bpy.data.lights.new(kind, kind); d.energy = energy; d.color = color
    if kind == "AREA": d.size = size
    o = bpy.data.objects.new(kind, d); o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(o)


def camera(loc, target, lens=40, ortho=None):
    if os.environ.get("SIDE"):
        t = Vector(target)
        return cam_at(tuple(t + Vector((-4.0, 0, 0))), tuple(t), ortho=float(os.environ.get("SIDE")) if
                      os.environ.get("SIDE") not in ("1", "") else 2.4)
    if os.environ.get("CLOSE"):   # CLOSE=x,y,z target, CLOSEDIR=dx,dy,dz camera offset
        t = Vector([float(v) for v in os.environ["CLOSE"].split(",")])
        off = Vector([float(v) for v in os.environ.get("CLOSEDIR", "-0.6,-0.6,0.2").split(",")])
        return cam_at(tuple(t + off), tuple(t), lens=60)
    if os.environ.get("FRONT") or os.environ.get("BACK"):
        t = Vector(target)
        return cam_at(tuple(t + Vector((0, 4.0 if os.environ.get("BACK") else -4.0, 0))), tuple(t), ortho=2.4)
    return cam_at(loc, target, lens=lens, ortho=ortho)


# ---------------- props ----------------
def box(name, size, loc, rot=(0, 0, 0), mat="pad", bevel=0.02):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object; o.name = name; o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    b = o.modifiers.new("bev", "BEVEL"); b.width = bevel; b.segments = 3
    bpy.ops.object.shade_smooth()
    o.data.materials.append(M[mat])
    return o


def tube(a, b, r, mat, verts=16):
    a, b = Vector(a), Vector(b)
    bpy.ops.mesh.primitive_cylinder_add(vertices=verts, radius=r, depth=(b - a).length, location=(a + b) / 2)
    o = bpy.context.object
    o.rotation_euler = (b - a).to_track_quat("Z", "Y").to_euler()
    bpy.ops.object.shade_smooth(); o.data.materials.append(M[mat])
    return o


def dumbbell(name, size=1.0):
    """Hex dumbbell; its handle lies along the local X axis, centred on the origin."""
    root = bpy.data.objects.new(name, None); sc.collection.objects.link(root)
    parts = [tube((-0.075, 0, 0), (0.075, 0, 0), 0.016, "chrome", 24)]
    for sx in (-1, 1):
        parts.append(tube((sx * 0.08, 0, 0), (sx * (0.08 + 0.07 * size), 0, 0), 0.06 * size ** 0.5, "iron", 6))
    for p in parts:
        p.parent = root
    return root


SEAT_TOP, HINGE_Y = 0.42, 0.14


def adjustable_bench(back_deg, seat_deg=15, back_len=0.86):
    """The adjustable bench (as in press.py): seat in front of the hinge, backrest rising towards +Y.
    Returns (D up the backrest, NRM out of the backrest)."""
    inc, tilt = math.radians(back_deg), math.radians(seat_deg)
    D = Vector((0, math.cos(inc), math.sin(inc)))
    NRM = Vector((0, -math.sin(inc), math.cos(inc)))
    box("seat", (0.3, 0.36, 0.07), (0, HINGE_Y - 0.17, SEAT_TOP - 0.035 + 0.17 * math.sin(tilt)), rot=(-tilt, 0, 0),
        bevel=0.025)
    box("back", (0.28, back_len, 0.07), Vector((0, HINGE_Y, SEAT_TOP)) + D * (back_len / 2 + 0.01) - NRM * 0.035,
        rot=(inc, 0, 0),
        bevel=0.025)
    tube((0, -0.55, 0.04), (0, 0.95, 0.04), 0.03, "frame")
    tube((-0.25, -0.55, 0.03), (0.25, -0.55, 0.03), 0.03, "frame")
    tube((-0.25, 0.95, 0.03), (0.25, 0.95, 0.03), 0.03, "frame")
    tube((0, -0.05, 0.04), (0, -0.05, SEAT_TOP - 0.07), 0.028, "frame")
    tube((0, 0.62, 0.04), Vector((0, HINGE_Y, SEAT_TOP)) + D * 0.36 - NRM * 0.07, 0.025, "frame")
    return D, NRM


def flat_bench(y0, y1, top=0.44):
    """Flat bench along Y from y0 to y1 with the pad top at `top`."""
    box("pad", (0.28, y1 - y0, 0.07), (0, (y0 + y1) / 2, top - 0.035), bevel=0.025)
    tube((0, y0 + 0.05, 0.04), (0, y1 - 0.05, 0.04), 0.03, "frame")
    for y in (y0 + 0.05, y1 - 0.05):
        tube((-0.25, y, 0.03), (0.25, y, 0.03), 0.03, "frame")
    for y in (y0 + 0.2, y1 - 0.2):
        tube((0, y, 0.04), (0, y, top - 0.07), 0.028, "frame")


def seated_legs(P, feet_y=-0.42, width=0.24, knee_out=0.4):
    """Feet flat on the floor in front of the bench, knees over the feet and a little out."""
    for s, sx in SIDES:
        ankle = Vector((sx * width, feet_y, 0.085))
        fwd = Vector((sx * 0.25, -1, 0)).normalized()
        ball = ankle + fwd * 0.15 + Vector((0, 0, -0.06))
        P.leg(s, ankle, Vector((sx * knee_out, -0.6, 1)), ball, ball + fwd * 0.075)


def place_db(db, centre, handle_dir, up=None):
    """Put a dumbbell at centre with its handle along handle_dir (and a hex flat towards up)."""
    h = Vector(handle_dir).normalized()
    q = X.rotation_difference(h)
    if up is not None:
        cur = q @ Z
        u = Vector(up) - h * Vector(up).dot(h)
        if u.length > 1e-4:
            ang = math.atan2(h.dot(cur.cross(u)), cur.dot(u.normalized()))
            q = Quaternion(h, ang) @ q
    db.location = centre
    db.rotation_mode = "QUATERNION"
    db.rotation_quaternion = q


# ---------------- posing ----------------
def two_bone(a, target, l1, l2, pole):
    d = target - a
    dist = min(d.length, l1 + l2 - 1e-4)
    d = d.normalized()
    x = (l1 * l1 - l2 * l2 + dist * dist) / (2 * dist)
    h = math.sqrt(max(l1 * l1 - x * x, 0))
    side = (pole - a) - d * (pole - a).dot(d)
    return a + d * x + side.normalized() * h


class Pose:
    """World rotation (applied to the rest axes) and head position per bone."""

    def __init__(self):
        self.W = {}

    def place(self, name, rot, head):
        self.W[name] = (rot, Vector(head))

    def child_head(self, name, parent=None):
        parent = parent or PARENT[name]
        prot, phead = self.W[parent]
        return phead + prot @ (REST[name].translation - REST[parent].translation)

    def tail(self, name):
        rot, head = self.W[name]
        return head + rot @ REST3[name] @ Y * LEN[name]

    def axes(self, name):
        return self.W[name][0] @ REST3[name]

    def orient(self, name, head, y, z=None, x=None):
        """Bone Y along y; its X (or Z) as close as possible to the hint."""
        y = Vector(y).normalized()
        if x is not None:
            x = Vector(x); x = (x - y * x.dot(y)).normalized(); z = x.cross(y)
        else:
            z = Vector(z); z = (z - y * z.dot(y)).normalized(); x = y.cross(z)
        T = Matrix((x, y, z)).transposed()
        self.place(name, T @ REST3[name].inverted(), head)

    def torso(self, hipc, pelvis, spine=None, chest=None, neck=None, head=None, clav=None):
        """Place the spine from the hip centre; each argument is a world rotation of that bone."""
        spine = spine or pelvis; chest = chest or spine; neck = neck or chest; head = head or neck
        hip_rest = (Vector(J["hip.L"]) + Vector(J["hip.R"])) / 2
        self.place("pelvis", pelvis, Vector(hipc) - pelvis @ (hip_rest - Vector(J["root"])))
        self.place("spine", spine, self.child_head("spine"))
        self.place("chest", chest, self.child_head("chest"))
        self.place("neck", neck, self.child_head("neck"))
        self.place("head", head, self.child_head("head"))
        for s, sx in SIDES:
            c = chest if clav is None else clav(s, sx)
            self.place("clav." + s, c, self.child_head("clav." + s))

    def chest_point(self, p):
        """A point given in rest coordinates, carried along with the chest."""
        rot, head = self.W["chest"]
        return head + rot @ (Vector(p) - Vector(J["chest"]))

    def leg(self, s, ankle, pole, ball, toe, foot_up=Z):
        """Hip -> knee -> ankle (knee towards pole, a direction), then the foot and toes."""
        hip = self.child_head("thigh." + s, "pelvis")
        ankle = Vector(ankle)
        knee = two_bone(hip, ankle, LEN["thigh." + s], LEN["shin." + s], hip + Vector(pole))
        hinge = (knee - hip).cross(ankle - knee)
        if hinge.length < 1e-4:
            hinge = (knee - hip).cross(Vector(pole))
        self.orient("thigh." + s, hip, knee - hip, x=-hinge)
        self.orient("shin." + s, knee, ankle - knee, x=-hinge)
        self.orient("foot." + s, ankle, Vector(ball) - ankle, z=foot_up)
        self.orient("toe." + s, Vector(ball), Vector(toe) - Vector(ball), z=foot_up)
        return knee

    def arm(self, s, sx, wrist, pole, hand_dir, palm, fore_palm=None, curl=(80, 95), elbow=None):
        """Shoulder -> elbow -> wrist; the palm (a direction) and the hand direction set the twist."""
        sh = self.tail("clav." + s)
        wrist = Vector(wrist)
        l1, l2 = LEN["upperarm." + s], LEN["forearm." + s]
        elb = Vector(elbow) if elbow is not None else two_bone(sh, wrist, l1, l2, sh + Vector(pole))
        bend = (wrist - elb).normalized() - Vector(pole).normalized() * 0.5
        self.orient("upperarm." + s, sh, elb - sh, z=bend)
        # a wrist can only bend so far: turn the hand back towards the forearm line if asked for more
        fa = (wrist - elb).normalized()
        hand_dir, palm = Vector(hand_dir).normalized(), Vector(palm)
        ang = math.degrees(fa.angle(hand_dir))
        if ang > MAX_WRIST_BEND:
            q = fa.rotation_difference(hand_dir)
            new = Quaternion().slerp(q, MAX_WRIST_BEND / ang) @ fa
            corr = hand_dir.rotation_difference(new)
            hand_dir, palm = new, corr @ palm
        self.orient("hand." + s, wrist, hand_dir, x=sx * palm)
        turn = self.twist_forearm(s, elb, wrist)
        # a (nearly) straight arm can turn at the shoulder instead: roll the upper arm to take the turn
        flex = math.degrees((elb - sh).angle(wrist - elb)) if (wrist - elb).length > 1e-4 else 0.0
        w = min(max((40.0 - flex) / 25.0, 0.0), 1.0)
        if w > 0 and abs(turn) > math.radians(5):
            ua = (elb - sh).normalized()
            z0 = self.axes("upperarm." + s).col[2]
            best = None
            for sgn in (1, -1):
                self.orient("upperarm." + s, sh, ua, z=Matrix.Rotation(sgn * w * turn, 3, ua) @ z0)
                t2 = self.twist_forearm(s, elb, wrist)
                if best is None or abs(t2) < abs(best[0]):
                    best = (t2, sgn)
            self.orient("upperarm." + s, sh, ua, z=Matrix.Rotation(best[1] * w * turn, 3, ua) @ z0)
            self.twist_forearm(s, elb, wrist)
        hrot = self.W["hand." + s][0]
        RF = REST3["fingers." + s]
        self.place("fingers." + s, hrot @ RF @ Matrix.Rotation(math.radians(-sx * curl[0]), 3, "Z") @ RF.inverted(),
                   self.tail("hand." + s))
        frot = self.W["fingers." + s][0]
        RF2 = REST3["fingers2." + s]
        self.place("fingers2." + s, frot @ RF2 @ Matrix.Rotation(math.radians(-sx * curl[1]), 3, "Z") @ RF2.inverted(),
                   self.tail("fingers." + s))
        return elb

    def _carried(self, parent, child, y):
        """The child's world axes if it kept its rest roll relative to `parent`, swung so its Y lies along y."""
        M = self.axes(parent) @ REST3[parent].inverted() @ REST3[child]
        return (M.col[1].rotation_difference(y)).to_matrix() @ M

    def twist_forearm(self, s, elb, wrist):
        """One forearm bone has to absorb the turn between elbow (a hinge) and hand: give it half of the turn,
        so neither the elbow nor the wrist twists the skin into a kink. Also keeps the numbers for check()."""
        y = (wrist - elb).normalized()
        xe = self._carried("upperarm." + s, "forearm." + s, y).col[0]        # no twist at the elbow
        Mh = self.axes("hand." + s)
        xw = ((Mh @ REST3["hand." + s].inverted() @ REST3["forearm." + s]).col[1].rotation_difference(y)).to_matrix() \
            @ (Mh @ REST3["hand." + s].inverted() @ REST3["forearm." + s])
        xw = xw.col[0]                                                       # no twist at the wrist
        turn = math.atan2(y.dot(xe.cross(xw)), xe.dot(xw))
        x = Matrix.Rotation(turn * TWIST_SHARE, 3, y) @ xe
        self.orient("forearm." + s, elb, y, x=x)
        bend = math.degrees(y.angle(Mh.col[1]))
        self.armstat = getattr(self, "armstat", {})
        self.armstat[s] = (abs(math.degrees(turn * TWIST_SHARE)), abs(math.degrees(turn * (1 - TWIST_SHARE))), bend)
        return turn

    def grip(self, s, sx):
        """Centre of a dumbbell handle held in this hand, and the handle direction (thumb side)."""
        RH = self.axes("hand." + s)
        c = self.tail("hand." + s) + (RH @ X) * sx * 0.035 - (RH @ Y) * 0.01
        return c, RH @ Z

    def hang_arm(self, s, sx, wrist, palm, db=None):
        """Arm hanging with a dumbbell: hand pointing down, the dumbbell in the fist."""
        sh = self.tail("clav." + s)
        down = (Vector(wrist) - sh).normalized()
        self.arm(s, sx, wrist, pole=Vector((sx * 0.3, 1, 0)), hand_dir=down, palm=palm)
        if db is not None:
            c, h = self.grip(s, sx)
            place_db(db, c, h)


def apply(P):
    W = P.W
    for name, *_ in BONES:
        rot, head = W[name]
        Mw = Matrix.Translation(head) @ (rot @ REST3[name]).to_4x4()
        parent = PARENT[name]
        if parent:
            prot, phead = W[parent]
            PM = Matrix.Translation(phead) @ (prot @ REST3[parent]).to_4x4()
            basis = (REST[parent].inverted() @ REST[name]).inverted() @ PM.inverted() @ Mw
        else:
            basis = REST[name].inverted() @ Mw
        rig.pose.bones[name].matrix_basis = basis


def timeline(timing):
    """timing: [(seconds, target or None)], target 0/1. Returns (frames, f -> t) with eased moves."""
    total = sum(d for d, _ in timing)
    frames = round(total * FPS)
    start = [k for _, k in timing if k is not None][-1]

    def at(f):
        tm = (f % frames) / FPS
        v = start
        for d, k in timing:
            if tm < d:
                return v if k is None else v + (k - v) * ease(tm / d)
            tm -= d
            if k is not None:
                v = k
        return v
    return frames, at


def seg_dist(p1, q1, p2, q2):
    """Shortest distance between segments p1-q1 and p2-q2."""
    d1, d2, r = q1 - p1, q2 - p2, p1 - p2
    a, e, f = d1.dot(d1), d2.dot(d2), d2.dot(r)
    c, b = d1.dot(r), d1.dot(d2)
    den = a * e - b * b
    s = min(max((b * f - c * e) / den, 0), 1) if den > 1e-9 else 0.0
    t = (b * s + f) / e
    if t < 0:
        t, s = 0.0, min(max(-c / a, 0), 1)
    elif t > 1:
        t, s = 1.0, min(max((b - c) / a, 0), 1)
    return ((p1 + d1 * s) - (p2 + d2 * t)).length


def capsules(P):
    """(name, a, b, radius) per body part, from the posed bones; joints near the trunk are trimmed."""
    out = []
    pel, neck = P.W["pelvis"], P.W["neck"]
    for s, off in (("L", 0.06), ("R", -0.06)):
        out.append(("torso." + s, pel[1] + P.axes("pelvis") @ Vector((-off, 0, 0)) + P.axes("pelvis") @ Vector((0, -0.02, 0)),
                    neck[1] + P.axes("chest") @ Vector((-off, 0, 0)) - P.axes("chest") @ Vector((0, 0.14, 0)), 0.1))
    h0, h1 = P.W["head"][1], P.tail("head")
    out.append(("head", h0.lerp(h1, 0.3), h0.lerp(h1, 0.6), 0.085))
    for s, _ in SIDES:
        for bone, r, trim in (("upperarm", 0.042, 0.3), ("forearm", 0.036, 0.0), ("hand", 0.028, 0.0),
                              ("thigh", 0.068, 0.3), ("shin", 0.048, 0.0), ("foot", 0.035, 0.0)):
            n = bone + "." + s
            a, b = P.W[n][1], P.tail(n)
            out.append((n, a.lerp(b, trim), b, r))
    return out


def _skip_pairs():
    pairs = set()
    for s in "LR":
        for a, b in (("upperarm", "forearm"), ("forearm", "hand"), ("thigh", "shin"), ("shin", "foot")):
            pairs.add(frozenset((a + "." + s, b + "." + s)))
    return pairs


SKIP_PAIRS = _skip_pairs()
MAX_WRIST_BEND = 60   # degrees; more than this looks broken
ARM_LIMITS = (55, 55, 65)   # max elbow twist, wrist twist, wrist bend (degrees) before it looks kinked
TWIST_SHARE = 0.5  # part of the forearm turn taken at the elbow (the rest at the wrist)
LIMB_TOL = 0.015   # skin pressed against skin is fine; more than this counts as going through


def check(solve, frames, at, step=2):
    """Print how deep the dumbbell weights go into the body (hands and fingers excluded), per frame."""
    from mathutils.bvhtree import BVHTree
    body.modifiers["Multires"].levels = 0
    groups = {g.index: g.name for g in body.vertex_groups}
    owner = []
    for v in body.data.vertices:
        best = max(v.groups, key=lambda g: g.weight, default=None)
        owner.append(groups.get(best.group, "?") if best else "?")
    bells = [o for o in bpy.data.objects if o.parent and o.parent.name.startswith("db")
             and o.data.materials and o.data.materials[0].name.startswith("iron")]
    worst, arm_worst = {}, {}
    for f in range(0, frames, step):
        P = Pose(); solve(P, at(f)); apply(P)
        bpy.context.view_layer.update()
        dg = bpy.context.evaluated_depsgraph_get()
        ev = body.evaluated_get(dg)
        me = ev.to_mesh()
        cos_now = [v.co.copy() for v in me.vertices]
        polys = [tuple(p.vertices) for p in me.polygons]
        tree = BVHTree.FromPolygons(cos_now, polys)
        ev.to_mesh_clear()
        hits = {}
        # limbs through the body or each other: capsules around the bones
        caps = capsules(P)
        for i, (na, a0, a1, ra) in enumerate(caps):
            for nb, b0, b1, rb in caps[i + 1:]:
                if frozenset((na, nb)) in SKIP_PAIRS or na.split(".")[0] == nb.split(".")[0] == "torso":
                    continue
                d = seg_dist(a0, a1, b0, b1)
                over = ra + rb - d - LIMB_TOL
                if over > 0:
                    k = (na, nb)
                    hits[k] = max(hits.get(k, 0), over)
        for o in bells:
            mw = o.matrix_world
            pts = [mw @ v.co for v in o.data.vertices]
            c = sum(pts, Vector()) / len(pts)
            pts += [c] + [c.lerp(p, 0.5) for p in pts]
            for p in pts:
                loc, nrm, idx, dist = tree.find_nearest(p)
                if loc is None or (p - loc).dot(nrm) >= 0:
                    continue
                part = owner[polys[idx][0]]
                if part.startswith(("hand", "fingers")):
                    continue
                key = (o.parent.name, part)
                hits[key] = max(hits.get(key, 0), dist)
        for s_, st in getattr(P, "armstat", {}).items():
            for i, lim in enumerate((ARM_LIMITS)):
                key = ("arm." + s_, ("elbow-twist", "wrist-twist", "wrist-bend")[i])
                if st[i] > arm_worst.get(key, (0,))[0]:
                    arm_worst[key] = (st[i], f, at(f), lim)
        for k, d in hits.items():
            if d > worst.get(k, (0,))[0]:
                worst[k] = (d, f, at(f))
    for (a, b), (d, f, t) in sorted(worst.items(), key=lambda kv: -kv[1][0]):
        if d >= 0.003:
            print("CHECK %-10s in %-10s %3.0f mm  (frame %d, t=%.2f)" % (a, b, d * 1000, f, t))
    bad_arm = False
    for (a, b), (d, f, t, lim) in sorted(arm_worst.items()):
        flag = d > lim
        bad_arm |= flag
        print("ARM   %-7s %-12s %4.0f deg%s  (frame %d, t=%.2f)" % (a, b, d, "  <-- TOO MUCH" if flag else "", f, t))
    print("CHECK DONE", "ok" if all(v[0] < 0.003 for v in worst.values()) and not bad_arm else "")


def run(solve, timing, prefix="f"):
    frames, at = timeline(timing)
    if os.environ.get("WB"):
        sc.render.engine = "BLENDER_WORKBENCH"
        sc.display.shading.light = "STUDIO"
        sc.display.shading.color_type = "VERTEX" if os.environ.get("WB") == "hl" else "MATERIAL"
        if os.environ.get("WB") == "hl":
            body.data.color_attributes.new("hlc", "FLOAT_COLOR", "POINT")
            ca = body.data.color_attributes["hlc"]
            for i, a in enumerate(body.data.attributes["hl"].data):
                ca.data[i].color = (0.2 + 0.8 * a.value, 0.3, 0.6 - 0.5 * a.value, 1)
            body.data.color_attributes.active_color = ca
    os.makedirs(OUT, exist_ok=True)

    def render(t, path):
        P = Pose(); solve(P, t); apply(P)
        sc.render.filepath = path
        bpy.ops.render.render(write_still=True)

    if MODE == "none":
        for t in (0, 1):
            P = Pose(); solve(P, t); apply(P)
    elif MODE == "check":
        check(solve, frames, at)
    elif MODE == "still":
        for t in (ARGV[2:] or ["0", "1"]):
            render(float(t), os.path.join(OUT, "%s_t%03d.png" % (prefix, round(float(t) * 100))))
    else:
        first = int(os.environ.get("FROM", "0"))
        for f in range(first, frames):
            sc.frame_set(f)
            render(at(f), os.path.join(OUT, "%s_%03d.png" % (prefix, f)))
    print("FRAMES", frames)
