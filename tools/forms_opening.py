"""Check the original incident from owner-verified trajectories. Never rerun a treatment."""

from math import dist
from pathlib import Path
from kinetiq.social import study
from kinetiq.crossing.engine import swept
from kinetiq.forms.planner import vacate


def diagnose(path):
    cases = []
    for seq in (49, 53, 60, 64):
        f = study.read(path / f"{seq}.json")["frames"]
        pos = lambda n, a: f[n - 1]["frame"]["people"][a][0]
        load = f[17]["frame"]["light"]["pos"]
        origin = pos(18, "E")
        assert pos(27, "D") == origin == pos(27, "E")
        assert round(dist(pos(16, "D"), pos(18, "D")), 3) == 2.694
        assert round(dist(pos(26, "D"), pos(26, "E")), 5) == 0.16457
        candidate = vacate(origin, load, 0, 1.244)
        cases.append(
            dict(
                seq=seq,
                overlap=27,
                blocked=28,
                drift=2.694,
                departure=candidate,
                margin=swept(origin, candidate, load, load) - 0.87,
            )
        )
    return cases


if __name__ == "__main__":
    print(diagnose(Path("dist/phase9/old8")))
