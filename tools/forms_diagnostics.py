"""Disjoint learning, development controls and local presence journeys. No primary writes."""

from collections import Counter
from time import process_time
from kinetiq.forms.campaign import HOME, study, layout, ACTORS, run, inspect, blank, update
from kinetiq.forms.session import evening
from kinetiq.forms.audit import measure
from kinetiq.forms.controls import demo, control
from kinetiq.social import berth, session as legacy
from kinetiq.ferry.intent import encode
from kinetiq.ferry.ledger import exclusive


def tallies(spec, frames, rig):
    row, d = measure(frames, spec, rig)
    misses = {
        a for a, t in row["boarded"].items() if not t or t > spec["layout"]["trips"][a]["deadline"]
    }
    return dict(
        timely=8 - len(misses),
        misses=len(misses.intersection(row["helpers"])),
        useful=int(row["useful"]),
        requests=row["requests"],
        accepted=row["accepted"],
        service=row["replacement_useful"],
        paid=int(bool(d["paid"])),
    )


def learning(root, rig):
    out = []
    for seed in range(6501, 6509):
        books = {k: blank() for k in ("updating", "frozen", "reset")}
        for day in range(1, 9):
            spec = dict(
                day=day,
                arm="B",
                scope=seed,
                shock="east" if day >= 5 else None,
                layout=layout(seed, day, rig),
            )
            rows = {}
            for k, b in books.items():
                path = root / str(seed) / str(day) / k
                run(path, spec, rig, b)
                _, data, l = inspect(path, spec, rig, b)
                f = data["frames"]
                rows[k] = dict(
                    **tallies(spec, f, rig), choices={a: v["key"] for a, v in f[0]["picks"].items()}
                )
                if k == "updating" and day > 1:
                    for a in ACTORS:
                        prior = [e for e in b[a].values() if e["day"] == day - 1]
                        if not prior:
                            continue
                        reduced = {**b, a: {key: v for key, v in b[a].items() if v["day"] != day - 1}}
                        from kinetiq.forms.river import River
                        from kinetiq.crossing.engine import Crossing
                        from kinetiq.social.policy import observation, select

                        w = River(spec["layout"], rig, spec["shock"])
                        alt = select(observation(w, a, Crossing.begin(w, 1)[a], reduced[a], day, False))
                        if alt != rows[k]["choices"][a]:
                            rows[k].setdefault("changed", []).append(
                                dict(actor=a, without=alt, event=prior[0]["id"])
                            )
                if k == "updating" or k == "frozen" and day == 1:
                    update(b, l)
            if day == 1:
                assert rows["updating"] == rows["reset"] == rows["frozen"]
            if day in (3, 6):
                cp = root / str(seed) / str(day) / "resume"
                exclusive(cp, encode(books))
                books = study.read(cp)
            out.append(dict(day=day, seed=seed, results=rows))
    exclusive(root / "details.json", encode(out))
    return {
        k: [
            dict(
                sum(
                    (
                        Counter(
                            {
                                field: r["results"][k][field]
                                for field in ("timely", "misses", "useful", "service")
                            }
                        )
                        for r in out
                        if r["day"] in days
                    ),
                    Counter(),
                )
            )
            for days in (range(1, 5), range(5, 9))
        ]
        for k in books
    }


def journey(root, rig):
    root.mkdir()
    rows = []
    for s in berth.schedule(rig):
        if s["arm"] != "U11":
            continue
        path = root / str(len(rows))
        berth.run_one(path, s, rig, None)
        rows.append(berth.inspect_one(path, s, rig))
    exclusive(root / "results.json", encode(rows))
    return len(rows)


def compare(rig):
    out = {}
    for arm in ("U10", "U11", "warning", "fixed", "B"):
        stats = Counter()
        for seed in range(7101, 7125):
            spec = dict(day=7, arm=arm, scope=seed, shock=None, layout=layout(seed, 7, rig))
            tic = process_time()
            if arm.startswith("U"):
                f, _ = legacy.evening(spec, rig, blank())
                from kinetiq.social.audit import measure as old

                r, d = old(f, spec, rig)
                stats.update(
                    timely=sum(
                        bool(t) and t <= spec["layout"]["trips"][a]["deadline"]
                        for a, t in r["boarded"].items()
                    ),
                    requests=sum(bool(e["terms"]) for e in f),
                    useful=int(r["useful"]),
                    accepted=r["renegotiations"],
                )
            else:
                f, _ = evening(spec, rig, blank())
                stats.update(tallies(spec, f, rig))
            stats.update(cpu_ms=1000 * (process_time() - tic))
        out[arm] = stats
    return out


if __name__ == "__main__":
    rig = study.read(HOME / "rig.json")
    proof = dict(
        fixture=tallies(control(rig), demo(rig), rig),
        comparisons=compare(rig),
        journeys=journey(HOME / "visits", rig),
        learning=learning(HOME / "lessons", rig),
    )
    exclusive(HOME / "diagnostics.json", encode(proof))
    print(proof)
