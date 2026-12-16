# Bicycle crunch: lying on the back, hands lightly behind the head, shoulders off the floor; the right elbow turns
# towards the left knee while the right leg stretches out just above the floor, then the other side.
# Run: xvfb-run -a blender -b --python tools/blender/bicycle_crunch.py -- <out_dir> still 0 1 | anim
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene as S
from mathutils import Vector, Matrix

S.setup(hl={"abs": 1.0}, lights_at=(0, 0.1, 0.4))
S.camera((-2.3, -1.4, 1.35), (0, 0.0, 0.3), lens=38)
D = Vector((0, 1, 0))
F = Matrix((S.X, -S.Z, D)).transposed()
HIPC = Vector((0, 0.0, 0.105))
TWIST = 28


def hands_behind_head(P):
    rot, h = P.W["head"]
    at = lambda p: h + rot @ (Vector(p) - Vector(S.J["head"]))
    for s, sx in S.SIDES:
        X = rot @ Vector((sx, 0, 0))
        up, back = rot @ S.Z, rot @ S.Y
        wrist = at((sx * 0.11, 0.05, 1.56))
        P.arm(s, sx, wrist, X + back * 0.3, hand_dir=(up * 0.75 + back * 0.6).normalized(), palm=-X, curl=(20, 25))


def solve(P, t):
    s_ = 2 * t - 1                     # -1: left knee in, right leg long; +1: the other way round
    r = lambda deg: S.rot_x(deg) @ F
    tw = Matrix.Rotation(math.radians(TWIST * s_), 3, D)
    P.torso(HIPC, r(0), r(8), tw @ r(28), tw @ r(40), tw @ r(34))
    lt = S.LEN["thigh.L"]
    for s, sx in S.SIDES:
        hip = P.child_head("thigh." + s, "pelvis")
        b = math.radians(18)
        thigh = S.Z * math.cos(b) + D * math.sin(b)
        shin = -D * math.cos(b) + S.Z * math.sin(b)
        tucked = hip + Vector((sx * 0.08, 0, 0)) + thigh * lt + shin * S.LEN["shin." + s]
        long = hip + Vector((sx * 0.1, -(lt + S.LEN["shin." + s]) * 0.97, 0.16))
        e = (1 + s_) / 2 if s == "L" else (1 - s_) / 2      # how far this leg is stretched
        ank = tucked.lerp(long, e)
        foot = (thigh * (1 - e) + S.Z * e * 0.8 - D * e * 0.4).normalized()
        ball = ank + foot * 0.15
        P.leg(s, ank, Vector((0, -0.3, 1)), ball, ball + foot * 0.075, foot_up=Vector((0, 1, 0.3)).normalized())
    hands_behind_head(P)


S.run(solve, timing=[(1.0, 1), (0.3, None), (1.0, 0), (0.3, None)], prefix="bicycle")
