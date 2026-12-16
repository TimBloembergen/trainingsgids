# Incline dumbbell fly on the bench at 30 degrees (seat 15): a wide hugging arc with soft, fixed elbows.
# Run: xvfb-run -a blender -b --python tools/blender/incline_fly.py -- <out_dir> still 0 1 | anim
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene as S
from mathutils import Vector, Matrix, Quaternion

S.setup(hl={"chest": 1.0, "delts": 0.3}, lights_at=(0, 0.3, 0.8))
S.camera((-2.05, -1.6, 1.72), (0.02, 0.32, 0.98), lens=40)
D, NRM = S.adjustable_bench(30)
DB = {s: S.dumbbell("db" + s) for s, _ in S.SIDES}
F = Matrix((S.X, -NRM, D)).transposed()                  # rest axes -> lying on the backrest
ROOT = Vector((0, S.HINGE_Y, S.SEAT_TOP)) + D * 0.07 + NRM * 0.105
HIPC = ROOT + F @ ((Vector(S.J["hip.L"]) + Vector(S.J["hip.R"])) / 2 - Vector(S.J["root"]))


def solve(P, t):
    arch = S.rot_x(-4 * t)
    P.torso(HIPC, F, F, F @ arch, F @ S.rot_x(-6), F @ S.rot_x(-9))
    for s, sx in S.SIDES:   # feet flat on the floor, knees out (as in the press)
        ank = Vector((sx * 0.26, -0.33, 0.085))
        fwd = Vector((sx * 0.25, -1, 0)).normalized()
        ball = ank + Vector((fwd.x, fwd.y, -0.35)).normalized() * 0.158
        P.leg(s, ank, Vector((sx * 0.3, -0.8, 0.6)), ball, ball + fwd * 0.075)
    hug = P.chest_point((0, -0.1, 1.3)) + NRM * 0.55          # the centre the arms curve around
    for s, sx in S.SIDES:
        X = Vector((sx, 0, 0))
        sh = P.tail("clav." + s)
        l1, l2 = S.LEN["upperarm." + s], S.LEN["forearm." + s]
        d_top = (S.Z - X * 0.12).normalized()
        d_bot = (X * 0.92 - NRM * 0.12 - D * 0.18).normalized()   # out to the side, elbows at shoulder height
        d = Quaternion().slerp(d_top.rotation_difference(d_bot), t) @ d_top
        elb = sh + d * l1
        k = hug - elb
        k = (k - d * k.dot(d)).normalized()
        fa = (d * math.cos(math.radians(28)) + k * math.sin(math.radians(28))).normalized()
        wrist = elb + fa * l2
        P.arm(s, sx, wrist, -k, hand_dir=fa, palm=k, elbow=elb)
        c, h = P.grip(s, sx)
        S.place_db(DB[s], c, h)


S.run(solve, timing=[(0.3, None), (2.0, 1), (0.3, None), (1.0, 0)], prefix="fly")
