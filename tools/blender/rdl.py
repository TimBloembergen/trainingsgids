# Romanian deadlift with two dumbbells: hips back with a flat back, soft knees, the weights close to the legs.
# Run: xvfb-run -a blender -b --python tools/blender/rdl.py -- <out_dir> still 0 1 | anim
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene as S
from mathutils import Vector

S.setup(hl={"hams": 1.0, "glutes": 0.85}, lights_at=(0, 0.05, 0.8))
S.camera((-2.85, 0.75, 1.2), (0, -0.02, 0.78), lens=40)
DB = {s: S.dumbbell("db" + s) for s, _ in S.SIDES}

HINGE = 72   # torso angle from vertical at the bottom


def solve(P, t):
    hipc = S.lerp((0, 0.03, 0.875), (0, 0.15, 0.855), t)
    a = HINGE * t
    P.torso(hipc, S.rot_x(a * 0.92), S.rot_x(a), S.rot_x(a), S.rot_x(a - 8 * t), S.rot_x(a - 16 * t))
    knees = {}
    for s, sx in S.SIDES:
        ankle = Vector((sx * 0.13, 0.045, 0.085))
        ball = Vector((sx * 0.15, -0.1, 0.025))
        toe = ball + Vector((sx * 0.005, -0.075, -0.005))
        knees[s] = P.leg(s, ankle, Vector((0, -1, 0)), ball, toe)
    for s, sx in S.SIDES:
        sh = P.tail("clav." + s)
        reach = 0.97 * (S.LEN["upperarm." + s] + S.LEN["forearm." + s])
        # the dumbbells slide down the front of the legs: wrist just in front of the thigh / knee line
        y = min(sh.y, knees[s].y - 0.1 - 0.05 * (1 - t))
        dz = math.sqrt(max(reach ** 2 - (y - sh.y) ** 2 - 0.02 ** 2, 0.01))
        wrist = Vector((sx * 0.16, y, sh.z - dz))
        P.hang_arm(s, sx, wrist, palm=Vector((0, 1, 0)), db=DB[s])


S.run(solve, timing=[(0.5, None), (2.0, 1), (0.3, None), (1.0, 0)], prefix="rdl")
