"""Interventions and destructive crash tests on isolated synthetic worlds only."""

import argparse
from copy import deepcopy
import os
from pathlib import Path
import subprocess
import sys

from kinetiq.ferry.intent import encode
from kinetiq.ferry.ledger import Trial, exclusive
from kinetiq.ferry.run import run_world, load, specification, study, verify, replay_choice
from kinetiq.ferry.world import World, scenario
from tools.verify_ferry import PLAN, ANCHORS, require

STOPS = (
    "before_reservation",
    "after_reservation",
    "during_carry",
    "after_install",
    "before_ack",
    "settled_unacknowledged",
)


def trace(root, p, d, seq):
    row = study.freeze(p)["runs"][seq - 1]
    spec = specification(row, p, d)
    path = root / "primary" / str(seq)
    verify(path, ANCHORS, spec, d["rig"])
    t = Trial(path, ANCHORS, readonly=True)
    events = list(t.events())
    t.close()
    w = World(spec["layout"], d["rig"], spec["shock"])
    for e in events:
        obs = w.begin(e["n"])
        choices = {a: replay_choice(obs[a], r, spec["policy"]) for a, r in e["decisions"].items()}
        yield w, obs, {a: o for a, o in choices.items() if o}
        w.step({a: o for a, o in choices.items() if o})


def intervene(root, p, d):
    c = study.read(root / "verified/census.json")["worlds"]
    result = {}
    for label, policy in (("first", "utility"), ("first_live", "local_ai")):
        seq = next(r["seq"] for r in c if r["policy"] == policy and r["reservations"])
        for w, _, choices in trace(root, p, d, seq):
            if w.light["status"] == "carry" and w.light["age"] == 2:
                a = w.light["crew"][0]
                kept = deepcopy(w).step(choices)
                abort = deepcopy(w).step(choices, revoked=[a])
                require(
                    not abort["contact"]
                    and not abort["light"]["crew"]
                    and abort["light"]["pos"] == w.light["pos"]
                    and not abort["light"]["paid"]
                    and kept["light"]["pos"] != w.light["pos"],
                    "Ghost",
                )
                result[label] = dict(seq=seq, tick=w.t, actor=a, kept=kept["light"], withdrawn=abort["light"])
                break
    w, obs, choices = next(trace(root, p, d, result["first_live"]["seq"]))
    a = next(iter(choices))
    old = choices[a]
    other = next(o for o in obs[a].options if o.action == "go" and o.target != old.target)
    base, changed = deepcopy(w), deepcopy(w)
    base.step(choices)
    changed.step({**choices, a: other})
    downstream = []
    for n in range(2, 12):
        downstream.append([base.people[a]["pos"], changed.people[a]["pos"]])
        for branch in (base, changed):
            branch.begin(n)
            branch.step({})
    require(downstream[0][0] != downstream[0][1], "Identical intervention")
    result["override"] = dict(actor=a, from_choice=old.public(), to=other.public(), positions=downstream)
    return result


def fixture(rig):
    # Scripted fixture. No decision or work here is model evidence.
    w = World(scenario(11, rig), rig)
    log = []
    for n in range(1, 121):
        observations = w.begin(n)
        volunteers = {1: "FG", 76: "CD"}.get(n, "")
        choices = {
            a: next(o for o in observations[a].options if o.action == "offer" and o.target == "east")
            for a in volunteers
        }
        if n == 36:
            choices = {
                a: next(o for o in observations[a].options if o.action == "go" and o.target == "east")
                for a in "FG"
            }
        f = w.step(choices, revoked=["F"] if n == 14 else [])
        if f["notes"]:
            log.append([n, f["notes"], f["light"]["pos"]])
    require(w.light["owners"] == ["C", "D"] and w.light["paid"] == 1, "Handoff")
    return log


def mobility(rig):
    layout = scenario(11, rig)
    w = World(layout, rig)
    pair = [a for a, p in w.people.items() if p["body"] in (1, 2)]
    for n in range(1, 25):
        observations = w.begin(n)
        if w.light["status"] == "carry":
            a = pair[0]
            good = deepcopy(w).step({}, change=(a, 3))
            bad = deepcopy(w).step({}, change=(a, 0))
            require(
                good["contact"]
                and not bad["contact"]
                and not bad["light"]["paid"]
                and bad["light"]["status"] == "stock"
                and bad["people"][a][0] == w.people[a]["pos"],
                "Body",
            )
            return dict(actor=a, at=n, allowed=good["notes"], blocked=bad["notes"])
        w.step(
            {
                a: next(o for o in observations[a].options if o.action == "offer" and o.target == "west")
                for a in pair
            }
            if n == 1
            else {}
        )
    raise ValueError("No lift")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("dist/phase6"))
    parser.add_argument("--stop", choices=STOPS)
    args = parser.parse_args()
    p, d = load(PLAN)
    rig = d["rig"]
    spec = dict(layout=scenario(11, rig), policy="utility", shock=None, design="development")
    root = args.root
    if args.stop:

        def crash(stage):
            if args.stop == stage:
                os._exit(72)

        run_world(root / "failures" / args.stop, ANCHORS, spec, rig, root / "host/cohort", None, hook=crash)
        raise ValueError("Missed crash")
    output = dict(interventions=intervene(root, p, d), handoff=fixture(rig), forms=mobility(rig), recovery={})
    (root / "failures").mkdir(mode=0o700)
    for stage in STOPS:
        path = root / "failures" / stage
        cmd = [sys.executable, "-m", "tools.ferry_diagnostics", "--root", str(root), "--stop", stage]
        require(subprocess.run(cmd).returncode == 72, "Missed termination")
        reads = []
        for _ in range(2):
            t = Trial(path, ANCHORS)
            t.close()  # Reconcile any hot journal before read-only replay
            n, w = verify(path, ANCHORS, spec, rig, complete=False)
            reads.append([n, w.light["status"], w.light["paid"]])
        require(reads[0] == reads[1] and reads[0][-1] == int(stage == STOPS[-1]), "Bad recovery")
        output["recovery"][stage] = reads
    exclusive(root / "diagnostics.json", encode(output))


if __name__ == "__main__":
    main()
