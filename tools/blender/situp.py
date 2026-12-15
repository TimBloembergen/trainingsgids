# Decline sit-up on the bench: feet hooked under the roller, arms crossed on the chest, roll up and down.
# Run: xvfb-run -a blender -b --python tools/blender/situp.py -- <out_dir> still 0 1 | anim
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene as S
from mathutils import Vector, Matrix

S.setup(hl={"abs": 1.0}, lights_at=(0, 0.05, 0.6))
S.camera((-2.45, -1.0, 1.35), (0, 0.0, 0.64), lens=38)

DEC = math.radians(18)                                # backrest declines towards the head
D = Vector((0, math.cos(DEC), -math.sin(DEC)))        # along the pad, towards the head
N = Vector((0, math.sin(DEC), math.cos(DEC)))         # out of the pad
A = Vector((0, -0.25, 0.62))                          # top of the pad at its high (feet) end
PAD_LEN = 1.15
S.box("pad", (0.28, PAD_LEN, 0.07), A + D * (PAD_LEN / 2) - N * 0.035, rot=(-DEC, 0, 0), bevel=0.025)
ROLL = Vector((0, -0.69, 0.47))
S.tube((-0.21, ROLL.y, ROLL.z), (-0.035, ROLL.y, ROLL.z), 0.055, "pad", 24)
S.tube((0.035, ROLL.y, ROLL.z), (0.21, ROLL.y, ROLL.z), 0.055, "pad", 24)
S.tube((-0.035, ROLL.y, ROLL.z), (0.035, ROLL.y, ROLL.z), 0.018, "chrome")
S.tube((0, ROLL.y, 0.04), (0, ROLL.y, ROLL.z - 0.02), 0.025, "frame")
S.tube((0, -0.75, 0.04), (0, 0.85, 0.04), 0.03, "frame")
for y in (-0.75, 0.85):
    S.tube((-0.25, y, 0.03), (0.25, y, 0.03), 0.03, "frame")
S.tube((0, -0.15, 0.04), (0, -0.15, 0.55), 0.028, "frame")
S.tube((0, 0.72, 0.04), (0, 0.72, 0.25), 0.028, "frame")
S.tube((0, -0.69, 0.3), (0, -0.25, 0.5), 0.025, "frame")

F0 = Matrix((S.X, -N, D)).transposed()                 # rest axes -> lying on the pad
HIPC = A + D * 0.13 + N * 0.105


def crossed_arms(P):
    """Arms crossed on the chest, each hand on the opposite shoulder; the left arm on top."""
    rot = P.W["chest"][0]
    back = rot @ S.Y
    for s, sx, z, y in (("R", -1, 1.21, -0.125), ("L", 1, 1.26, -0.155)):
        wrist = P.chest_point((-sx * 0.1, y, z))
        hand_dir = rot @ Vector((-sx, 0.15, 0.35))
        pole = rot @ Vector((sx * 0.4, -0.3, -1))
        P.arm(s, sx, wrist, pole, hand_dir, palm=back, curl=(25, 30))


def solve(P, t):
    r = lambda deg: S.rot_x(deg) @ F0
    P.torso(HIPC, r(46 * t), r(8 + 62 * t), r(10 + 78 * t), r(22 + 80 * t), r(30 + 72 * t))
    for s, sx in S.SIDES:
        ankle = Vector((sx * 0.11, ROLL.y + 0.065, ROLL.z - 0.075))
        fwd = Vector((sx * 0.1, -0.75, -0.65)).normalized()
        ball = ankle + fwd * 0.155
        P.leg(s, ankle, Vector((sx * 0.15, -0.2, 1)), ball, ball + fwd * 0.07, foot_up=Vector((0, -0.65, 0.75)))
    crossed_arms(P)


S.run(solve, timing=[(1.2, 1), (0.3, None), (2.5, 0), (0.3, None)], prefix="situp")
