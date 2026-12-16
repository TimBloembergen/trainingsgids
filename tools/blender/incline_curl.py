# Incline dumbbell curl on the bench at 55 degrees: back and head against the backrest, arms hanging straight
# down (elbows just behind the body), curled up without moving the elbows forward. Little arch in the back and
# the shoulders a touch forward, so the stretched chest doesn't bulge out.
# Run: xvfb-run -a blender -b --python tools/blender/incline_curl.py -- <out_dir> still 0 1 | anim
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene as S
from mathutils import Vector, Matrix

S.setup(hl={"biceps": 1.0, "forearm": 0.4}, lights_at=(0, 0.2, 0.8))
S.camera((-2.3, -1.25, 1.25), (0, 0.2, 0.75), lens=40)
D, NRM = S.adjustable_bench(55)
DB = {s: S.dumbbell("db" + s) for s, _ in S.SIDES}
F = Matrix((S.X, -NRM, D)).transposed()
ROOT = Vector((0, S.HINGE_Y, S.SEAT_TOP)) + D * 0.07 + NRM * 0.105
HIPC = ROOT + F @ ((Vector(S.J["hip.L"]) + Vector(S.J["hip.R"])) / 2 - Vector(S.J["root"]))
CURL = 112


def solve(P, t):
    P.torso(HIPC, F @ S.rot_x(8), F @ S.rot_x(4), F @ S.rot_x(4), F @ S.rot_x(16), F @ S.rot_x(28),
            clav=lambda s, sx: F @ S.rot_x(12))
    for s, sx in S.SIDES:
        ank = Vector((sx * 0.12, -0.5, 0.085))
        fwd = Vector((sx * 0.25, -1, 0)).normalized()
        ball = ank + Vector((fwd.x, fwd.y, -0.38)).normalized() * 0.158
        P.leg(s, ank, Vector((sx * 0.02, -0.6, 1)), ball, ball + fwd * 0.075)
    th = math.radians(CURL * t)
    for s, sx in S.SIDES:
        sh = P.tail("clav." + s)
        elb = sh + Vector((sx * 0.33, -0.12, -1)).normalized() * S.LEN["upperarm." + s]
        fa = Vector((sx * 0.3 * math.cos(th) + sx * 0.12, -math.sin(th), -math.cos(th))).normalized()
        palm = Vector((0, -math.cos(th), math.sin(th)))
        wrist = elb + fa * S.LEN["forearm." + s]
        P.arm(s, sx, wrist, Vector((0, 1, 0)), hand_dir=fa, palm=palm, elbow=elb)
        c, h = P.grip(s, sx)
        S.place_db(DB[s], c, h)


S.run(solve, timing=[(1.0, 1), (0.4, None), (2.0, 0), (0.3, None)], prefix="inclinecurl")
