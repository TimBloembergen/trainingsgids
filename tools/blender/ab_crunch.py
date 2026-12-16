# Crunch with a dumbbell: lying on the floor, knees bent and feet flat, a light dumbbell held against the chest;
# shoulders and upper back roll up, the lower back stays down; hold, roll back in 2 seconds.
# Run: xvfb-run -a blender -b --python tools/blender/ab_crunch.py -- <out_dir> still 0 1 | anim
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene as S
from mathutils import Vector, Matrix

S.setup(hl={"abs": 1.0}, lights_at=(0, 0.1, 0.4))
S.camera((-2.4, -0.6, 1.25), (0, 0.1, 0.3), lens=38)
DB = S.dumbbell("db", size=0.75)
D = Vector((0, 1, 0))
F = Matrix((S.X, -S.Z, D)).transposed()                # lying on the back, head towards +Y
HIPC = Vector((0, 0.0, 0.105))


def floor_legs(P, feet_y=-0.42, width=0.15):
    for s, sx in S.SIDES:
        ank = Vector((sx * width, feet_y, 0.085))
        fwd = Vector((sx * 0.1, -1, 0)).normalized()
        ball = ank + fwd * 0.15 + Vector((0, 0, -0.06))
        P.leg(s, ank, Vector((sx * 0.1, -0.3, 1)), ball, ball + fwd * 0.075)


def solve(P, t):
    r = lambda deg: S.rot_x(deg) @ F
    P.torso(HIPC, r(0), r(6 * t), r(4 + 26 * t), r(14 + 30 * t), r(10 + 26 * t))
    floor_legs(P)
    rot = P.W["chest"][0]
    toward_head, fwd = rot @ S.Z, rot @ Vector((0, -1, 0))
    c = P.chest_point((0, -0.18, 1.2))
    S.place_db(DB, c, rot @ S.X, up=fwd)
    for s, sx in S.SIDES:   # forearms crossed over the dumbbell, hands pressing it onto the chest
        side = rot @ Vector((sx, 0, 0))
        wrist = c + side * 0.1 + fwd * 0.085 + toward_head * (0.035 if s == "L" else -0.035)
        P.arm(s, sx, wrist, side - toward_head * 0.5, hand_dir=(-side * 0.9 + toward_head * 0.35 - fwd * 0.25).normalized(),
              palm=-fwd, curl=(35, 45))


S.run(solve, timing=[(1.0, 1), (1.0, None), (2.0, 0), (0.3, None)], prefix="crunch")
