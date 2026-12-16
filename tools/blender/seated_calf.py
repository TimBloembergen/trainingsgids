# Seated calf raise on the end of the flat bench: feet flat at hip width, knees at ~90 degrees, a heavy dumbbell
# across the knees held with both hands; heels up as high as possible, hold, lower in 2 seconds.
# Run: xvfb-run -a blender -b --python tools/blender/seated_calf.py -- <out_dir> still 0 1 | anim
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene as S
from mathutils import Vector

S.setup(hl={"calves": 1.0}, lights_at=(0, -0.2, 0.5))
S.camera((-2.4, -1.4, 0.95), (0, -0.25, 0.42), lens=40)
S.flat_bench(-0.1, 1.1)
DB = S.dumbbell("db", size=1.15)
RAISE = 22
HIPC = Vector((0, 0.06, 0.53))


def solve(P, t):
    P.torso(HIPC, S.rot_x(12), S.rot_x(16), S.rot_x(18), S.rot_x(14), S.rot_x(10))
    lift = math.radians(RAISE) * t
    knees = {}
    for s, sx in S.SIDES:
        ball = Vector((sx * 0.13, -0.56, 0.025))
        toe = ball + Vector((0, -0.075, -0.005))
        rest = Vector((0, 0.145, 0.06))
        ang = math.atan2(rest.z, rest.y) + lift
        r = math.hypot(rest.y, rest.z)
        ankle = ball + Vector((0, r * math.cos(ang), r * math.sin(ang)))
        knees[s] = P.leg(s, ankle, Vector((sx * 0.05, -1, 0.6)), ball, toe,
                         foot_up=Vector((0, -math.sin(lift), math.cos(lift))))
    mid = (knees["L"] + knees["R"]) / 2
    c = mid + Vector((0, 0.02, 0.115))
    S.place_db(DB, c, S.X, up=Vector((0, -1, 0)))
    for s, sx in S.SIDES:
        side = Vector((sx, 0, 0))
        wrist = c + side * 0.1 + Vector((0, 0.08, 0.075))
        P.arm(s, sx, wrist, Vector((sx * 0.6, 0.3, -0.3)), hand_dir=Vector((-sx * 0.15, -0.6, -0.8)).normalized(),
              palm=Vector((0, 0.1, -1)).normalized(), curl=(40, 50))


S.run(solve, timing=[(1.0, 1), (1.0, None), (2.0, 0), (0.3, None)], prefix="seatedcalf")
