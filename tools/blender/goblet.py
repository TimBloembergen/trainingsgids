# Goblet squat: one dumbbell held upright against the chest, hands cupped under the top bell, squat deep.
# Run: xvfb-run -a blender -b --python tools/blender/goblet.py -- <out_dir> still 0 1 | anim
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene as S
from mathutils import Vector

S.setup(hl={"quads": 1.0, "glutes": 0.85}, lights_at=(0, 0.05, 0.75))
S.camera((-2.6, -1.75, 1.1), (0, -0.02, 0.74), lens=40)
DB = S.dumbbell("db", size=1.15)


def goblet_hold(P, centre_rest=(0, -0.185, 1.13)):
    """Dumbbell upright in front of the chest (carried with the chest), palms cupped under the top bell."""
    rot = P.W["chest"][0]
    c = P.chest_point(centre_rest)
    up = rot @ S.Z
    fwd = rot @ Vector((0, -1, 0))
    S.place_db(DB, c, up, up=fwd)
    for s, sx in S.SIDES:
        side = rot @ Vector((sx, 0, 0))
        palm_pt = c + up * 0.06 + side * 0.012 - fwd * 0.01
        palm = (up * 0.95 - side * 0.3).normalized()                 # up and towards the handle
        hand_dir = (fwd * 0.85 + up * 0.12 - side * 0.3).normalized()
        wrist = palm_pt - hand_dir * 0.05 - palm * 0.025
        pole = rot @ Vector((sx * 0.45, 0.15, -1))                     # elbows down and a little out
        P.arm(s, sx, wrist, pole, hand_dir, palm, fore_palm=-side + fwd * 0.3, curl=(60, 70))


def solve(P, t):
    hipc = S.lerp((0, 0.03, 0.875), (0, 0.21, 0.43), t)
    a = 36 * t
    P.torso(hipc, S.rot_x(a + 6 * t), S.rot_x(a), S.rot_x(a - 4 * t), S.rot_x(a - 18 * t), S.rot_x(a - 30 * t))
    for s, sx in S.SIDES:
        out = math.radians(18)
        ankle = Vector((sx * 0.19, 0.04, 0.085))
        fwd = Vector((sx * math.sin(out), -math.cos(out), 0))
        ball = ankle + fwd * 0.15 + Vector((0, 0, -0.06))
        toe = ball + fwd * 0.075 + Vector((0, 0, -0.005))
        P.leg(s, ankle, fwd + Vector((sx * 0.15, 0, 0.3)), ball, toe)
    goblet_hold(P)


S.run(solve, timing=[(0.4, None), (2.0, 1), (0.4, None), (1.0, 0)], prefix="goblet")
