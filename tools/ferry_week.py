"""Separate seven-day diagnostic. A signed maintenance decision, no physical rebuild or stock debit."""

import argparse
from pathlib import Path
import subprocess
import sys
import time

from kinetiq.ferry.cell import Cell
from kinetiq.ferry.intent import Observation, Option, encode, fingerprint
from kinetiq.ferry.ledger import Trial, exclusive
from kinetiq.ferry.planner import Fabric
from kinetiq.ferry.run import ACTORS, load, specification, study, verify
from kinetiq.ferry.world import stream
from tools.verify_ferry import PLAN, ANCHORS, require


def projection(day, founders):
    return [(not (day in (3, 4, 5) and a in founders), i, 14) for i, a in enumerate(ACTORS)]


def period(root, end):
    path = root / "week"
    t = Trial(path, ANCHORS)
    start = t.spec["initial"]
    founders = start["workers"]
    provider = Fabric(Path("../ai-gateway"))
    try:
        with Cell(root / "host/cohort", t.world, [fingerprint([t.world, a])[:32] for a in ACTORS]) as cell:
            state, age = "active", 0
            recovered = t.n * 1440
            for old in t.events():
                day = old["n"]
                require(
                    old["native"] == cell.project(day * 1440, projection(day, founders)), "Cold divergence"
                )
                state, age = old["state"], old["age"]
            require((end, t.n) in ((2, 0), (4, 2), (7, 4)), "Out of order")
            for day in range(t.n + 1, end + 1):
                rows = projection(day, founders)
                frame = cell.project(day * 1440, rows)
                age += 1
                need = age >= 3 and state != "retired"
                if need:
                    state = "worn"
                actions, decisions, private, approvals = {}, {}, {}, {}
                for a, (present, _, _) in zip(ACTORS, rows, strict=True):
                    if not present:
                        continue
                    session = t.session(a, ("decide",))
                    menu = [Option("decline", "duty", 1)]
                    if need:
                        menu += [Option("maintain", "lamp", 24, 2, 35), Option("retire", "lamp", 12, 1, 3)]
                    else:
                        menu.append(Option("inspect", "jetty", 10, 1, 8))
                    stream(day, a, "service-order").shuffle(menu)
                    o = Observation(
                        fingerprint([t.head, a, day]),
                        60,
                        start["preferences"][a],
                        tuple(menu),
                        (f"Day {day}, lamp {state}. Two matching votes authorize service.",),
                    )
                    exclusive(path / f"request-{day}-{a}", encode(o.revision))
                    tic = time.monotonic()
                    status, answer = provider.choose(o)
                    choice = o.resolve(answer, o.revision).action if answer else "abstain"
                    decisions[a] = dict(
                        choice=choice, source=status, ms=round((time.monotonic() - tic) * 1000, 2)
                    )
                    private[a] = dict(observation=o.public(), answer=answer)
                    if answer:
                        item = dict(kind="decide", proposal=fingerprint([day, a, choice, state]))
                        actions[a] = item
                        approvals[a] = t.permit(session, "decide", item, day)
                groups = {
                    k: [a for a, d in decisions.items() if d["choice"] == k] for k in ("maintain", "retire")
                }
                winners = [
                    k for k, v in groups.items() if len(v) >= 2 and len(v) == max(map(len, groups.values()))
                ]
                outcome = winners[0] if len(winners) == 1 else None
                if outcome:
                    state = "active" if outcome == "maintain" else "retired"
                    age = 0
                event = dict(
                    n=day,
                    native=frame,
                    need=need,
                    decisions=decisions,
                    actions=actions,
                    state=state,
                    age=age,
                    outcome=outcome,
                    voters=groups.get(outcome, []),
                    replayed=recovered,
                )
                t.append(event, approvals, private, snapshot=[state, age])
                for session in tuple(t.sessions.values()):
                    t.revoke(session)
                t.sessions.clear()
                recovered = 0
    finally:
        t.close()
        provider.close()


def week(root):
    started = time.time()
    p, d = load(PLAN)
    # First verified useful AI project in the schedule. New edition, never inherit permissions.
    report = next(
        r
        for r in study.read(root / "verified/census.json")["worlds"]
        if r["policy"] == "local_ai" and r["uses"]
    )
    row = study.freeze(p)["runs"][report["seq"] - 1]
    spec = specification(row, p, d)
    verify(root / "primary" / str(row["seq"]), ANCHORS, spec, d["rig"])
    preferences = {a: v["care"] for a, v in spec["layout"]["trips"].items()}
    t = Trial.create(
        root / "week",
        ANCHORS,
        ACTORS,
        dict(parent=row["seq"], workers=report["workers"], preferences=preferences),
        work=0,
    )
    t.close()
    for end in (2, 4, 7):
        subprocess.run(
            [sys.executable, "-m", "tools.ferry_week", "--root", str(root), "--end", str(end)], check=True
        )
    t = Trial(root / "week", ANCHORS, readonly=True)
    days = list(t.events())
    t.close()
    require(len(days) == 7 and days[-1]["native"][0] == 10080, "Incomplete")
    exclusive(
        root / "week.json",
        encode(dict(start=started, finish=time.time(), days=days, founders=report["workers"])),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("dist/phase6"))
    parser.add_argument("--end", type=int)
    args = parser.parse_args()
    period(args.root, args.end) if args.end else week(args.root)
