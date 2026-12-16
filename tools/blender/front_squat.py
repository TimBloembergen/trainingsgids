# Dumbbell front squat: two dumbbells resting on the front of the shoulders, elbows high and forward,
# squat deep with an upright back, heels down.
# Run: xvfb-run -a blender -b --python tools/blender/front_squat.py -- <out_dir> still 0 1 | anim
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene as S
from mathutils import Vector

S.setup(hl={"quads": 1.0, "glutes": 0.8}, lights_at=(0, 0.05, 0.8))
S.camera((-2.6, -1.75, 1.15), (0, -0.02, 0.8), lens=40)
DB = {s: S.dumbbell("db" + s) for s, _ in S.SIDES}


def solve(P, t):
    hipc = S.lerp((0, 0.03, 0.875), (0, 0.17, 0.45), t)
    a = 28 * t
    P.torso(hipc, S.rot_x(a + 8 * t), S.rot_x(a), S.rot_x(a - 6 * t), S.rot_x(a - 18 * t), S.rot_x(a - 26 * t))
    for s, sx in S.SIDES:
        out = math.radians(18)
        ankle = Vector((sx * 0.18, 0.04, 0.085))
        fwd = Vector((sx * math.sin(out), -math.cos(out), 0))
        ball = ankle + fwd * 0.15 + Vector((0, 0, -0.06))
        toe = ball + fwd * 0.075 + Vector((0, 0, -0.005))
        P.leg(s, ankle, fwd + Vector((sx * 0.15, 0, 0.3)), ball, toe)
    rot = P.W["chest"][0]
    up, fwd = rot @ S.Z, rot @ Vector((0, -1, 0))
    for s, sx in S.SIDES:
        side = rot @ Vector((sx, 0, 0))
        sh = P.tail("clav." + s)
        # the dumbbell lies on the front of the shoulder, pointing forward; the hand holds its handle
        hd = (fwd - up * 0.12).normalized()
        c = sh + fwd * 0.2 + up * 0.05 - side * 0.02
        S.place_db(DB[s], c, hd, up=up)
        wrist = c - up * 0.075
        P.arm(s, sx, wrist, fwd * 0.8 + side * 0.6 - up * 0.1, hand_dir=(up + side * 0.1).normalized(),
              palm=-side, curl=(85, 95))


S.run(solve, timing=[(0.4, None), (2.0, 1), (0.4, None), (1.0, 0)], prefix="frontsquat")
