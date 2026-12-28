"""Compare daily projections against cold replays and exercise 16 GNM bodies in one cell."""

from pathlib import Path
from time import perf_counter
from uuid import uuid4
from kinetiq.ferry.cell import Cell
from kinetiq.ferry.intent import encode, fingerprint
from kinetiq.ferry.ledger import Trial, exclusive
from kinetiq.crossing.trial import HOME, TRUST
from kinetiq.performer import Performer
from kinetiq.runtime import Runtime
from kinetiq.state import profile
from kinetiq.connect import glb
from tempfile import TemporaryDirectory
import numpy as np


def week(cuts):
    # Only pseudonymous grants, edition label and public activity readings.
    folder = HOME / ("restart" if cuts else "continuous")
    keys = [fingerprint(["body", i])[:32] for i in range(8)]
    trial = Trial.create(folder, TRUST, keys, dict(schema="week2", days=7), work=0)
    rep = 0
    tic = perf_counter()
    for day in range(1, 8):
        if day == 1 or day in cuts:
            if day > 1:
                cell.close()
                trial.close()
                trial = Trial(folder, TRUST)
            cell = Cell(HOME / "host/cohort", trial.world, keys)
            for event in trial.events():
                snapshot = cell.project(event["n"] * 1440, event["daily"])
                assert snapshot == event["native"]
                rep += 1440
        daily = [(not (day in (3, 4, 5) and i < 2), i, 14 + day) for i in range(8)]
        active = [k for k, row in zip(keys, daily) if row[0]]
        native = cell.project(day * 1440, daily)
        items = {a: dict(kind="decide", value="inspect") for a in active}
        sessions = {a: trial.session(a, ("decide",)) for a in active}
        approvals = {a: trial.permit(sessions[a], "decide", v, day) for a, v in items.items()}
        old = {
            a: trial.db.execute("SELECT count(*) FROM journal WHERE actor=?", (a,)).fetchone()[0]
            for a in active
        }
        trial.append(
            dict(n=day, daily=daily, native=native, actions=items, prior=old),
            approvals,
            {a: dict(count=old[a] + 1) for a in active},
            snapshot=[native, old],
        )
        for s in sessions.values():
            trial.revoke(s)
    cell.close()
    trial.close()
    trial = Trial(folder, TRUST, readonly=True)
    result = fingerprint(list(trial.events()))
    trial.close()
    return dict(digest=result, seconds=perf_counter() - tic, minutes=10080, replayed=rep)


def crowd():
    eng = Performer()
    bodies = [
        Runtime.create(profile(seed=90 + i, shoulders=(i % 4 - 2) * 0.28)).initialize(eng) for i in range(16)
    ]
    keys = [b.document["identity"][:32] for b in bodies]
    assert len(set(keys)) == 16
    costs = []
    with Cell(HOME / "host/cohort", uuid4().hex, keys) as cell:
        for tick in range(1, 61):
            tic = perf_counter()
            poses = [b.pose(40 * tick) for b in bodies]
            assert all(np.isfinite(p.angles).all() for p in poses)
            row = cell.project(tick, [(True, i * 2, tick * 0.2) for i in range(16)])
            costs.append((perf_counter() - tic) * 1000)
    meshes = [len(glb(b)) for b in bodies]
    for b in bodies:
        b.transition("destroy")
    return dict(p95_ms=float(np.percentile(costs, 95)), pose_count=960, native=row, glb_bytes=meshes)


if __name__ == "__main__":
    a, b = week([]), week([3, 5])
    assert a["digest"] == b["digest"]
    print(a, b)
    c = crowd()
    print(c)
    exclusive(HOME / "continuity.json", encode(dict(daily=a, restored=b, stress=c)))
