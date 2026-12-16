# One-arm dumbbell row: left knee and left hand on the flat bench, right foot on the floor, back flat;
# the right hand pulls the dumbbell up towards the hip and lowers it in 2 seconds.
# Run: xvfb-run -a blender -b --python tools/blender/one_arm_row.py -- <out_dir> still 0 1 | anim
import math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import scene as S
from mathutils import Vector

S.setup(hl={"lats": 1.0, "upperback": 0.7, "biceps": 0.4}, lights_at=(-0.1, -0.1, 0.8))
S.camera((-2.4, -1.5, 1.45), (-0.1, -0.1, 0.72), lens=40)
TOP = 0.44
S.flat_bench(-0.62, 0.78, top=TOP)
DB = S.dumbbell("db")
PITCH = 78                      # torso a little above horizontal (shoulders higher than the hips)
KNEE = Vector((0.0, 0.2, TOP + 0.05))


def solve(P, t):
    lt = S.LEN["thigh.L"]
    dy = 0.08
    hip_z = KNEE.z + math.sqrt(lt * lt - dy * dy) - 0.01
    hipc = Vector((-0.1, KNEE.y - dy, hip_z))
    twist = S.rot_z(-6 * t)      # the chest opens a little towards the rowing side at the top
    P.torso(hipc, S.rot_x(PITCH - 4), S.rot_x(PITCH), twist @ S.rot_x(PITCH + 2), S.rot_x(PITCH - 30),
            S.rot_x(PITCH - 40))
    # left leg: knee and shin on the bench, foot over the end
    ank = KNEE + Vector((0.01, S.LEN["shin.L"], 0.0))
    P.leg("L", ank, Vector((0, -1, -0.2)), ank + Vector((0, 0.14, -0.04)), ank + Vector((0, 0.21, -0.05)),
          foot_up=Vector((0, 0, 1)))
    # right leg: foot on the floor beside the bench, knee slightly bent
    ank = Vector((-0.4, KNEE.y - 0.05, 0.085))
    fwd = Vector((-0.15, -1, 0)).normalized()
    ball = ank + Vector((fwd.x, fwd.y, -0.38)).normalized() * 0.158
    P.leg("R", ank, Vector((-0.2, -1, 0.2)), ball, ball + fwd * 0.075)
    # left arm: straight, hand flat on the bench under the shoulder
    sh = P.tail("clav.L")
    wrist = Vector((sh.x + 0.02, sh.y - 0.02, TOP + 0.035))
    P.arm("L", 1, wrist, Vector((0.3, 1, 0)), hand_dir=Vector((0.1, -1, 0)), palm=Vector((0, 0, -1)), curl=(8, 8))
    # right arm: hangs straight down, then the elbow drives up and back, the dumbbell to the hip
    sh = P.tail("clav.R")
    reach = S.LEN["upperarm.R"] + S.LEN["forearm.R"] - 0.02
    bottom = sh + Vector((-0.02, -0.03, -1)).normalized() * reach
    top = Vector((sh.x - 0.12, sh.y + 0.25, sh.z - 0.07))
    wrist = bottom.lerp(top, t)
    P.arm("R", -1, wrist, Vector((-0.2, 1, 0.6)), hand_dir=Vector((0, 0.1 * t, -1)).normalized(),
          palm=Vector((1, 0, 0)))
    c, h = P.grip("R", -1)
    S.place_db(DB, c, h)


S.run(solve, timing=[(1.0, 1), (0.5, None), (2.0, 0), (0.4, None)], prefix="onearmrow")
