# Heel touches: lying on the back, knees bent, feet flat a little wider than the hips; head and shoulders lifted,
# arms long beside the body just above the floor; bend sideways to tap the right heel, then the left heel.
# Run: xvfb-run -a blender -b --python tools/blender/heel_touch.py -- <out_dir> still 0 1 | anim
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene as S
from mathutils import Vector, Matrix

S.setup(hl={"abs": 1.0}, lights_at=(0, 0.1, 0.4))
S.camera((-2.2, -0.7, 1.55), (0, -0.05, 0.22), lens=38)
D = Vector((0, 1, 0))
F = Matrix((S.X, -S.Z, D)).transposed()
HIPC = Vector((0, 0.0, 0.105))
BEND = 16


def solve(P, t):
    r = lambda deg: S.rot_x(deg) @ F
    bend = Matrix.Rotation(math.radians(BEND * t), 3, "Z")       # t > 0: towards the right heel (-X)
    half = Matrix.Rotation(math.radians(BEND * t * 0.5), 3, "Z")
    P.torso(HIPC, r(0), half @ r(6), bend @ r(24), bend @ r(34), bend @ r(30))
    for s, sx in S.SIDES:
        ank = Vector((sx * 0.21, -0.3, 0.085))
        fwd = Vector((sx * 0.15, -1, 0)).normalized()
        ball = ank + fwd * 0.15 + Vector((0, 0, -0.06))
        P.leg(s, ank, Vector((sx * 0.15, -0.2, 1)), ball, ball + fwd * 0.075)
    for s, sx in S.SIDES:   # arms long beside the body, hands just above the floor, reaching for the heels
        sh = P.tail("clav." + s)
        reach = S.LEN["upperarm." + s] + S.LEN["forearm." + s] - 0.01
        d = Vector((sx * 0.3, -1, 0)).normalized()
        hz = 0.09
        rh = math.sqrt(max(reach ** 2 - (sh.z - hz) ** 2, 0.01))
        wrist = Vector((sh.x + d.x * rh, sh.y + d.y * rh, hz))
        side = Vector((sx, 0, 0))
        P.arm(s, sx, wrist, Vector((sx, 0, 0.6)), hand_dir=(wrist - sh).normalized(), palm=-side, curl=(15, 20))


S.run(solve, timing=[(0.6, 1), (0.2, None), (1.2, -1), (0.2, None), (0.6, 0)], prefix="heeltouch")
