# Lying triceps extension (skull crusher) on the flat bench: arms straight above the shoulders, palms facing each
# other; only the elbows bend and the dumbbells drop beside the head.
# Run: xvfb-run -a blender -b --python tools/blender/skull_crusher.py -- <out_dir> still 0 1 | anim
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene as S
from mathutils import Vector, Matrix

S.setup(hl={"triceps": 1.0}, lights_at=(0, 0.3, 0.6))
S.camera((-2.05, -1.2, 1.5), (0.02, 0.45, 0.7), lens=40)
TOP = 0.44
S.flat_bench(-0.3, 0.95, top=TOP)
DB = {s: S.dumbbell("db" + s, size=0.85) for s, _ in S.SIDES}
D, NRM = Vector((0, 1, 0)), Vector((0, 0, 1))
F = Matrix((S.X, -NRM, D)).transposed()
ROOT = Vector((0, -0.02, TOP)) + NRM * 0.105
HIPC = ROOT + F @ ((Vector(S.J["hip.L"]) + Vector(S.J["hip.R"])) / 2 - Vector(S.J["root"]))
FLEX = 105   # elbow bend at the bottom


def solve(P, t):
    P.torso(HIPC, F, F @ S.rot_x(-3), F @ S.rot_x(-5), F @ S.rot_x(4), F @ S.rot_x(2))
    for s, sx in S.SIDES:
        ank = Vector((sx * 0.27, -0.44, 0.085))
        fwd = Vector((sx * 0.25, -1, 0)).normalized()
        ball = ank + Vector((fwd.x, fwd.y, -0.38)).normalized() * 0.158
        P.leg(s, ank, Vector((sx * 0.25, -0.2, 1)), ball, ball + fwd * 0.075)
    th = math.radians(FLEX * t)
    for s, sx in S.SIDES:
        X = Vector((sx, 0, 0))
        sh = P.tail("clav." + s)
        ua = (S.Z + D * 0.1 - X * 0.02).normalized()       # upper arms still, tipped a little towards the head
        elb = sh + ua * S.LEN["upperarm." + s]
        back = (D - ua * ua.dot(D)).normalized()
        fa = ua * math.cos(th) + back * math.sin(th)
        wrist = elb + fa * S.LEN["forearm." + s]
        P.arm(s, sx, wrist, -D, hand_dir=fa, palm=-X, elbow=elb)
        c, h = P.grip(s, sx)
        S.place_db(DB[s], c, h)


S.run(solve, timing=[(0.3, None), (2.0, 1), (0.3, None), (1.0, 0)], prefix="skull")
