# Reverse crunch on the flat bench: lying on the back, hands holding the bench behind the head, knees at 90 degrees
# above the hips; the pelvis rolls up and the knees come to the chest, hips a few cm off the pad; back in 2 seconds.
# Run: xvfb-run -a blender -b --python tools/blender/reverse_crunch.py -- <out_dir> still 0 1 | anim
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene as S
from mathutils import Vector, Matrix

S.setup(hl={"abs": 1.0}, lights_at=(0, 0.3, 0.7))
S.camera((-2.3, -0.9, 1.5), (0, 0.25, 0.7), lens=38)
TOP = 0.44
S.flat_bench(-0.3, 1.0, top=TOP)
D = Vector((0, 1, 0))
F = Matrix((S.X, -S.Z, D)).transposed()
ROOT = Vector((0, 0.05, TOP + 0.105))
HIPC = ROOT + F @ ((Vector(S.J["hip.L"]) + Vector(S.J["hip.R"])) / 2 - Vector(S.J["root"]))


def solve(P, t):
    roll = 28 * t
    hipc = HIPC + Vector((0, 0.03 * t, 0.05 * t))
    P.torso(hipc, S.rot_x(-roll) @ F, S.rot_x(-roll * 0.35) @ F, F @ S.rot_x(-2), F @ S.rot_x(6), F @ S.rot_x(4))
    b = math.radians(5 + 42 * t)                                    # thighs tip towards the chest
    thigh = S.Z * math.cos(b) + D * math.sin(b)
    shin = -D * math.cos(b) + S.Z * math.sin(b)
    for s, sx in S.SIDES:
        hip = P.child_head("thigh." + s, "pelvis")
        knee = hip + (thigh + Vector((sx * 0.04, 0, 0))).normalized() * S.LEN["thigh." + s]
        ank = knee + shin * S.LEN["shin." + s]
        foot = (thigh * 0.75 + shin * 0.65).normalized()
        ball = ank + foot * 0.15
        P.leg(s, ank, thigh + shin * 0.2, ball, ball + foot * 0.075, foot_up=-shin)
    for s, sx in S.SIDES:   # hands hold the sides of the pad behind the head, elbows up and out
        wrist = Vector((sx * 0.175, 0.83, TOP - 0.01))
        P.arm(s, sx, wrist, Vector((sx * 0.5, 0, 1)), hand_dir=Vector((-sx * 0.3, 0.1, -1)).normalized(),
              palm=Vector((-sx, 0, 0)), curl=(80, 90))


S.run(solve, timing=[(1.0, 1), (0.4, None), (2.0, 0), (0.3, None)], prefix="revcrunch")
