"""Process cuts in separate deterministic development copies, never in the cohort."""

import argparse
import json
import os
from pathlib import Path
import tempfile
import subprocess
import sys
from kinetiq.ferry.ledger import Trial
from kinetiq.ferry.intent import fingerprint
from kinetiq.forms.vault import run
from kinetiq.forms.audit import inspect
from kinetiq.forms.session import blank, evening
from kinetiq.forms.contract import activate, authorize, binding
from kinetiq.crossing.verify import require
from kinetiq.reach import execute, scenario, Station, capability

CUTS = ("proposal", "response", "ground", "regrip", "resume", "inside", "lost_ack", "memory")


def run_development(args, rig, spec, base, label):
    def hook(site):
        if label == site:
            os._exit(71)

    run(
        base / label,
        spec,
        rig,
        blank(),
        hook=hook,
        anchors=base / "trust",
        binary=args.host,
        executor=execute,
    )


def continue_trial(path, trust, template, lessons, label):
    # No externally supplied recovery packet is accepted. Template is regenerated
    # by the same local deterministic development workload. No rerun of AI calls.
    trial = Trial(path, trust)
    try:
        events = list(trial.events())
        require(events == template[: len(events)], "Unexpected durable prefix")
        start = trial.n
        paid = trial.db.execute("SELECT COUNT(*) FROM effects").fetchone()[0]
        require(paid == int(label in ("lost_ack", "memory")), "Wrong stock at cut")
        sessions = {a: trial.session(a) for a in trial.actors}
        for event in template[start:]:
            auth = {
                a: trial.permit(sessions[a], item["kind"], item, event["n"])
                for a, item in event["actions"].items()
            }
            trial.append(event, auth, lessons if event["phase"] == "memory" else {})
        trial.verify()
        require(list(trial.events()) == template, "Changed suffix")
        require(trial.db.execute("SELECT COUNT(*) FROM effects").fetchone()[0] == 1, "Stock drift")
        return dict(events_at_cut=start, stock_at_cut=paid, total=trial.n)
    finally:
        trial.close()


def diagnostics(rig, spec):
    approved, _ = execute(spec, rig, blank())
    proposal = next(e["terms"] for e in approved if e["terms"])
    t = proposal["by"] - 1
    keeper = proposal["proposer"]

    def withdraw(w, a, data, key):
        return "leave" if a == keeper and w.t == t else key

    alternate, _ = evening(spec, rig, blank(), intervene=withdraw, station=Station(spec, rig))
    require(
        alternate[: t - 1] == approved[: t - 1]
        and not alternate[t - 1]["terms"]
        and not alternate[t - 1]["frame"]["after"]
        and not alternate[t - 1]["frame"]["contact"],
        "Failed withdrawal",
    )
    owner = binding("development", keeper)
    grant = authorize(owner, "echo", 1, t, "owner")
    try:
        activate(owner, grant, t, holding=True)
    except ValueError:
        pass
    else:
        raise RuntimeError("Loaded switch")
    # After withdrawal, a freshly issued grant may change form. Retain the same person.
    fresh = authorize(owner, "echo", 1, t + 1, "owner")
    new = activate(owner, fresh, t + 1, holding=False)
    require(
        new["stable_key"] == owner["stable_key"]
        and new["greeting"] == owner["greeting"]
        and not capability(rig, 0, 1, kind=new["kind"])["ok"],
        "Role leakage",
    )
    body = spec["layout"]["trips"][proposal["incoming"]]["body"]
    seat = 1 - proposal["next"].index(proposal["incoming"])
    results = [
        capability(rig, i, seat, free=free, target=(0.346, 1.06, 0.24))
        for i, free in ((body, True), (4, True), (body, False))
    ]
    require([r["reason"] for r in results] == [None, "reach", "hand"], "Changed reach")
    return dict(gates=results, withdrawal=t, identity_preserved=True, loaded_change_refused=True)


def main(args):
    rig = json.loads(args.rig.read_bytes())
    spec = scenario(91119, "near", "predictive", rig)
    if args.child:
        run_development(args, rig, spec, args.directory, args.child)
        raise RuntimeError("Missed process cut")
    receipts = {}
    with tempfile.TemporaryDirectory() as root:
        base = Path(root)
        trust = base / "trust"
        run_development(args, rig, spec, base, "reference")
        expected, _, lessons = inspect(
            base / "reference", spec, rig, blank(), anchors=trust, executor=execute
        )
        require(expected["replacement_useful"], "Diagnostic requires a useful development transfer")
        original = Trial(base / "reference", trust, readonly=True)
        try:
            template = list(original.events())
        finally:
            original.close()
        for label in CUTS:
            p = subprocess.run(
                [
                    sys.executable,
                    "-B",
                    "-m",
                    "tools.reach_recovery",
                    args.rig,
                    args.host,
                    "--directory",
                    base,
                    "--child",
                    label,
                ],
                timeout=60,
            )
            require(p.returncode == 71, "Missing interruption")
            receipts[label] = continue_trial(base / label, trust, template, lessons, label)
            cold = Trial(base / label, trust, readonly=True)
            try:
                require(list(cold.events()) == template, "Cold replay mismatch")
            finally:
                cold.close()
        print(
            json.dumps(
                dict(cuts=receipts, trace=fingerprint(template), tests=diagnostics(rig, spec)),
                sort_keys=True,
            )
        )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("rig", type=Path)
    parser.add_argument("host", type=Path)
    parser.add_argument("--child", choices=CUTS)
    parser.add_argument("--directory", type=Path)
    main(parser.parse_args())
