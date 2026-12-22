"""Exact part-box weapon clearance (rig_diag circumscribes blocks and over-reports): samples, frames, clearance."""
import sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, r15_body as B, grip_table
PRIMS = B.primitives_world(B.fk({}))
def frame(b, e):
    b = np.array(b, float); b /= np.linalg.norm(b); e = np.array(e, float); e = e - (e @ b) * b; e /= np.linalg.norm(e)
    return np.column_stack((e, b, np.cross(e, b)))
def samples(w, gid, g, R):
    grip = grip_table.GRIPS[(w, gid)]; root = np.array(g, float) - R @ np.array(grip["g"])
    out = []
    for part in grip_table.parse_models()[w]["parts"]:
        sx, sy, sz = part["size"]; o = np.array(part["offset"])
        rad = sx / 2 if part["shape"] == "Ball" else 0.0
        xs = [0.0] if rad else np.linspace(-sx / 2, sx / 2, 5); zs = [0.0] if rad else np.linspace(-sz / 2, sz / 2, 3)
        for y in np.linspace(-sy / 2, sy / 2, max(2, int(sy / 0.2))):
            for x in xs:
                for z in zs:
                    out.append((root + R @ (o + np.array((x, y, z))), rad, part["name"]))
    return out
def clear(w, gid, g, R, prims=PRIMS, skip=("RightHand", "RightForearm", "LeftHand", "LeftForearm")):
    best = (9, "", None, "")
    for p, rad, name in samples(w, gid, g, R):
        c = B.clearance([p], [rad], prims, skip=skip)
        if c[0] < best[0]: best = (c[0], name, p.round(2), c[2])
    return best
