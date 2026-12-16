# Seated bent-over rear delt raise: sitting on the end of the flat bench, chest towards the thighs,
# light dumbbells raised out to the sides to shoulder height.
# Run: xvfb-run -a blender -b --python tools/blender/rear_delt.py -- <out_dir> still 0 1 | anim
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene as S
from mathutils import Vector, Quaternion

S.setup(hl={"reardelts": 1.0, "upperback": 0.8}, lights_at=(0, 0.0, 0.7))
S.camera((-1.75, -2.1, 1.7), (0, -0.12, 0.6), lens=42)
S.flat_bench(-0.1, 1.1)
DB = {s: S.dumbbell("db" + s, size=0.8) for s, _ in S.SIDES}


def solve(P, t):
    P.torso(Vector((0, 0.06, 0.53)), S.rot_x(56), S.rot_x(70), S.rot_x(76), S.rot_x(68), S.rot_x(56))
    S.seated_legs(P, feet_y=-0.4, width=0.15, knee_out=0.05)
    for s, sx in S.SIDES:
        X = Vector((sx, 0, 0))
        sh = P.tail("clav." + s)
        l1, l2 = S.LEN["upperarm." + s], S.LEN["forearm." + s]
        d_bot = (-S.Z + X * 0.5 + Vector((0, 0.05, 0))).normalized()
        d_top = (X * 0.97 + S.Z * 0.08).normalized()
        d = Quaternion().slerp(d_bot.rotation_difference(d_top), t) @ d_bot
        elb = sh + d * l1
        bend = (-S.Z - d * (-S.Z).dot(d))
        bend = bend.normalized() if bend.length > 1e-3 else -X
        fa = (d * math.cos(math.radians(18)) + bend * math.sin(math.radians(18))).normalized()
        wrist = elb + fa * l2
        palm = (-X).lerp(-S.Z, t).normalized()
        P.arm(s, sx, wrist, -bend, hand_dir=fa, palm=palm, elbow=elb)
        c, h = P.grip(s, sx)
        S.place_db(DB[s], c, h)


S.run(solve, timing=[(1.0, 1), (0.5, None), (2.0, 0), (0.3, None)], prefix="reardelt")
