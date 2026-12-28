"""Read-only v1 census. Impossibility is a bound, not causal attribution."""

from collections import Counter
from math import dist, ceil
from pathlib import Path

from kinetiq.ferry.intent import encode
from kinetiq.ferry.ledger import Trial, exclusive
from kinetiq.ferry.run import load, verify, specification, study, replay_choice
from kinetiq.ferry.world import GATE, World


def bound(pos, trip, n):
    return max(74, n + ceil(dist(pos, GATE) / (trip["speed"] + 1e-6)))


def census():
    root = Path("dist/phase6/primary")
    trust = Path.home() / ".kinetiq-test-issuers"
    p, d = load(Path("studies/last-ferry-1"))
    trips = []
    for row in study.freeze(p)["runs"]:
        path = root / str(row["seq"])
        spec = specification(row, p, d)
        verify(path, trust, spec, d["rig"])
        w = World(spec["layout"], d["rig"], spec["shock"])
        t = Trial(path, trust, readonly=True)
        people = {
            a: dict(actor=a, seq=row["seq"], policy=row["policy"], flags=[], choices=[], lost=None)
            for a in w.people
        }
        for e in t.events():
            n = e["n"]
            obs = w.begin(n)
            choices = {a: replay_choice(obs[a], v, row["policy"]) for a, v in e["decisions"].items()}
            prior = {a: b["pos"] for a, b in w.people.items()}
            f = w.step({a: o for a, o in choices.items() if o})
            for a, r in people.items():
                b = w.people[a]
                trip = w.layout["trips"][a]
                if a in obs:
                    dec = e["decisions"][a]
                    r["choices"].append(
                        dict(
                            n=n,
                            remaining=121 - n,
                            action=dec["action"],
                            stopped=prior[a] == b["pos"],
                            lower=bound(prior[a], trip, n),
                            predicted=[
                                k
                                for k, o in obs[a].menu().items()
                                if o.action in ("go", "offer", "withdraw", "keep")
                                and n - 1 + o.seconds <= trip["deadline"]
                            ],
                        )
                    )
                    if dec["action"] == "offer" and a not in f["light"]["crew"]:
                        r["flags"].append("unmatched")
                    for sender, o in choices.items():
                        if (
                            sender != a
                            and o
                            and o.action == "invite"
                            and dist(prior[a], prior[sender]) <= 15
                            and "invitation" not in b["mail"]
                        ):
                            r["flags"].append("lost invitation")
                for note in f["notes"]:
                    if a in note[1:] and note[0] in (
                        "withdraw",
                        "obstruction",
                        "occupied",
                        "blocked",
                        "collision",
                    ):
                        r["flags"].append(note[0])
                if not b["arrived"] and not r["lost"] and bound(b["pos"], trip, n + 1) > trip["deadline"]:
                    r["lost"] = n
                    r["during"] = r["choices"][-1]["action"] if r["choices"] else "unknown"
        t.close()
        for a, r in people.items():
            b = w.people[a]
            r["queue_s"] = (b["arrived"] or 120) - b["queue"] if b["queue"] else None
            r["miss"] = (b["arrived"] or 121) > w.layout["trips"][a]["deadline"]
            r["flags"] = sorted(set(r["flags"]))
            trips.append(r)
    return trips


if __name__ == "__main__":
    rows = census()
    exclusive(Path("dist/phase7/attribution.json"), encode(rows))
    for policy in ("local_ai", "utility"):
        missed = [r for r in rows if r["miss"] and r["policy"] == policy]
        print(
            policy,
            len(missed),
            Counter(r.get("during", "unclassified") for r in missed),
            Counter(label for r in missed for label in r["flags"]),
        )
