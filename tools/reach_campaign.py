"""Create one isolated edition per schedule, station and policy. Recheck without inference."""

import argparse
import fcntl
import json
from hashlib import sha256
from pathlib import Path
from kinetiq.reach import execute, scenario, STATIONS, POLICIES
from kinetiq.reach_audit import inspect_case, summarize
from kinetiq.ferry.ledger import exclusive
from kinetiq.ferry.intent import encode, fingerprint
from kinetiq.forms.session import blank
from kinetiq.forms.vault import run
from kinetiq.crossing.planner import Delegate, MODEL, PIN
from kinetiq.crossing.verify import require


class Local(Delegate):
    def __init__(self, gateway, lock):
        self.lock = lock
        super().__init__(gateway)

    def choose(self, *args):
        with self.lock.open("a") as lease:
            fcntl.flock(lease, fcntl.LOCK_EX)
            return super().choose(*args)


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def envelope(args, rig):
    source = [
        Path("studies/reach-1/protocol.md"),
        Path("tools/reach_campaign.py"),
        Path("pyproject.toml"),
        Path("uv.lock"),
        *sorted(Path("kinetiq").rglob("*.py")),
    ]
    seeds = [91119, 91125, 91138, 91166] if args.pilot else list(range(613201, 613225))
    return dict(
        version="kinetiq.reach/1",
        seeds=seeds,
        rig=fingerprint(rig),
        model=MODEL,
        pin=PIN,
        host=digest(args.host),
        sources={str(p): digest(p) for p in source},
        pilot=args.pilot,
    )


def operate(args):
    directory = args.directory
    seal = directory / "plan.json"
    rig = json.loads(args.rig.read_bytes())
    plan = envelope(args, rig)
    trust = directory / "issuers"
    cases = directory / "cases"
    if args.mode == "freeze":
        require(not cases.exists() and not trust.exists(), "Occupied")
        exclusive(seal, encode(plan))
        print(digest(seal))
        return
    require(args.pin == digest(seal) and encode(plan) == seal.read_bytes(), "Frozen inputs changed")
    model = None
    if args.mode == "run":
        require(args.gateway and args.lock, "Local adapter required")
        model = Local(args.gateway, args.lock)
    rows = []
    try:
        for i, seed in enumerate(plan["seeds"]):
            for station in STATIONS:
                for policy in POLICIES:
                    spec = scenario(seed, station, policy, rig)
                    place = cases / f"{seed}-{station}-{policy}"
                    if model and not place.exists():
                        run(
                            place,
                            spec,
                            rig,
                            blank(),
                            model=model,
                            anchors=trust,
                            binary=args.host,
                            executor=execute,
                        )
                    row, _ = inspect_case(place, spec, rig, trust)
                    rows.append(row)
            print(i + 1, len(rows), sum(x["live"] for x in rows), flush=True)
    finally:
        if model:
            model.close()
    results = summarize(rows, plan["seeds"])
    results["examples"] = [
        dict(seed=x["seed"], station=x["station"], arm=x["arm"]) for x in rows if x["outcome"]["requests"]
    ]
    for k, value in [("receipts", rows), ("summary", results)]:
        out = directory / (k + ".json")
        if model:
            exclusive(out, encode(value))
        require(out.read_bytes() == encode(value), "Unexpected result")
    print("Reconstructed", len(rows), "worlds", len(rows) * 120, "seconds", digest(out))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("freeze", "run", "verify"))
    for f in ("directory", "rig", "host"):
        parser.add_argument(f, type=Path)
    for f in ("gateway", "lock"):
        parser.add_argument("--" + f, type=Path)
    parser.add_argument("--pin")
    parser.add_argument("--pilot", action="store_true")
    operate(parser.parse_args())
