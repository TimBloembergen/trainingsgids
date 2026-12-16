# Seated overhead tricep extension on the bench at 80 degrees: one dumbbell in both hands, cupped under the
# top bell, lowered behind the head by bending only the elbows.
# Run: xvfb-run -a blender -b --python tools/blender/tricep_ext.py -- <out_dir> still 0 1 | anim
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene as S
from mathutils import Vector, Matrix

S.setup(hl={"triceps": 1.0}, lights_at=(0, 0.05, 1.05))
S.camera((-2.7, 0.35, 1.45), (0, 0.08, 1.05), lens=40)
D, NRM = S.adjustable_bench(80, back_len=0.66)   # backrest up to the shoulder blades
DB = S.dumbbell("db", size=1.0)
HIPC = Vector((0, 0.05, 0.53))
FLEX = 145   # elbow bend at the bottom: hands behind the neck


def solve(P, t):
    r = S.rot_x(-10)
    P.torso(HIPC, S.rot_x(-6), r, r, S.rot_x(-2), S.rot_x(4))
    S.seated_legs(P)
    U, fwd = r @ S.Z, r @ Vector((0, -1, 0))
    elbs, axis_sum, hands = {}, Vector(), {}
    for s, sx in S.SIDES:
        X = r @ Vector((sx, 0, 0))
        sh = P.tail("clav." + s)
        ua = (U * 0.96 + X * 0.1 + fwd * 0.12).normalized()       # upper arms by the ears, fixed
        elb = sh + ua * S.LEN["upperarm." + s]
        # the forearm turns backwards over the elbow (about the side axis) and leans in to meet the other hand
        fa = Matrix.Rotation(math.radians(-FLEX * t), 3, r @ S.X) @ ua
        fa = (fa - X * 0.42).normalized()
        elbs[s] = (elb, fa, X)
    for s, sx in S.SIDES:
        elb, fa, X = elbs[s]
        wrist = elb + fa * S.LEN["forearm." + s]
        hands[s] = wrist
    axis = ((elbs["L"][1] + elbs["R"][1]) / 2).normalized()           # the dumbbell lies along the forearms
    mid = (hands["L"] + hands["R"]) / 2
    c = mid + axis * 0.02                                              # handle centre between the palms
    S.place_db(DB, c - axis * 0.04, axis, up=fwd)
    for s, sx in S.SIDES:
        elb, fa, X = elbs[s]
        palm = (axis * 0.85 - X * 0.5).normalized()
        hand_dir = (axis * 0.55 - X * 0.7 + fwd.cross(X).normalized() * 0.0).normalized()
        P.arm(s, sx, hands[s], -fwd, hand_dir=hand_dir, palm=palm, fore_palm=-X, elbow=elb, curl=(60, 70))


S.run(solve, timing=[(0.3, None), (2.0, 1), (0.3, None), (1.0, 0)], prefix="tricep")
