# Standing dumbbell lateral raise: soft elbows, arms out to the sides up to shoulder height, little finger level
# with the thumb, lowered slowly.
# Run: xvfb-run -a blender -b --python tools/blender/lateral_raise.py -- <out_dir> still 0 1 | anim
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene as S
from mathutils import Vector, Quaternion

S.setup(hl={"deltsall": 1.0}, lights_at=(0, -0.1, 1.1))
S.camera((-1.35, -2.75, 1.35), (0, 0, 1.1), lens=40)
DB = {s: S.dumbbell("db" + s, size=0.8) for s, _ in S.SIDES}
BEND = 15   # soft elbows


def solve(P, t):
    P.torso(Vector((0, 0.02, 0.88)), S.rot_x(1))
    for s, sx in S.SIDES:
        ankle = Vector((sx * 0.14, 0.045, 0.085))
        ball = Vector((sx * 0.16, -0.1, 0.025))
        P.leg(s, ankle, Vector((0, -1, 0)), ball, ball + Vector((sx * 0.005, -0.075, -0.005)))
    for s, sx in S.SIDES:
        X = Vector((sx, 0, 0))
        fwd = Vector((0, -1, 0))
        sh = P.tail("clav." + s)
        l1, l2 = S.LEN["upperarm." + s], S.LEN["forearm." + s]
        d_bot = (-S.Z + X * 0.3 + fwd * 0.08).normalized()
        d_top = (X + fwd * 0.18 + S.Z * 0.02).normalized()      # a little in front of the body (scapular plane)
        d = Quaternion().slerp(d_bot.rotation_difference(d_top), t) @ d_bot
        elb = sh + d * l1
        bend = fwd - d * fwd.dot(d)
        bend = bend.normalized()
        fa = (d * math.cos(math.radians(BEND)) + bend * math.sin(math.radians(BEND))).normalized()
        wrist = elb + fa * l2
        palm = (-X).lerp(-S.Z, t).normalized()
        palm = (palm - fa * palm.dot(fa)).normalized()
        P.arm(s, sx, wrist, -bend, hand_dir=fa, palm=palm, elbow=elb)
        c, h = P.grip(s, sx)
        S.place_db(DB[s], c, h)


S.run(solve, timing=[(1.0, 1), (0.5, None), (2.0, 0), (0.3, None)], prefix="lateral")
