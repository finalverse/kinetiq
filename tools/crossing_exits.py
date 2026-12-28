"""Real process-death injection in new private trials only."""

import os
import subprocess
import sys
from kinetiq.crossing.trial import HOME, TRUST, Trial, scenario, inputs, run, exclusive, encode
from kinetiq.crossing.journey import Journey
from kinetiq.crossing.verify import inspect, require


def experiment(op, point, child):
    path = HOME / "faults" / (op + "-" + point)
    rig = inputs()[0]["rig"]
    cfg = dict(seq=701, layout=scenario(701, rig), shock=None, arm="U0")

    def hook(name):
        if name == point:
            os._exit(72)

    if child:
        if op == "lamp":
            run(path, cfg, rig, HOME / "host/cohort", hook=hook)
        else:
            j = Journey.create(path)
            if op == "depart":
                j.depart("Inlet", hook)
            else:
                j.move("accept", j.depart("Inlet"), hook)
        raise AssertionError("Hook not reached")
    require(not path.exists(), "Occupied")
    r = subprocess.run([sys.executable, "-m", "tools.crossing_exits", op, point], timeout=60)
    require(r.returncode == 72, "Exit mismatch")
    reports = []
    for _ in range(2):
        if op == "lamp":
            Trial(path, TRUST).close()
            n, paid = inspect(path, cfg, rig, partial=True)
            require(bool(paid) == (point == "settled_unacknowledged"), "Stock discrepancy")
            reports.append([n, paid])
        else:
            j = Journey(path)
            owner = j.state["owner"]
            require(
                owner
                == {("depart", "before_commit"): "Pier", ("accept", "after_commit"): "Inlet"}.get(
                    (op, point)
                ),
                "Owner",
            )
            reports.append([owner, bool(j.state["pending"]), bool(j.state["ack"])])
            j.close()
    require(reports[0] == reports[1], "Restore drift")
    return reports


if __name__ == "__main__":
    if len(sys.argv) > 1:
        experiment(*sys.argv[1:], True)
    else:
        tests = [
            ("lamp", p)
            for p in "before_reservation after_reservation during_carry after_install before_ack settled_unacknowledged".split()
        ]
        tests += [(op, p) for op in ("depart", "accept") for p in ("before_commit", "after_commit")]
        report = {op + "-" + p: experiment(op, p, False) for op, p in tests}
        exclusive(HOME / "exits.json", encode(report))
        print(report)
