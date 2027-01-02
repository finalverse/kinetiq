"""Offline fixture, dry technique fitting and independent relay verification."""

import argparse
import json
import sys
from pathlib import Path

from .bench import Fixture
from .service import Assignment, Resident, run
from .technique import adapt, deterministic, observation
from .verify import verify


def read(file):
    return json.loads(Path(file).read_text("utf-8"))


def main(argv=None):
    cli = argparse.ArgumentParser(prog="python -m kinetiq.relay")
    commands = cli.add_subparsers(dest="cmd", required=True)
    fixture = commands.add_parser("demo", help="run a synthetic two-stage fixture")
    fixture.add_argument(
        "--branch",
        choices=("relay", "decline", "withdraw", "solo", "unsupported"),
        default="relay",
    )
    fixture.add_argument("--until", choices=("rest", "accept"))
    fixture.add_argument("--resume", type=read)
    for name in ("verify", "inspect", "replay"):
        commands.add_parser(name).add_argument("record", type=read)
    propose = commands.add_parser(
        "propose", help="dry stance offsets from a measured observation"
    )
    propose.add_argument("measurement", type=read)
    fit = commands.add_parser(
        "fit", help="re-solve a right-hand crank on a local synthetic mesh"
    )
    fit.add_argument("masters", type=Path)
    fit.add_argument("body", type=int, choices=range(12))
    fit.add_argument("--stand-mm", type=int, nargs=3, required=True)
    fit.add_argument("--lesson", type=read)
    args = cli.parse_args(argv)
    if args.cmd == "demo":
        second = (
            None
            if args.branch == "solo"
            else Resident("Ren", "2", agrees=args.branch != "decline")
        )
        task = Assignment(
            "demo/1",
            Resident("Mira", "0"),
            second,
            support=args.branch != "unsupported",
            solo=args.branch == "solo",
            withdraw_at_rest=args.branch == "withdraw",
        )
        result = run(task, Fixture(), checkpoint=args.resume, until=args.until)
        verify(result)
    elif args.cmd == "propose":
        result = deterministic(observation(args.measurement))
    elif args.cmd == "fit":
        from .. import grasp, handle
        from .contact import Interface, measure

        arm = handle.arm_at(grasp.people(args.masters)[args.body], "right", 0.015)
        point = args.stand_mm
        result = measure(arm, Interface(), point, roll_deg=0)
        if args.lesson is not None:
            action = adapt(args.lesson, result)
            if action["role"] != "try":
                raise ValueError("no rehearsal requested")
            point = [point[0] + action["tangent_mm"], 0, point[2] + action["normal_mm"]]
            result = measure(arm, Interface(), point, roll_deg=action["roll_deg"])
    else:
        result = verify(args.record)
        if args.cmd == "inspect":
            result["header"] = args.record["header"]
        if args.cmd == "replay":
            result["timeline"] = [
                {
                    "start": e["start"],
                    "end": e["end"],
                    "phase": e["kind"],
                    "actor": e["data"].get("actor"),
                    "active": e["active"],
                }
                for e in args.record["events"]
            ]
    print(json.dumps(result, allow_nan=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, IndexError, OSError, TypeError) as err:
        sys.exit(f"Invalid relay input: {err}")
