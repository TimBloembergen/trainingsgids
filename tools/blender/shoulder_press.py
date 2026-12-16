# Seated dumbbell shoulder press on the bench at 80 degrees (seat 15): from ear height to straight overhead.
# Run: xvfb-run -a blender -b --python tools/blender/shoulder_press.py -- <out_dir> still 0 1 | anim
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene as S
from mathutils import Vector, Quaternion

S.setup(hl={"deltsall": 1.0, "triceps": 0.6}, lights_at=(0, 0.05, 1.0))
S.camera((-2.3, -2.1, 1.35), (0, 0.0, 1.0), lens=40)
D, NRM = S.adjustable_bench(80)
DB = {s: S.dumbbell("db" + s) for s, _ in S.SIDES}
HIPC = Vector((0, 0.05, 0.53))


def seated_upright(P, lean=-10):
    r = S.rot_x(lean)
    P.torso(HIPC, S.rot_x(lean + 4), r, r, S.rot_x(lean + 8), S.rot_x(lean + 10))
    S.seated_legs(P)
    return r


def solve(P, t):
    r = seated_upright(P)
    U, fwd = r @ S.Z, r @ Vector((0, -1, 0))
    for s, sx in S.SIDES:
        X = r @ Vector((sx, 0, 0))
        sh = P.tail("clav." + s)
        l1, l2 = S.LEN["upperarm." + s], S.LEN["forearm." + s]
        d_bot = (X * 0.8 + fwd * 0.35 - U * 0.45).normalized()   # elbows a bit forward, not straight out
        d_top = (U * 0.96 + X * 0.2 + fwd * 0.05).normalized()
        d = Quaternion().slerp(d_bot.rotation_difference(d_top), t) @ d_bot
        elb = sh + d * l1
        wrist = elb + (U * 0.97 - X * 0.12 * t + fwd * 0.05).normalized() * l2
        P.arm(s, sx, wrist, -fwd, hand_dir=U, palm=fwd, elbow=elb)
        c, h = P.grip(s, sx)
        S.place_db(DB[s], c, h)


S.run(solve, timing=[(1.0, 1), (0.3, None), (2.0, 0), (0.4, None)], prefix="shoulder")
