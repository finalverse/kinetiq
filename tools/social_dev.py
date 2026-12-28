"""Development only. Compare a shuffled history, old twin and earliest trip."""

import sys
from collections import Counter
from pathlib import Path
from kinetiq.crossing.trial import study, scenario, Delegate
from kinetiq.social.session import evening, blank, update, encode
from kinetiq.social.policy import PROMPT
from .crossing_dev import simulation


def main():
    rig = study.read(Path("dist/phase8/rig.json"))
    totals = Counter()
    samples = {}
    books = blank()
    for day in range(1, 65):
        layout = scenario(3000 + day, rig)
        shock = [None, "west", "east", None][day % 4]
        config = dict(day=day, shock=shock, layout=layout, scope="dev")
        for key in ("twin", "earliest"):
            totals[key] += simulation(layout, rig, key, shock)
        for arm in ("U00", "U01", "U11", "shuffle"):
            frames, lessons = evening(
                dict(config, arm="U11" if arm == "shuffle" else arm),
                rig,
                books if arm != "shuffle" else dict(zip(books, list(books.values())[::-1])),
            )
            totals[arm] += sum(
                (p[3] or 121) <= layout["trips"][a]["deadline"]
                for a, p in frames[-1]["frame"]["people"].items()
            )
            if arm == "U11":
                for r in frames[16]["picks"].values():
                    totals[r["key"]] += 1
                    samples.setdefault(r["key"], encode(r["view"]))
                for f in frames:
                    for note in f["frame"]["notes"]:
                        totals[note[0]] += 1
                        if note[0] in ("ground", "regrip"):
                            print(day, note)
                observed = lessons
        update(books, observed)
    print(totals)
    if "--live" in sys.argv:
        model = Delegate("../ai-gateway")
        try:
            for raw in samples.values():
                print("probe", len(raw) + len(PROMPT), model.choose(raw, PROMPT))
        finally:
            model.close()


if __name__ == "__main__":
    main()
