# Standing calf raise with a dumbbell in each hand: the heels lift, the body rises over the balls of the feet.
# Run: xvfb-run -a blender -b --python tools/blender/calf.py -- <out_dir> still 0 1 | anim
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene as S
from mathutils import Vector

HL = {"calves": 1.0}
if os.environ.get("HL"):   # e.g. HL=quads,hams to check a mask
    HL = {k: 1.0 for k in os.environ["HL"].split(",")}
S.setup(hl=HL, lights_at=(0, 0.0, 0.9))
S.camera((-2.75, 1.1, 1.05), (0, 0.0, 0.86), lens=40)
DB = {s: S.dumbbell("db" + s) for s, _ in S.SIDES}

RAISE = 34   # degrees the foot tilts about the ball of the foot at the top


def solve(P, t):
    lift = math.radians(RAISE) * t
    feet = {}
    for s, sx in S.SIDES:
        ball = Vector((sx * 0.15, -0.1, 0.025))
        toe = ball + Vector((sx * 0.005, -0.075, -0.005))
        rest = Vector((sx * 0.01, 0.145, 0.06))          # ball -> ankle in the rest pose
        ang = math.atan2(rest.z, rest.y) + lift
        r = math.hypot(rest.y, rest.z)
        ankle = ball + Vector((rest.x, r * math.cos(ang), r * math.sin(ang)))
        feet[s] = (ankle, ball, toe)
    rise = feet["L"][0].z - 0.085
    hipc = Vector((0, 0.02, 0.885 + rise))
    lean = S.rot_x(2 * t)
    P.torso(hipc, lean)
    for s, sx in S.SIDES:
        ankle, ball, toe = feet[s]
        P.leg(s, ankle, Vector((0, -1, 0)), ball, toe, foot_up=Vector((0, -math.sin(lift), math.cos(lift))))
        sh = P.tail("clav." + s)
        wrist = Vector((sx * 0.26, sh.y + 0.0, sh.z - 0.54))
        P.hang_arm(s, sx, wrist, palm=Vector((-sx, 0, 0)), db=DB[s])


S.run(solve, timing=[(1.0, 1), (1.5, None), (2.0, 0), (0.3, None)], prefix="calf")
