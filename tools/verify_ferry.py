"""Read-only authentication, trajectory census and a minimal replay projection."""

import argparse
from collections import Counter
import json
import math
from pathlib import Path
from statistics import median

from kinetiq.ferry.intent import encode, fingerprint
from kinetiq.ferry.ledger import Trial, exclusive
from kinetiq.ferry.run import ACTORS, load, specification, study, verify
from kinetiq.ferry.world import eta

ANCHORS = Path.home() / ".kinetiq-test-issuers"
PLAN = Path("studies/last-ferry-1")


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def percentile(values):
    if not values:
        return None
    return [median(values), sorted(values)[math.ceil(0.95 * len(values)) - 1], max(values)]


def clearance(before, frame, previous, rig):
    """Independently intersect the continuous centre paths with circular bystander proxies."""
    light = frame["light"]
    crew = light["crew"] or light["owners"]
    start, finish = before["pos"], light["pos"]
    require(
        len(crew) == 2 and len(frame["contact"]) == 18 and light["side"] != frame["closed"], "No current grip"
    )
    require(math.dist(start, finish) <= 0.650002, "Load speed")
    if light["paid"]:
        require(finish == [-6 if light["side"] == "west" else 6, 14], "Missed socket")
    width = 2.18 if light["side"] == "west" else 2.36
    margin, sweep, palm = [], [], []
    for i, a in enumerate(crew):
        sign = i * 2 - 1
        offset = sign * 0.86
        pos, idx, *_ = frame["people"][a]
        body = rig["bodies"][idx]
        margin.extend([width / 2 - 0.86 - 0.05 - body["span"] / 2, 0.86 - 0.52 - 0.05 - body["span"] / 2])
        require(math.dist(pos, [finish[0] + offset, finish[1] - 0.24]) < 2e-6, "Missing carrier")
        v = body["grips"][1 - i]["palm"]
        palm.append(
            math.dist([pos[0] - v[0], pos[1] + v[2], v[1]], [finish[0] + sign * 0.52, finish[1], 1.06])
        )
        for b, point in previous.items():
            if b in crew:
                continue
            for dx, dy, radius in ((0, 0, 0.86), (offset, -0.24, 0.61)):
                x, y = start[0] + dx, start[1] + dy
                u, vv = finish[0] - start[0], finish[1] - start[1]
                ratio = ((point[0] - x) * u + (point[1] - y) * vv) / max(1e-12, u * u + vv * vv)
                k = min(1, max(0, ratio))
                sweep.append(math.dist(point, [x + k * u, y + k * vv]) - radius)
    require(min(margin) >= 0.01 and min(sweep) >= 0 and max(palm) <= 0.05, "Contact or clearance")
    require(abs(max(palm) - max(frame["contact"])) < 2e-6, "Grip mismatch")
    return min(margin), min(sweep)


