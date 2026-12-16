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
FLEX = 110   # elbow bend at the bottom: hands behind the neck


def solve(P, t):
    r = S.rot_x(-10)
    P.torso(HIPC, S.rot_x(-6), r, r, S.rot_x(-2), S.rot_x(4))
    S.seated_legs(P)
    U, fwd = r @ S.Z, r @ Vector((0, -1, 0))
    back = -fwd
    elbs = {}
    for s, sx in S.SIDES:
        X = r @ Vector((sx, 0, 0))
        sh = P.tail("clav." + s)
        ua = (U * 0.97 - X * 0.1 + fwd * 0.04).normalized()      # upper arms by the ears, they stay still
        elbs[s] = sh + ua * S.LEN["upperarm." + s]
    emid = (elbs["L"] + elbs["R"]) / 2
    half = (elbs["L"] - elbs["R"]).length / 2
    # both hands stay together under the top bell; only the forearms hinge backwards over the elbows
    phi = math.radians(FLEX * t)
    l2 = S.LEN["forearm.L"]
    reach = math.sqrt(max(l2 * l2 - (half - 0.05) ** 2, 0.01))
    axis = (U * math.cos(phi) + back * math.sin(phi)).normalized()
    hands = emid + axis * reach
    side = r @ S.X
    S.place_db(DB, hands - axis * 0.03, axis, up=side.cross(axis))
    for s, sx in S.SIDES:
        X = r @ Vector((sx, 0, 0))
        wrist = hands + X * 0.05 - axis * 0.03
        palm = (axis * 0.45 - X * 0.9).normalized()
        hand_dir = (axis * 0.85 - X * 0.5).normalized()
        P.arm(s, sx, wrist, -fwd, hand_dir=hand_dir, palm=palm, fore_palm=-X, elbow=elbs[s], curl=(60, 70))


S.run(solve, timing=[(0.3, None), (2.0, 1), (0.3, None), (1.0, 0)], prefix="tricep")
