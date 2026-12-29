"""Cold, read-only Phase 09 verifier. No simulator reruns with live providers."""

from pathlib import Path
import json, sys
from statistics import mean
from kinetiq.ferry.intent import fingerprint
from kinetiq.forms import campaign
from kinetiq.forms.campaign import study, inspect, inputs, spec_for, require
from kinetiq.forms.session import blank, update
from kinetiq.forms.recipe import appearance


def verify(root):
    campaign.HOME = root
    d, p = inputs()
    ss = study.freeze(p)
    revision = (root / "evaluated.sha").read_text().strip()
    require([revision, study.digest(p)] == study.read(campaign.TRUST / "execution")[:2], "Pin")
    for r in ss["runs"]:
        n = r["seq"]
        i = (n - 1) // 12
        if n % 12 == 1:
            books, past = campaign.history(i, r["seed"], d["rig"])
        require(past == r["history_sha256"], "Lesson")
        s = spec_for(r, p["blocks"][i], d["rig"], revision)
        row, data, _ = inspect(root / "primary" / str(n), s, d["rig"], books)
        r.update(row)
        require(data == study.read(root / "verified" / f"{n}.json"), "Trajectory")
    require(
        ss == study.read(root / "verified/results.json") == study.read(root / "primary/ledger.json"),
        "Different study",
    )
    score = study.score(p, ss)
    require(score == study.read(root / "kit-score.json"), "Score")
    labels = []
    for seed in range(6501, 6509):
        for k in ("updating", "reset", "frozen"):
            books = blank()
            for day in range(1, 9):
                path = root / "lessons" / str(seed) / str(day) / k
                s = study.read(path / "spec.json")["initial"]["spec"]
                require(
                    s
                    == dict(
                        scope=seed,
                        day=day,
                        arm="B",
                        shock="east" if day >= 5 else None,
                        layout=campaign.layout(seed, day, d["rig"]),
                    ),
                    "Diagnostic drift",
                )
                row, data, l = inspect(path, s, d["rig"], books)
                if row["accepted"]:
                    event = next(e for e in data["frames"] if e["terms"])
                    actor = event["terms"]["proposer"]
                    pred = event["picks"][actor]["view"]["transfer"]
                    labels.append(
                        dict(
                            seed=seed,
                            day=day,
                            mode=k,
                            y=row["replacement_useful"],
                            resumed=row["resumed"],
                            sustained=data["progress"],
                            geometry=pred["geometry"],
                            pooled=pred["pooled"],
                        )
                    )
                if k == "updating" or k == "frozen" and day == 1:
                    update(books, l)
                if day in (3, 6):
                    saved = study.read(path.parent / "resume")[k]
                    require(saved == books, "Restart drift")
                    books = saved

    def metrics(field):
        return dict(
            brier=mean((e["y"] - e[field]) ** 2 for e in labels),
            prediction=mean(e[field] for e in labels),
            observed=mean(e["y"] for e in labels),
            false_safe=sum(e[field] >= 0.5 and not e["y"] for e in labels),
        )

    example = study.read(root / "River-look.json")
    require(example == appearance(example), "Appearance")
    return dict(
        evaluated=revision,
        score=fingerprint(score),
        worlds=score["verified_worlds"],
        warm=96,
        diagnostic=192,
        labels=labels,
        geometry=metrics("geometry"),
        pooled=metrics("pooled"),
    )


if __name__ == "__main__":
    print(json.dumps(verify(Path(sys.argv[1]).resolve()), sort_keys=True))
