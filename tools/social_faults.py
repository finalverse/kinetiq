"""Disposable process-death probes. Never repeat an uncertain request."""

import os, sys, subprocess
from pathlib import Path
from kinetiq.social.vault import HOME, TRUST, run, exclusive, encode, fingerprint, Trial
from kinetiq.social.session import blank, evening, ACTORS
from kinetiq.social.berth import create_journey, Journey
from kinetiq.social.observer import observe, consume
from kinetiq.ferry.world import scenario
from kinetiq.social import study


def inject(path, target, rig):
    def cut(label):
        if label == target.split(".")[-1]:
            os._exit(66)

    if "." in target:
        j = create_journey(path, dict(trip=dict(body=1)))
        if target.startswith("depart"):
            j.depart("Inlet", cut)
        else:
            j.move("accept", j.depart("Inlet"), cut)
    else:
        spec = dict(
            day=1,
            arm="H11" if target in ("request", "withdraw") else "U11",
            scope=3025,
            layout=scenario(3025, rig),
            shock=None,
        )
        run(path, spec, rig, blank(), hook=cut)


def restore(path, target, rig):
    if "." in target:
        j = Journey(path, TRUST)
        owner = j.state["owner"]
        ticket = j.state["pending"]
        assert bool(owner) != bool(ticket)
        if owner == "Pier":
            ticket = j.depart("Inlet")
        if ticket:
            j.move("accept", ticket)
            try:
                j.move("accept", ticket)
            except ValueError:
                pass
            else:
                raise AssertionError
        j.move("ack", j.state["ack"])
        assert j.desk.n == 3 and j.state["owner"] == "Inlet"
        j.close()
        j = Journey(path, TRUST, readonly=True)
        assert j.desk.n == 3 and j.state["owner"] == "Inlet"
        j.close()
        return dict(owner="Inlet")

    def reopen():
        t = Trial(path, TRUST, readonly=True)
        rows = list(t.events())
        steps = [e for row in rows if row["phase"] == "steps" for e in row["data"]]
        spec = t.spec["initial"]["spec"]
        match, _ = evening(spec, rig, blank(), lambda *_: ("unavailable", None, 0))
        for e in steps:
            for r in e["picks"].values():
                r["ms"] = 0
            assert {k: v for k, v in e.items() if k != "native"} == match[e["n"] - 1]
        count = lambda table: t.db.execute("SELECT count(*) FROM " + table).fetchone()[0]
        assert count("effects") == int(target in ("lost_ack", "settle", "memory"))
        assert count("journal") == 8 * int(target == "memory")
        assert len(list(path.glob("call-*"))) == {"request": 1, "withdraw": 2}.get(target, 0)
        assert not (path / "proof.json").exists()
        stream = observe(steps, dict.fromkeys(ACTORS, True))
        assert not observe(steps, {"A": True})
        snapshot = dict(
            head=t.head,
            seconds=len(steps),
            learned=count("journal"),
            paid=count("effects"),
            public=[consume(x) for x in stream],
        )
        t.close()
        return snapshot

    a = reopen()
    assert a == reopen()
    return a


if __name__ == "__main__":
    rig = study.read(HOME / "rig.json")
    if len(sys.argv) > 1:
        inject(Path(sys.argv[1]), sys.argv[2], rig)
    else:
        root = HOME / "faults"
        root.mkdir()
        states = {}
        for label in (
            "request",
            "proposal",
            "response",
            "amended",
            "ground",
            "regrip",
            "withdraw",
            "inside",
            "settle",
            "lost_ack",
            "memory",
            "depart.before_commit",
            "depart.after_commit",
            "accept.before_commit",
            "accept.after_commit",
        ):
            path = root / label
            child = subprocess.run([sys.executable, "-m", "tools.social_faults", str(path), label])
            assert child.returncode == 66, label
            states[label] = restore(path, label, rig)
            print(label, states[label].get("seconds"))
        exclusive(root / "proof.json", encode(states))
