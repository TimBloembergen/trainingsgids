# Forearm plank: elbows under the shoulders, forearms on the floor, up on the toes, one straight line from head to
# heels; held still with calm breathing.
# Run: xvfb-run -a blender -b --python tools/blender/plank.py -- <out_dir> still 0 1 | anim
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene as S
from mathutils import Vector, Matrix

S.setup(hl={"abs": 1.0, "glutes": 0.3}, lights_at=(0, 0.1, 0.35))
S.camera((-2.45, -0.9, 1.1), (0, 0.15, 0.3), lens=38)
FP = Matrix((-S.X, S.Z, S.Y)).transposed()      # rest axes -> face down, head towards +Y


def solve(P, t):
    l1 = S.LEN["upperarm.L"]
    legs = S.LEN["thigh.L"] + S.LEN["shin.L"] - 0.012
    want_sh = 0.05 + l1 * 0.985                       # shoulder height with the elbow on the floor below it
    a = math.radians(10)
    hipc = Vector((0, 0, 0.3))
    for _ in range(4):                                # settle the body line so elbows and toes both reach the floor
        rot = S.rot_x(math.degrees(a)) @ FP
        breathe = S.rot_x(0.6 * t)
        P.torso(hipc, rot, rot, breathe @ rot, rot @ S.rot_x(-12), rot @ S.rot_x(-10))
        sh = (P.tail("clav.L") + P.tail("clav.R")) / 2
        hipc.z += want_sh - sh.z
        hip = P.child_head("thigh.L", "pelvis")
        span = (sh - hip).length
        a = math.asin(max(min((want_sh - 0.13) / (span + legs), 0.5), 0.0))
    body = rot @ S.Z                                  # hips -> head
    hipc.z += 0.004 * t
    P.torso(hipc, rot, rot, S.rot_x(0.6 * t) @ rot, rot @ S.rot_x(-12), rot @ S.rot_x(-10))
    for s, sx in S.SIDES:
        hip = P.child_head("thigh." + s, "pelvis")
        ank = hip - body * legs + Vector((-sx * 0.02, 0, 0))
        ball = ank + Vector((0, -0.11, -0.095))
        ball.z = 0.025
        P.leg(s, ank, Vector((0, 0, -1)), ball, ball + Vector((0, -0.07, -0.004)),
              foot_up=Vector((0, 0.65, -0.76)))
    for s, sx in S.SIDES:
        sh = P.tail("clav." + s)
        elb = Vector((sh.x, sh.y, 0.05))
        wrist = elb + Vector((-sh.x * 0.35, S.LEN["forearm." + s] * 0.98, 0.0))
        wrist.z = 0.04
        inward = Vector((-1 if sh.x > 0 else 1, 0, 0))
        P.arm(s, sx, wrist, Vector((0, -1, 0)), hand_dir=Vector((-sh.x * 0.5, 1, 0)).normalized(),
              palm=inward, curl=(85, 95), elbow=elb)                    # loose fists, thumbs up


S.run(solve, timing=[(1.6, 1), (1.6, 0)], prefix="plank")
