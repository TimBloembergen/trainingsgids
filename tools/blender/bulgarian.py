# Bulgarian split squat: rear foot laces-down on a flat bench, a dumbbell in each hand, straight down and up.
# Run: xvfb-run -a blender -b --python tools/blender/bulgarian.py -- <out_dir> still 0 1 | anim
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene as S
from mathutils import Vector

S.setup(hl={"quads": 1.0, "glutes": 0.85}, lights_at=(0, 0.25, 0.7))
S.camera((-2.85, -1.45, 1.15), (0, 0.18, 0.7), lens=40)
DB = {s: S.dumbbell("db" + s) for s, _ in S.SIDES}

# flat bench behind him, seat end towards him; pad top at 0.44 m
PAD_TOP, PAD_FRONT = 0.44, 0.47
S.box("pad", (0.28, 1.2, 0.07), (0, PAD_FRONT + 0.6, PAD_TOP - 0.035), bevel=0.025)
S.tube((0, PAD_FRONT + 0.05, 0.04), (0, PAD_FRONT + 1.15, 0.04), 0.03, "frame")
for y in (PAD_FRONT + 0.05, PAD_FRONT + 1.15):
    S.tube((-0.25, y, 0.03), (0.25, y, 0.03), 0.03, "frame")
for y in (PAD_FRONT + 0.2, PAD_FRONT + 1.0):
    S.tube((0, y, 0.04), (0, y, PAD_TOP - 0.07), 0.028, "frame")

FRONT, REAR = "R", "L"   # right foot forward (nearest the camera), left foot on the bench


def solve(P, t):
    hipc = S.lerp((0, 0.13, 0.81), (0, 0.17, 0.47), t)
    a = 8 + 10 * t
    P.torso(hipc, S.rot_x(a - 6 - 8 * t), S.rot_x(a), S.rot_x(a), S.rot_x(a - 6), S.rot_x(a - 10))
    # front leg: foot flat, knee over the toes
    ankle = Vector((-0.12, -0.18, 0.085))
    ball = ankle + Vector((-0.01, -0.145, -0.06))
    P.leg(FRONT, ankle, Vector((-0.05, -1, 0.2)), ball, ball + Vector((0, -0.075, -0.005)))
    # rear leg: top of the foot on the pad, toes pointing back
    ankle = Vector((0.11, PAD_FRONT + 0.08, PAD_TOP + 0.065))
    ball = ankle + Vector((0.01, 0.155, -0.03))
    P.leg(REAR, ankle, Vector((0, -0.25, -1)), ball, ball + Vector((0, 0.07, -0.015)),
          foot_up=Vector((0, 0.3, -1)))
    for s, sx in S.SIDES:
        sh = P.tail("clav." + s)
        wrist = Vector((sx * 0.25, sh.y + 0.01, sh.z - 0.54))
        P.hang_arm(s, sx, wrist, palm=Vector((-sx, 0, 0)), db=DB[s])


S.run(solve, timing=[(0.4, None), (2.0, 1), (0.3, None), (1.0, 0)], prefix="bulgarian")
