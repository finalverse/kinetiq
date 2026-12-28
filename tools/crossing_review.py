"""Read-only causal diagnostics. Keep simultaneous peers fixed, then recompute both futures."""

from collections import Counter
from copy import deepcopy
import json
from statistics import mean
from math import ceil
from kinetiq.crossing.trial import (
    HOME,
    Crossing,
    ACTORS,
    study,
    specification,
    inputs,
    twin,
    encode,
    decision,
)
from kinetiq.crossing.verify import require


def routine(raw, arm):
    return decision(raw, "U" + arm[1], "rules", twin(raw), 0, True)


def menu(raw):
    d = json.loads(raw)
    options = d["options"]
    fastest = min((o["eta"], k) for k, o in options.items() if k.startswith("go_"))
    return dict(
        exit=fastest[1],
        eta=fastest[0],
        last=options[fastest[1]]["last"],
        pause=options.get("wait", {}).get("optimistic"),
        signs=len(d["mail"]),
        release=(d["promise"] or {}).get("release"),
        choices=list(options),
    )


def codes(records):
    return {a: r["executed"] for a, r in records.items()}


def summary(frames, spec):
    people = frames[-1]["frame"]["people"]
    deadlines = {a: v["deadline"] for a, v in spec["layout"]["trips"].items()}
    arrivals = {a: p[3] for a, p in people.items()}
    misses = [a for a, v in arrivals.items() if not v or v > deadlines[a]]

    def events(tag):
        return [[n, *r[1:]] for n, f in enumerate(frames, 1) for r in f["frame"]["notes"] if r[0] == tag]

    crew = events("reserve")
    workers = sorted({a for r in crew for a in r[2:]})
    return dict(
        seq=spec.get("seq"),
        policy=spec["arm"],
        condition=spec.get("shock") or "calm",
        workers=workers,
        uses=events("use"),
        reservations=crew,
        paid=(events("settle") or [[0]])[0][0],
        arrivals=arrivals,
        misses=misses,
        deadlines=deadlines,
    )


def rewind(spec, rig, frames, n, actor, choice):
    require(type(n) == int and 1 <= n <= 120 and actor in tuple(ACTORS), "Invalid selection")
    w = Crossing(spec["layout"], rig, spec["shock"])
    for i in range(1, n + 1):
        obs = w.begin(i)
        if i < n:
            f = frames[i - 1]
            require(w.apply(obs, codes(f["decisions"])) == f["frame"], "Prefix drift")
    return branch(w, obs, frames, n, actor, choice, spec["arm"])


def branch(pre, inputs, frames, n, actor, choice, arm):
    w = deepcopy(pre)
    obs = inputs.copy()
    records = frames[n - 1]["decisions"].copy()
    if actor not in obs:
        require(actor in w.deals, "No decision")
        obs[actor] = w.observe(actor)
    raw = obs[actor]
    require(choice in json.loads(raw)["options"], "Invalid alternative")
    records[actor] = dict(source="scratch", executed=choice, proposal=choice, guarded=False)
    result = frames[: n - 1]
    for i in range(n, 121):
        if i > n:
            obs = w.begin(i)
            records = {a: routine(v, arm) for a, v in obs.items()}
        result.append(dict(frame=w.apply(obs, codes(records)), decisions=records))
    return result


def renderable(spec, rig, frames, transfer=False):
    # Thin export. Never attach the private journal or the issuer grants.
    result = []
    if not transfer:
        w = Crossing(spec["layout"], rig, spec["shock"])
    for n, item in enumerate(frames, 1):
        f = item["frame"]
        records = item["decisions"]
        d = {a: {k: r[k] for k in ("source", "executed", "guarded", "proposal")} for a, r in records.items()}
        forecast = {}
        if not transfer:
            obs = w.begin(n)
            for a in set(records) | set(w.deals):
                raw = obs.setdefault(a, w.observe(a))
                forecast[a] = menu(raw)
            w.apply({a: obs[a] for a in records}, codes(records))
        result.append(
            dict(
                people=f["people"],
                light=f["light"],
                closed=f["closed"],
                notes=f["notes"],
                contact=max(f["contact"], default=None),
                decisions=d,
                forecast=forecast,
            )
        )
    return dict(report=summary(frames, spec), frames=result)


