"""Cross-check Chrome's exported display OBJ against a re-evaluated project."""
from pathlib import Path
import json
import sys

import numpy as np

from kinetiq import Mesh, compose, quality


def check(directory):
    project = json.loads((directory / "project.json").read_text("utf8"))
    source = compose(project)
    vertices, faces = [], []
    with (directory / "display.obj").open(encoding="utf8") as obj:
        for line in obj:
            if line.startswith("v "):
                vertices.append([float(n) for n in line.split()[1:]])
            elif line.startswith("f "):
                faces.append([int(n)-1 for n in line.split()[1:]])
    report = quality(Mesh(np.array(vertices), np.array(faces)), source)
    if report["max_m"] > .00002:
        raise ValueError("Initial display preset exceeds 20 micrometres of vertex error")
    return report


if __name__ == "__main__":
    print(json.dumps(check(Path(sys.argv[1])), allow_nan=False))
