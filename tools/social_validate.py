"""Extra read-only checks, using only the public checkout and the owner's local evidence."""

from collections import Counter
from pathlib import Path
from random import Random
from statistics import mean
from tempfile import TemporaryDirectory
import argparse
from kinetiq.social import campaign as c, learning, berth
from kinetiq.social.session import blank, update, evening
from kinetiq.social.vault import TRUST, Trial
from kinetiq.social.policy import select
from kinetiq.social.audit import inspect
from kinetiq.crossing.verify import require
from kinetiq.ferry.intent import encode, fingerprint
from . import social_review as review


def sequence(home, rig):
    books = blank()
    changes = []
    before = []
    for n in range(1, 8):
        path = home / "learning" / "4801" / "incremental" / str(n)
        spec = c.study.read(path / "spec.json")["initial"]["spec"]
        _, data, lessons = inspect(path, spec, rig, books)
        pick = data["frames"][0]["picks"]["F"]
        before.append(
            dict(
                day=n,
                choice=pick["key"],
                selected=pick["view"]["estimates"]["selected"]["p"],
                observed=lessons["F"]["selected"],
            )
        )
        if n == 7:
            reduced = {a: dict(events) for a, events in books.items()}
            for key, item in books["F"].items():
                if item["day"] == 6:
                    del reduced["F"][key]
            copy, _ = evening(spec, rig, reduced)
            changed = copy[0]["picks"]["F"]
            require(changed["key"] != pick["key"], "No changed decision")
            for movie in (data["frames"], copy):
                outcome = review.result(spec, movie)
                changes.append(
                    dict(
                        choice=movie[0]["picks"]["F"]["key"],
                        timely=outcome["timely"],
                        F=outcome["arrivals"]["F"],
                    )
                )
        update(books, lessons)
    return dict(sequence=before, without_last_observation=changes)


def recount(home, root, plan):
    points = []
    calls = []
    ready = []
    seen = set()
    for n in range(1, 257):
        path = home / "primary" / str(n)
        row = c.study.read(path / "spec.json")
        require(row["world"] not in seen, "Repeated edition")
        seen.add(row["world"])
        spec = row["initial"]["spec"]
        require(
            spec["seq"] == n and spec["revision"] == (home / "evaluated.sha").read_text().strip(),
            "Run binding",
        )
        frames = c.study.read(root / f"{n}.json")["frames"]
        deadlines = plan["blocks"][(n - 1) // 16]["deadlines"]
        board = {r[1]: e["n"] for e in frames for r in e["frame"]["notes"] if r[0] == "board"}
        timely = sum(t <= deadlines[a] for a, t in board.items())
        points.append((spec["arm"], timely))
        waits = 0
        for a, r in frames[16]["picks"].items():
            require(select(r["view"]) == r["twin"], "Mismatched twin")
            if r["source"] != "rules":
                calls.append(r["ms"])
                ready.append(waits)
                waits += r["ms"]
    contrasts = []
    for i in range(0, 256, 16):
        blocks = points[i : i + 16]
        contrasts.append(sum(value * ((arm == "H11") - (arm == "U11")) for arm, value in blocks) * 100 / 16)
    rng = Random(8008)
    samples = sorted(sum(contrasts[rng.choices(range(16))[0]] for _ in range(16)) / 16 for _ in range(10000))
    s = c.study.read(root / "score.json")["contrasts"]["H11-U11"]
    require(
        mean(contrasts) == s["mean_pp"] and [samples[249], samples[9749]] == s["seed_bootstrap_95_pp"],
        "Arithmetic",
    )
    return dict(
        editions=len(seen),
        by_block=contrasts,
        service_ms=review.sample(calls),
        prior_serial_service_ms=review.sample(ready),
    )


def verify(home):
    home = Path(home).resolve()
    c.HOME = review.HOME = home
    d, p = c.inputs()
    with TemporaryDirectory() as tmp:
        root = Path(tmp) / "recount"
        c.verify(home / "primary", root)
        res = recount(home, root, p)
        report = review.analyze(root)
        require(c.study.read(root / "score.json") == c.study.read(home / "kit-score.json"), "Kit score")
        report["learning"] = review.learning(learning.series(d["rig"], home / "learning"))
        require(report == c.study.read(home / "analysis.json"), "Analysis drift")
        transfer = berth.series(d["rig"], home / "berth")
        res.update(
            calls_B=sum(r["source"] != "rules" for r in transfer),
            timely_B=sum(r["timely"] for r in transfer),
            status_B=Counter(r["status"] for r in transfer),
            learning_A=sequence(home, d["rig"]),
        )
        faults = c.study.read(home / "faults/proof.json")
        for k, x in faults.items():
            path = home / "faults" / k
            if "." in k:
                j = berth.Journey(path, TRUST, readonly=True)
                require(
                    j.state == dict(owner=x["owner"], pending=None, ack=None) and j.desk.n == 3, "Authority"
                )
                j.close()
            else:
                t = Trial(path, TRUST, readonly=True)
                require(t.head == x["head"] and not (path / "proof.json").exists(), "Interrupted slot")
                t.close()
        res["cuts"] = len(faults)
        return res


if __name__ == "__main__":
    arg = argparse.ArgumentParser(description=__doc__)
    arg.add_argument("home", type=Path)
    print(encode(verify(arg.parse_args().home)).decode())
