# Dumbbell sumo squat: wide stance, toes 30-45 degrees out, one heavy dumbbell hanging between the legs from the
# top bell with straight arms; straight down, knees out over the toes, upper body upright.
# Run: xvfb-run -a blender -b --python tools/blender/sumo_squat.py -- <out_dir> still 0 1 | anim
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene as S
from mathutils import Vector

S.setup(hl={"glutes": 1.0, "quads": 0.8}, lights_at=(0, 0.05, 0.8))
S.camera((-1.7, -2.5, 1.15), (0, 0, 0.75), lens=40)
DB = S.dumbbell("db", size=1.3)


def solve(P, t):
    hipc = S.lerp((0, 0.03, 0.85), (0, 0.1, 0.5), t)
    hipc = Vector(hipc)
    a = 14 * t
    P.torso(hipc, S.rot_x(a + 6 * t), S.rot_x(a), S.rot_x(a - 2 * t), S.rot_x(a - 8 * t), S.rot_x(a - 12 * t))
    for s, sx in S.SIDES:
        out = math.radians(38)
        ankle = Vector((sx * 0.36, 0.05, 0.085))
        fwd = Vector((sx * math.sin(out), -math.cos(out), 0))
        ball = ankle + fwd * 0.15 + Vector((0, 0, -0.06))
        toe = ball + fwd * 0.075 + Vector((0, 0, -0.005))
        P.leg(s, ankle, fwd + Vector((sx * 0.6, 0, 0.2)), ball, toe)
    rot = P.W["chest"][0]
    fwd = rot @ Vector((0, -1, 0))
    shs = {s: P.tail("clav." + s) for s, _ in S.SIDES}
    mid = (shs["L"] + shs["R"]) / 2
    reach = S.LEN["upperarm.L"] + S.LEN["forearm.L"] - 0.015
    for s, sx in S.SIDES:
        sh = shs[s]
        tgt = Vector((sx * 0.09, hipc.y - 0.27, 0))
        dz = math.sqrt(max(reach ** 2 - (sh.x - tgt.x) ** 2 - (sh.y - tgt.y) ** 2, 0.01))
        wrist = Vector((tgt.x, tgt.y, sh.z - dz))
        down = (wrist - sh).normalized()
        P.arm(s, sx, wrist, Vector((sx * 0.3, 1, 0)), hand_dir=Vector((-sx * 0.25, 0, -1)).normalized(),
              palm=Vector((-sx, 0, 0.1)).normalized(), curl=(80, 95))
        if s == "L":
            wz = wrist.z
    c = Vector((0, hipc.y - 0.27, wz - 0.17))
    S.place_db(DB, c, S.Z, up=Vector((0, -1, 0)))


S.run(solve, timing=[(0.4, None), (2.0, 1), (0.4, None), (1.0, 0)], prefix="sumo")
