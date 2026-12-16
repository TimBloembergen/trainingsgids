# Underhand bent-over row (exercise id 'pullover'): hinged to about 45 degrees, palms forward,
# elbows pulled along the sides towards the hips.
# Run: xvfb-run -a blender -b --python tools/blender/row.py -- <out_dir> still 0 1 | anim
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene as S
from mathutils import Vector, Quaternion

S.setup(hl={"lats": 1.0, "upperback": 0.85, "biceps": 0.6}, lights_at=(0, 0.1, 0.9))
S.camera((-2.3, 1.2, 1.6), (0, -0.08, 0.82), lens=42)
DB = {s: S.dumbbell("db" + s) for s, _ in S.SIDES}
HINGE = 50
WX, WY, WZ = 0.2, -0.04, 0.9   # wrist at the top of the row


def solve(P, t):
    a = HINGE
    P.torso(Vector((0, 0.13, 0.865)), S.rot_x(a - 6), S.rot_x(a), S.rot_x(a - 3 * t), S.rot_x(a - 12), S.rot_x(a - 22))
    for s, sx in S.SIDES:
        ankle = Vector((sx * 0.13, 0.045, 0.085))
        ball = Vector((sx * 0.15, -0.1, 0.025))
        P.leg(s, ankle, Vector((0, -1, 0)), ball, ball + Vector((sx * 0.005, -0.075, -0.005)))
    for s, sx in S.SIDES:
        sh = P.tail("clav." + s)
        reach = 0.97 * (S.LEN["upperarm." + s] + S.LEN["forearm." + s])
        bottom = sh + Vector((sx * 0.02, -0.03, -1)).normalized() * reach      # hanging under the shoulders
        top = Vector((sx * WX, WY, WZ))                                       # by the hips, in front of the thighs
        wrist = bottom.lerp(top, t)
        fa = (wrist - bottom).normalized() if t > 0 else Vector((0, 0, -1))
        P.arm(s, sx, wrist, Vector((sx * 0.25, 1, 0.5)), hand_dir=Vector((0, -0.1 * (1 - t), -1)).normalized(),
              palm=Vector((0, -1, 0)))
        c, h = P.grip(s, sx)
        S.place_db(DB[s], c, h)


S.run(solve, timing=[(0.3, None), (1.0, 1), (1.0, None), (2.0, 0)], prefix="row")
