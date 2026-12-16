# Flat dumbbell press on the flat bench: feet on the floor, dumbbells lowered until the upper arms are just
# below bench level (elbows ~45-60 degrees from the body), then pressed straight up.
# Run: xvfb-run -a blender -b --python tools/blender/flat_press.py -- <out_dir> still 0 1 | anim
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene as S
from mathutils import Vector, Matrix, Quaternion

S.setup(hl={"chest": 1.0, "triceps": 0.5, "delts": 0.3}, lights_at=(0, 0.3, 0.6))
S.camera((-2.05, -1.45, 1.45), (0.02, 0.3, 0.62), lens=40)
TOP = 0.44
S.flat_bench(-0.3, 0.95, top=TOP)
DB = {s: S.dumbbell("db" + s) for s, _ in S.SIDES}
D, NRM = Vector((0, 1, 0)), Vector((0, 0, 1))             # along the bench to the head, up
F = Matrix((S.X, -NRM, D)).transposed()                   # rest axes -> lying on the pad
ROOT = Vector((0, -0.02, TOP)) + NRM * 0.105
HIPC = ROOT + F @ ((Vector(S.J["hip.L"]) + Vector(S.J["hip.R"])) / 2 - Vector(S.J["root"]))


def solve(P, t):
    P.torso(HIPC, F, F @ S.rot_x(-3), F @ S.rot_x(-5), F @ S.rot_x(4), F @ S.rot_x(2))
    for s, sx in S.SIDES:   # feet flat on the floor, knees bent and a little out
        ank = Vector((sx * 0.27, -0.44, 0.085))
        fwd = Vector((sx * 0.25, -1, 0)).normalized()
        ball = ank + Vector((fwd.x, fwd.y, -0.38)).normalized() * 0.158
        P.leg(s, ank, Vector((sx * 0.25, -0.2, 1)), ball, ball + fwd * 0.075)
    for s, sx in S.SIDES:
        X = Vector((sx, 0, 0))
        sh = P.tail("clav." + s)
        l1, l2 = S.LEN["upperarm." + s], S.LEN["forearm." + s]
        d_top = (S.Z - X * 0.1).normalized()                        # arms straight above the chest
        d_bot = (X * 0.78 - D * 0.42 - S.Z * 0.42).normalized()     # elbows ~55 deg from the body, below bench level
        d = Quaternion().slerp(d_top.rotation_difference(d_bot), t) @ d_top
        elb = sh + d * l1
        fa = (S.Z - X * 0.08 * (1 - t)).normalized()               # forearms stay vertical
        wrist = elb + fa * l2
        P.arm(s, sx, wrist, -D + X * 0.3, hand_dir=fa, palm=-D, elbow=elb)
        c, h = P.grip(s, sx)
        S.place_db(DB[s], c, h)


S.run(solve, timing=[(0.3, None), (2.0, 1), (0.4, None), (1.0, 0)], prefix="flatpress")
