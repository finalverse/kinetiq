"""Cut a fresh process at local boundaries. Isolate any dispatch with uncertain status."""

from pathlib import Path
import os, sys, subprocess
from kinetiq.forms.vault import HOME, TRUST, Trial, exclusive, encode, run
from kinetiq.forms.session import evening, blank
from kinetiq.forms.campaign import layout, study
from kinetiq.forms.contract import authorize
from kinetiq.forms.dressing import recover, change
from kinetiq.social import berth
from kinetiq.crossing.journey import Journey


def spec(rig, label):
    return dict(
        scope=6504,
        day=2,
        arm="C" if label in ("request", "dispatch") else "B",
        shock=None,
        layout=layout(6504, 2, rig),
    )


def cut(path, label, rig):
    def stop(kind):
        if kind == label.split(".")[-1]:
            os._exit(66)

    if "." in label:
        j = berth.create_journey(path, dict(trip=dict(body=1)))
        if label.startswith("depart"):
            j.depart("Inlet", stop)
        else:
            j.move("accept", j.depart("Inlet"), stop)
    elif label in ("stage", "activate", "suspend"):
        t = Trial.create(path, TRUST, ["F"], dict(task="lamp"), work=0)
        s = t.session("F")
        tx = authorize(recover(t, "F")[0], "echo", 1, 11, "owner")
        for phase, n in (("stage", 10), ("activate", 11), ("suspend", 12)):
            change(t, s, phase, n, None if phase == "suspend" else tx)
            stop(phase)
    else:

        class LocalStub:
            def choose(self, raw, prompt):
                return "unavailable", None

        run(path, spec(rig, label), rig, blank(), LocalStub(), hook=stop)


def verify(path, label, rig):
    if "." in label:
        j = Journey(path, berth.TRUST)
        ticket = j.state["pending"]
        assert bool(ticket) != bool(j.state["owner"])
        if j.state["owner"] == "Pier":
            ticket = j.depart("Inlet")
        if ticket:
            j.move("accept", ticket)
        j.move("ack", j.state["ack"])
        assert j.desk.n == 3 and j.state["owner"] == "Inlet"
        j.close()
        return dict(owner="Inlet")
    t = Trial(path, TRUST)
    if label in ("stage", "activate", "suspend"):
        c, tx, _ = recover(t, "F")
        if tx:
            change(t, t.session("F"), "activate", 11, tx)
        c, tx, _ = recover(t, "F")
        assert (
            not tx
            and c["kind"] == "echo"
            and t.n == 2 + int(label == "suspend")
            and t.spec["initial"] == dict(task="lamp")
        )
        t.close()
        return c
    frames = [e for row in t.events() if row["phase"] == "steps" for e in row["data"]]
    same, _ = evening(spec(rig, label), rig, blank(), lambda *_: ("unavailable", None, 0))
    for e in frames:
        assert {k: v for k, v in e.items() if k != "native"} == same[e["n"] - 1]
    effects, journals = [
        t.db.execute("SELECT COUNT(*) FROM " + name).fetchone()[0] for name in ("effects", "journal")
    ]
    assert effects == int(label in ("lost_ack", "settle", "memory")) and journals == 8 * int(
        label == "memory"
    )
    unknown = len(list(path.glob("call-*")))
    assert unknown == int(label in ("request", "dispatch")) and not (path / "proof.json").exists()
    t.close()
    again = Trial(path, TRUST, readonly=True)
    assert t.head == again.head
    again.close()
    return dict(seconds=len(frames), isolated=unknown, paid=effects, learned=journals)


if __name__ == "__main__":
    rig = study.read(HOME / "rig.json")
    if len(sys.argv) > 1:
        cut(Path(sys.argv[1]), sys.argv[2], rig)
    else:
        root = HOME / "recovery"
        root.mkdir()
        states = {}
        for label in "proposal response ground amended regrip resume inside lost_ack settle memory request dispatch stage activate suspend depart.before_commit depart.after_commit accept.before_commit accept.after_commit".split():
            path = root / label
            assert (
                subprocess.run([sys.executable, "-m", "tools.forms_recovery", str(path), label]).returncode
                == 66
            ), label
            states[label] = verify(path, label, rig)
            print(label, flush=True)
        exclusive(root / "proof.json", encode(states))
