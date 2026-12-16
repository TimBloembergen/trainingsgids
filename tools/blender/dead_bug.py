# Dead bug with one dumbbell: lying on the floor, the dumbbell held by both ends above the chest, knees above the
# hips at 90 degrees; the dumbbell goes back behind the head while one leg straightens to just above the floor,
# back to the start, then the other leg.
# Run: xvfb-run -a blender -b --python tools/blender/dead_bug.py -- <out_dir> still 0 1 | anim
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene as S
from mathutils import Vector, Matrix, Quaternion

S.setup(hl={"abs": 1.0}, lights_at=(0, 0.1, 0.4))
S.camera((-2.4, -1.0, 1.25), (0, 0.05, 0.35), lens=38)
DB = S.dumbbell("db", size=0.75)
D, NRM = Vector((0, 1, 0)), Vector((0, 0, 1))
F = Matrix((S.X, -NRM, D)).transposed()
HIPC = Vector((0, 0.0, 0.105))


def solve(P, t):
    u = abs(t)
    ext = "R" if t > 0 else "L"
    P.torso(HIPC, F, F @ S.rot_x(-2), F @ S.rot_x(-3), F @ S.rot_x(6), F @ S.rot_x(4))
    lt, ls = S.LEN["thigh.L"], S.LEN["shin.L"]
    for s, sx in S.SIDES:
        hip = P.child_head("thigh." + s, "pelvis")
        table = hip + Vector((sx * 0.03, -0.04, lt)) + Vector((0, -ls, 0))
        flat = hip + Vector((sx * 0.03, -(lt + ls) * 0.97, 0.13))
        k = u if s == ext else 0.0
        ank = table.lerp(flat, k)
        foot = Vector((0, -0.25 * k, 1)).normalized()
        ball = ank + foot * 0.15
        P.leg(s, ank, Vector((0, -0.4, 1)), ball, ball + foot * 0.075, foot_up=Vector((0, 1, 0.25 * k)).normalized())
    shs = {s: P.tail("clav." + s) for s, _ in S.SIDES}
    mid = (shs["L"] + shs["R"]) / 2
    reach = S.LEN["upperarm.L"] + S.LEN["forearm.L"] - 0.01
    d_up = (S.Z + D * 0.05).normalized()
    d_back = (D * 0.92 + S.Z * 0.38).normalized()
    d = Quaternion().slerp(d_up.rotation_difference(d_back), u) @ d_up
    c = mid + d * (reach + 0.075)
    S.place_db(DB, c, S.X, up=-d.cross(S.X))
    for s, sx in S.SIDES:
        side = Vector((sx, 0, 0))
        wrist = c + side * 0.15 - d * 0.07
        P.arm(s, sx, wrist, -D + side * 0.3, hand_dir=(d - side * 0.15).normalized(), palm=-side, curl=(25, 30))


S.run(solve, timing=[(0.3, None), (2.0, 1), (2.0, 0), (2.0, -1), (2.0, 0)], prefix="deadbug")