def outcome(frames, spec):
    r = summary(frames, spec)
    return dict(
        timely=8 - len(r["misses"]),
        arrivals=r["arrivals"],
        helpers=r["workers"],
        users=r["uses"],
        paid=r["paid"],
    )


def analyze(root):
    d, p = inputs()
    rig = d["rig"]
    rows = study.read(root / "verified.json")["runs"]
    byarm = {a: Counter() for a in ("H1", "U1", "H0", "U0")}
    latencies = []
    gaps = []
    margins = []
    errors = []
    swaps = []
    heroes = []
    for row in rows:
        spec = specification(row, d, p)
        seq, arm = row["seq"], row["arm"]
        data = study.read(root / f"{seq}.json")
        frames = data["frames"]
        report = summary(frames, spec)
        require(row["boarded"] == report["arrivals"] and row["helpers"] == report["workers"], "Outcome drift")
        stats = byarm[arm]
        stats["seconds"] += data["end"] - data["start"]
        stats["later_users"] += len(report["uses"])
        stats["settled"] += int(report["paid"] > 0)
        for a, time in report["arrivals"].items():
            if time:
                stats["delay_s"] += max(0, time - report["deadlines"][a])
                gaps.append(time - data["queue"][a])
            else:
                stats["unboarded"] += 1
        w = Crossing(spec["layout"], rig, spec["shock"])
        prev = {}
        for n, item in enumerate(frames, 1):
            obs = w.begin(n)
            records = item["decisions"]
            frame = item["frame"]
            if item["margin"] is not None:
                margins.append([item["margin"], seq, n])
            if frame["contact"]:
                errors.append([max(frame["contact"]), seq, n])
            for note in frame["notes"]:
                stats[note[0]] += 1
            for a in w.deals:
                raw = w.observe(a)
                m = menu(raw)
                if m["eta"] == report["deadlines"][a] and n not in (1, 36, 76) and frame["contact"]:
                    prev[a] = (n, m["exit"])
                if a in prev and prev[a][0] == n - 1 and m["last"] < n and frame["contact"] and not obs:
                    k = prev[a][1]
                    left = branch(w, obs, frames, n, a, m["exit"], arm)
                    early = rewind(spec, rig, frames, n - 1, a, k)
                    x, y = outcome(early, spec), outcome(left, spec)
                    if x["arrivals"][a] and x["arrivals"][a] <= report["deadlines"][a] < (
                        y["arrivals"][a] or 121
                    ):
                        heroes.append(dict(seq=seq, n=n - 1, a=a, key=k, next=m["exit"], early=x, late=y))
            for a, r in records.items():
                raw = obs[a]
                if r["source"] == "live":
                    latencies.append(r["ms"])
                m = menu(raw)
                k = r["executed"]
                stats["refuse"] += int(k == "stop")
                stats["passive_loss"] += int(
                    k in ("wait", "ask") and m["pause"] > report["deadlines"][a] >= m["eta"]
                )
                if r["changed"]:
                    x, y = [
                        outcome(branch(w, obs, frames, n, a, key, arm), spec) for key in (k, r["alternative"])
                    ]
                    swaps.append(
                        dict(
                            seq=seq,
                            n=n,
                            a=a,
                            live=k,
                            other=r["alternative"],
                            x=x,
                            y=y,
                            delta=x["timely"] - y["timely"],
                        )
                    )
            require(w.apply(obs, codes(records)) == frame, "Replay")
    pooled = [x["pooled_pp"] for x in study.read(root / "score.json")["contrasts"]["H1-U1"]["by_seed"]]
    loo = [mean(pooled[:i] + pooled[i + 1 :]) for i in range(len(pooled))]
    metrics = dict(
        by_arm=byarm,
        leave_one_out=[min(loo), max(loo)],
        max_queue_delay=max(gaps),
        worst_margin=min(margins),
        max_contact=max(errors),
        samples=len(errors) * 18,
        latency_ms=[sorted(latencies)[ceil(len(latencies) * q) - 1] for q in (0.5, 0.95)],
        service_s=sum(latencies) / 1000,
        effects=Counter(r["delta"] for r in swaps),
    )
    return dict(metrics=metrics, swaps=swaps, heroes=heroes)


if __name__ == "__main__":
    report = analyze(HOME / "verified")
    (HOME / "analysis.json").write_bytes(encode(report))
    print(report["metrics"], len(report["heroes"]))
