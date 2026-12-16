# Standing hammer curl: elbows by the sides, thumbs up (neutral grip) the whole way.
# Run: xvfb-run -a blender -b --python tools/blender/hammer.py -- <out_dir> still 0 1 | anim
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene as S
from mathutils import Vector

S.setup(hl={"biceps": 1.0, "forearm": 0.8}, lights_at=(0, 0.0, 0.95))
S.camera((-2.3, -2.0, 1.25), (0, -0.05, 0.95), lens=40)
DB = {s: S.dumbbell("db" + s) for s, _ in S.SIDES}
CURL = 128   # elbow flexion at the top


def solve(P, t):
    P.torso(Vector((0, 0.02, 0.88)), S.rot_x(1))
    for s, sx in S.SIDES:
        ankle = Vector((sx * 0.14, 0.045, 0.085))
        ball = Vector((sx * 0.16, -0.1, 0.025))
        P.leg(s, ankle, Vector((0, -1, 0)), ball, ball + Vector((sx * 0.005, -0.075, -0.005)))
    th = math.radians(CURL * t)
    for s, sx in S.SIDES:
        sh = P.tail("clav." + s)
        elb = sh + Vector((sx * 0.17, -0.06, -1)).normalized() * S.LEN["upperarm." + s]
        fa = Vector((sx * 0.24 * math.cos(th), -math.sin(th), -math.cos(th))).normalized()
        wrist = elb + fa * S.LEN["forearm." + s]
        P.arm(s, sx, wrist, Vector((0, 1, 0)), hand_dir=fa, palm=Vector((-sx, 0, 0)), elbow=elb)
        c, h = P.grip(s, sx)
        S.place_db(DB[s], c, h)


S.run(solve, timing=[(1.0, 1), (0.4, None), (2.0, 0), (0.3, None)], prefix="hammer")
