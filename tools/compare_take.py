"""Check bidirectional nearest distances after skinning and UV seam splits."""
import argparse
import json
from pathlib import Path

import numpy as np
from scipy.spatial import cKDTree

from kinetiq.runtime import Runtime
from kinetiq.performer import Performer
from kinetiq.wardrobe import surface


def compare(project, folder):
    runtime = Runtime.restore(project).initialize(Performer())
    report = json.loads((folder/"evaluation.json").read_text())
    clip = runtime.clip
    b = clip.engine.body
    bind = surface(clip,runtime.document["garment"])
    for n, weights in report["samples"].items():
        frame = int(n)
        pose = runtime.pose(min(runtime.duration,frame*1000/30))
        angles = b.world_aligned_to_bone_aligned_rotations(pose.angles)
        blend = (pose.face @ runtime.basis @ b.expression_basis.reshape(b.expression_dim,-1)).reshape(-1,3)
        expected = b.vertex_positions_world(bind+blend, clip.joints, angles, np.zeros(3,"f4"))
        actual = np.load(folder/f"{n}.npy",allow_pickle=False)
        distances = np.r_[cKDTree(actual).query(expected)[0],cKDTree(expected).query(actual)[0]]
        yield dict(frame=frame, max_mm=1000*float(distances.max()),
                   rms_mm=1000*float(np.sqrt(np.mean(distances**2))),
                   expression_delta=float(np.max(np.abs(pose.face-weights))))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("project",type=Path)
    parser.add_argument("folder",type=Path)
    options = parser.parse_args()
    errors = list(compare(options.project,options.folder))
    print(json.dumps(errors,indent=2))
    assert len(errors)>=5 and all(x["max_mm"]<.25 and x["expression_delta"]<1e-4 for x in errors)