def inspect(path, anchors, spec, rig):
    rebuilt = verify(path, anchors, spec, rig)
    t = Trial(path, anchors, readonly=True)
    try:
        events = list(t.events())
        proof = study.read(path / "manifest.json")
        require(proof["pins"] == t.spec["keys"] and proof["revision"] == len(events), "Manifest")
        receipts = t.db.execute("SELECT n FROM effects ORDER BY n").fetchall()
        journals = {(a, n): json.loads(v) for a, n, v in t.db.execute("SELECT actor,n,item FROM journal")}
    finally:
        t.close()
    trips = spec["layout"]["trips"]
    prev = {a: v["origin"] for a, v in trips.items()}
    movie, uses, errors, latency, reservations = [], [], [], [], []
    sources, actions, markers = Counter(), Counter(), set()
    arrivals = dict.fromkeys(ACTORS)
    helpers, workers = set(), []
    paid = None
    ticks = {a: [] for a in ACTORS}
    live = Counter()
    bounds = []
    observed = {}
    for e in events:
        n, f, choices = e["n"], e["frame"], e["decisions"]
        light = f["light"]
        require(set(f["people"]) == set(ACTORS), "Roster gap")
        require(f["closed"] == (spec["shock"] if n >= 36 else None), "Closure mismatch")
        projection = {}
        for a, r in choices.items():
            require(n in (1, 36, 76), "Window")
            j = journals.pop((a, n))
            require(fingerprint(j["observation"]) == r["observation"] and j["choice"] == r["code"], "Journal")
            sources[r["source"]] += 1
            actions[r["action"]] += 1
            if r["source"] == "live":
                live[a] += 1
            if spec["policy"] == "local_ai":
                key = f"attempt-{n}-{a}"
                require(study.read(path / key)[0] == r["revision"], "Request mismatch")
                markers.add(key)
            ticks[a].append(n)
            latency.append(r["ms"])
            projection[a] = [r["source"], r["action"], r["target"], j["observation"]["local_signs"]]
            observed[a, n] = (r["action"], r["target"])
        for note in f["notes"]:
            if note[0] == "reserve":
                _, side, *pair = note
                require(
                    len(set(pair)) == 2 and all(observed[a, n] == ("offer", side) for a in pair), "No pair"
                )
                reservations.append([n, side, *pair])
                helpers.update(pair)
        if "effect" in e:
            workers = e["effect"]["crew"]
            require(
                not paid
                and reservations[-1][2:] == workers
                and f["contact"]
                and receipts == [(n,)]
                and light["owners"] == workers,
                "Settlement",
            )
            paid = n
        require(light["paid"] == int(bool(paid)), "Stock mismatch")
        if f["contact"]:
            bounds.append(clearance(movie[-1]["light"], f, prev, rig))
        errors.extend(f["contact"])
        for a, (pos, body, side, _) in f["people"].items():
            require(body == trips[a]["body"], "Unplanned body")
            if n >= 74 and math.dist(pos, [0, 78]) <= 0.15 and arrivals[a] is None:
                arrivals[a] = n
            # Count only movement AFTER placement. Do not trust the dependent event.
            x, y = prev[a]
            if (
                paid
                and n > paid
                and a not in workers
                and side == light["side"]
                and 18 <= y < 51
                and pos[1] > y
                and abs(x - (-9 if side == "west" else 9)) < 1e-5
                and not any(u[1] == a for u in uses)
            ):
                trip = trips[a]
                dark = eta(trip, prev[a], side, side, None)
                lit = eta(trip, prev[a], side, side, side)
                if dark > lit and math.dist(pos, prev[a]) > trip["speed"] * 0.47:
                    uses.append([n, a, round(dark - lit, 2)])
            prev[a] = pos
        movie.append(
            dict(
                people=f["people"],
                light=light,
                closed=f["closed"],
                notes=f["notes"],
                contact=max(f["contact"], default=None),
                decisions=projection,
            )
        )
    require(not journals and len(receipts) == int(bool(paid)), "Unaccounted entry")
    require(markers == {p.name for p in path.glob("attempt-*")}, "Call count")
    require(
        arrivals == rebuilt["arrivals"] and dict(live) == {a: v for a, v in rebuilt["accepted"].items() if v},
        "Independent census",
    )
    misses = [a for a, v in arrivals.items() if v is None or v > trips[a]["deadline"]]
    gaps = {a: max(y - x for x, y in zip([0] + ts, ts + [arrivals[a] or 120])) for a, ts in ticks.items()}
    return (
        rebuilt,
        dict(
            seq=spec["seq"],
            policy=spec["policy"],
            paid=paid,
            workers=workers,
            uses=uses,
            arrivals=arrivals,
            misses=misses,
            on_time=8 - len(misses),
            sources=sources,
            actions=actions,
            reservations=reservations,
            helpers=sorted(helpers),
            helper_misses=sorted(helpers.intersection(misses)),
            decision_gap_s=gaps,
            wall=round(proof["finish"] - proof["start"], 4),
            latency_ms=percentile(latency),
            clearance_m=[min(x) for x in zip(*bounds)],
            contacts=len(errors),
            error_m=percentile(errors),
        ),
        movie,
        errors,
        latency,
        proof,
    )


def census(root, output, anchors=ANCHORS, plan=PLAN):
    p, d = load(plan)
    ledger = study.freeze(p)
    source = root / "primary"
    worlds, reports, hands, times = [], [], [], []
    last, scopes = 0, set()
    for row in ledger["runs"]:
        seq = row["seq"]
        spec = specification(row, p, d)
        counts, report, movie, errors, elapsed, proof = inspect(source / str(seq), anchors, spec, d["rig"])
        require(last <= proof["start"] <= proof["finish"] and proof["scope"] not in scopes, "Run order")
        last = proof["finish"]
        scopes.add(proof["scope"])
        row.update(counts)
        require(row == study.read(source / f"slot-{seq}.json"), "Slot disagrees")
        report.update(seed=row["seed"], condition=row["condition"])
        reports.append(report)
        worlds.append(dict(report=report, frames=movie))
        hands.extend(errors)
        if row["policy"] == "local_ai":
            times.extend(elapsed)
    score = study.score(p, ledger)
    require(
        ledger == study.read(source / "results.json") and score == study.read(source / "summary.json"),
        "Score",
    )
    summary = dict(
        worlds=reports,
        grip_m=percentile(hands),
        contact_samples=len(hands),
        model_ms=percentile(times),
        model_s=sum(times) / 1000,
        score=score,
    )
    output.mkdir(mode=0o700)
    for name, data in (("census", summary), ("reconstructed", ledger), ("replay", worlds)):
        exclusive(output / (name + ".json"), encode(data))
    print(len(scopes), "authenticated editions,", len(scopes) * 8, "trips,", fingerprint(ledger))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("dist/phase6"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    census(args.root, args.output)
