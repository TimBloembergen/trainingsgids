# Glute bridge with the heels on the flat bench: lying on the floor, a heavy dumbbell across the hips held with
# both hands; hips up until shoulders, hips and knees form one straight sloping line, squeeze, lower.
# Run: xvfb-run -a blender -b --python tools/blender/glute_bridge.py -- <out_dir> still 0 1 | anim
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene as S
from mathutils import Vector, Matrix

S.setup(hl={"glutes": 1.0, "hams": 0.5}, lights_at=(0, -0.2, 0.4))
S.camera((-2.9, -0.45, 1.45), (0, -0.4, 0.35), lens=34)
TOP = 0.44
S.flat_bench(-1.55, -0.38, top=TOP)
DB = S.dumbbell("db", size=1.15)
D, NRM = Vector((0, 1, 0)), Vector((0, 0, 1))
F = Matrix((S.X, -NRM, D)).transposed()
SHY = 0.55           # where the shoulder blades rest on the floor
SPINE = 0.5          # hip centre -> shoulders
LIFT = 30            # torso angle at the top


def solve(P, t):
    a = math.radians(LIFT * t)
    hipc = Vector((0, SHY - SPINE * math.cos(a), 0.105 + SPINE * math.sin(a)))
    tilt = S.rot_x(-math.degrees(a))
    P.torso(hipc, tilt @ F, tilt @ F, S.rot_x(-math.degrees(a) * 0.7) @ F, S.rot_x(10 * t) @ F, F)
    for s, sx in S.SIDES:
        heel = Vector((sx * 0.12, -0.52, TOP + 0.075))
        fwd = Vector((0, -0.25, 1)).normalized()        # feet point up, resting on the heels
        ball = heel + fwd * 0.15
        P.leg(s, heel, Vector((sx * 0.1, 0, 1)), ball, ball + fwd * 0.075, foot_up=Vector((0, 1, 0.25)))
    prot = P.W["pelvis"][0]
    belly = prot @ Vector((0, -1, 0))
    toward_head = prot @ S.Z
    c = hipc + belly * 0.215 + toward_head * 0.08
    S.place_db(DB, c, S.X, up=belly)
    for s, sx in S.SIDES:
        side = Vector((sx, 0, 0))
        wrist = c + side * 0.06 + belly * 0.05 + toward_head * 0.08
        P.arm(s, sx, wrist, side * 0.6 + belly * 0.4, hand_dir=(-toward_head * 0.6 - belly * 0.6).normalized(),
              palm=-belly, curl=(70, 80))


S.run(solve, timing=[(1.0, 1), (1.0, None), (2.0, 0), (0.3, None)], prefix="bridge")
