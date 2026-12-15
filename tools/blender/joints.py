# rest-pose joint positions for GEO-body_male_realistic (metres, faces -Y, +X = his left)
J = {
    "root": (0, 0.0, 0.95),
    "spine": (0, 0.035, 1.08),
    "chest": (0, 0.04, 1.25),
    "neck": (0, 0.01, 1.43),
    "head": (0, -0.01, 1.52),
    "headtop": (0, -0.03, 1.69),
    "clav.L": (0.03, -0.01, 1.42),
    "sh.L": (0.175, 0.015, 1.375),
    "elb.L": (0.29, 0.03, 1.08),
    "wr.L": (0.37, -0.03, 0.865),
    "fing.L": (0.42, -0.08, 0.71),
    "hip.L": (0.095, 0.0, 0.89),
    "knee.L": (0.125, 0.0, 0.48),
    "ank.L": (0.17, 0.045, 0.085),
    "ball.L": (0.19, -0.1, 0.025),
    "toe.L": (0.2, -0.175, 0.02),
}
for k in list(J):
    if k.endswith(".L"):
        x, y, z = J[k]
        J[k[:-2] + ".R"] = (-x, y, z)
