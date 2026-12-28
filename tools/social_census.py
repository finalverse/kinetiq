"""Rescore previous, authenticated prefixes in isolated memory. No authority or provider."""

from collections import Counter
from copy import deepcopy
from itertools import product
from pathlib import Path
from kinetiq.crossing.trial import Crossing, inputs, specification, study, encode, exclusive
from .crossing_review import analyze, codes, routine

ROOT = Path("dist/phase8")


def intervention(pre, obs, actions, arm):
    w = deepcopy(pre)
    w.apply(obs, actions)
    for n in range(w.t + 1, 121):
        menus = w.begin(n)
        w.apply(menus, {a: routine(raw, arm)["executed"] for a, raw in menus.items()})
    return dict(
        timely=sum((p["arrived"] or 121) <= w.layout["trips"][a]["deadline"] for a, p in w.people.items()),
        installed=bool(w.light["paid"]),
        users=sum(bool(p["uses"]) for p in w.people.values()),
    )


def cross(pre, obs, dec, arm):
    actual = codes(dec)
    alternative = {a: r["alternative"] for a, r in dec.items()}
    test = lambda v: intervention(pre, obs, v, arm)
    result = dict(actual=test(actual), twin=test(alternative), equivalent=actual == alternative)
    crew = pre.light["crew"]
    if pre.t == 36 and crew:
        results = {}
        for bits in product((0, 1), repeat=2):
            changes = {a: (actual if b else alternative)[a] for a, b in zip(crew, bits)}
            results["".join(map(str, bits))] = test({**actual, **changes})
        result.update(
            crew=crew,
            terms=[[actual[a], alternative[a]] for a in crew],
            outcomes=results,
            joint={
                k: sum(sign * results[b][k] for b, sign in zip(("11", "10", "01", "00"), (1, -1, -1, 1)))
                for k in results["00"]
            },
        )
    return result


def census(root):
    d, p = inputs()
    counts = {a: Counter() for a in ("U1", "U0", "H1", "H0")}
    traces = []
    for r in study.read(root / "verified.json")["runs"]:
        spec = specification(r, d, p)
        frames = study.read(root / f"{r['seq']}.json")["frames"]
        w = Crossing(spec["layout"], d["rig"], spec["shock"])
        arm = r["arm"]
        c = counts[arm]
        history = dict(seq=r["seq"], arm=arm, events=[], decisions={}, boarded=r["boarded"], forks={})
        for n, x in enumerate(frames, 1):
            old = w.light["crew"][:]
            obs = w.begin(n)
            dec = x["decisions"]
            if n in (1, 36):
                change = cross(w, obs, dec, arm)
                history["forks"][n] = change
                if "joint" in change:
                    c["renewals"] += 1
                    c["joint"] += int(any(change["joint"].values()))
                    c["both_same"] += int(all(a == b for a, b in change["terms"]))
            if dec:
                history["decisions"][n] = codes(dec)
            c["offers"] += sum((k or "").startswith(("offer", "short")) for k in codes(dec).values())
            f = w.apply(obs, codes(dec))
            if f != x["frame"]:
                raise ValueError("Prefix divergence")
            for note in f["notes"]:
                tag = note[0]
                c[tag] += 1
                if tag == "withdraw":
                    withdrawing = [
                        a for a in old if a in dec and not (dec[a]["executed"] or "").startswith("keep")
                    ]
                    c[
                        "missing"
                        if any(not dec[a]["executed"] for a in withdrawing)
                        else f"voluntary_{len(withdrawing)}"
                    ] += 1
                history["events"].append([n, note])
                if tag in ("withdraw", "occupied", "closure", "expired", "revoked", "obstruction"):
                    history.setdefault("failures", []).append(
                        dict(
                            cause=tag,
                            at=n,
                            last_choice=36 if n > 36 or (n == 36 and "joint" in history["forks"][36]) else 1,
                        )
                    )
        traces.append(history)
    past = analyze(root)
    return dict(
        counts=counts,
        first=[next(x for x in past["swaps"] if sign * x["delta"] > 0) for sign in (1, -1)],
        worlds=traces,
    )


if __name__ == "__main__":
    result = census(ROOT / "old7")
    exclusive(ROOT / "census.json", encode(result))
    print(result["counts"])
