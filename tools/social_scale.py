"""Private stress test using live body evaluation in one shared cell."""

import resource, subprocess
from kinetiq.social.vault import HOME
from time import perf_counter
from uuid import uuid4
from kinetiq.ferry.cell import Cell
from kinetiq.ferry.intent import encode, fingerprint
from kinetiq.ferry.ledger import Trial, exclusive
from kinetiq.performer import Performer
from kinetiq.runtime import Runtime
from kinetiq.state import profile
from kinetiq.connect import glb
from tempfile import TemporaryDirectory
import numpy as np


def crowd():
    eng = Performer()
    bodies = [
        Runtime.create(profile(seed=90 + i, shoulders=(i % 4 - 2) * 0.28)).initialize(eng) for i in range(32)
    ]
    keys = [b.document["identity"][:32] for b in bodies]
    assert len(set(keys)) == 32
    costs = []
    with Cell(HOME / "host/cohort", uuid4().hex, keys) as cell:
        for tick in range(1, 61):
            tic = perf_counter()
            poses = [b.pose(40 * tick) for b in bodies]
            assert all(np.isfinite(p.angles).all() for p in poses)
            row = cell.project(tick, [(True, i * 2, tick * 0.2) for i in range(32)])
            costs.append((perf_counter() - tic) * 1000)
    meshes = [len(glb(b)) for b in bodies]
    for b in bodies:
        b.transition("destroy")
    return dict(
        p95_ms=float(np.percentile(costs, 95)),
        pose_count=1920,
        p50_ms=float(np.median(costs)),
        total_ms=sum(costs),
        native=row,
        glb_bytes=meshes,
    )


if __name__ == "__main__":
    start = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    result = crowd()
    result.update(
        peak_before=start,
        peak_after=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
        cpu=subprocess.check_output(["sysctl", "-n", "machdep.cpu.brand_string"], text=True).strip(),
    )
    exclusive(HOME / "crowd.json", encode(result))
