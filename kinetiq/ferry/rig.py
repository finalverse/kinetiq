"""Development calibration. GNM control landmarks, metres, east/up/south."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from uuid import uuid4

import numpy as np
from scipy.optimize import least_squares

from ..native import run
from ..performer import Performer
from ..runtime import Runtime
from ..state import profile
from ..connect import glb
from .intent import fingerprint

CAST = [17,21,63,42,31,25,72,74]


def fit(actor, side, height=1.06):
    clip = actor.clip
    b = clip.engine.body
    arm, elbow, palm = [b.joint_names.index(side+"_"+k) for k in ("arm", "elbow", "hand_middle_1")]
    sign = 1 if side == "left" else -1
    target = np.array([.34*sign, height, .24])

    def solve(x):
        angles = np.zeros((b.num_joints,3), "f4")
        angles[[arm,elbow]] = x.reshape(2,3)
        trans = b.joint_transforms_world(clip.joints,b.world_aligned_to_bone_aligned_rotations(angles),
                                         np.zeros(3,"f4"))
        return trans[palm,:3,3]-target

    result = least_squares(solve, [-.2,.01,-.2*sign,-.63,.01,.1*sign],
                           bounds=([-1,-1,-1,-1.65,-.85,-.65],[1,1,1,-.03,.85,.65]),
                           diff_step=.01, max_nfev=28)
    return dict(palm=(solve(result.x)+target).round(6).tolist(), angles=result.x.round(7).tolist(),
                error=float(np.linalg.norm(result.fun)))


def calibrate(binary, directory):
    engine = Performer()
    directory = Path(directory)
    directory.mkdir(exist_ok=True)
    bodies = []
    for i,seed in enumerate(CAST):
        actor = Runtime.create(profile(seed=seed, shoulders=(seed%3-1)*.57,
                                       legs=(i%4-1.5)*.28, palette=("jade","ember","cobalt")[i%3])).initialize(engine)
        grips = [fit(actor,s) for s in ("left","right")]
        unreachable = fit(actor,"left",2.6)
        if max(g["error"] for g in grips) > .05 or unreachable["error"] < .05:
            raise ValueError("Rig calibration failed")
        bodies.append(dict(form=actor.document["identity"], profile=actor.document["profile"],
                           span=round(actor.clip.metrics["shoulder_span_m"],6),
                           grips=grips, unreachable=round(unreachable["error"],6)))
        (directory/f"{i}.glb").write_bytes(glb(actor))
        actor.transition("destroy")
    binary = Path(binary).resolve()
    with TemporaryDirectory() as path:
        lamp = run([binary/"residence","portable",*[uuid4().hex for _ in range(3)],"1","1","1"],path)["design"]
        obj = (Path(path)/"lamps.obj").read_text()
        (directory/"lamp.obj").write_text(obj)
        lamp["mesh"] = fingerprint(obj)
        lamp["checks"] = [run([binary/"navigation"],path,[[x,14,*lamp["blockers"][0][2:]]]) for x in (-6,6)]
        if lamp["triangles"] != 24 or len(lamp["checks"]) != 2:
            raise ValueError("Candidate failed")
    return dict(bodies=bodies, lamp=lamp)


if __name__ == "__main__":
    import sys
    print(json.dumps(calibrate(*sys.argv[1:]),indent=2))
