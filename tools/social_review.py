"""Read-only Phase 08 analysis. Forks have no grants, disk writes or provider."""

from collections import Counter, defaultdict
from statistics import mean, median
from random import Random
from kinetiq.crossing.verify import require
from kinetiq.social.campaign import HOME, TRUST, inputs, spec_for, study
from kinetiq.social.session import ACTORS, Pier, observation, select, record
from kinetiq.social.memory import forecast
from kinetiq.social.learning import permute
from kinetiq.social.audit import measure
from kinetiq.ferry.intent import encode, fingerprint
from .crossing_review import summary


def context(r, p, rig):
    i = (r["seq"] - 1) // 16
    spec = spec_for(r, p["blocks"][i], rig, study.read(TRUST / "execution")[0])
    box = study.read(HOME / "warm" / str(i) / "checkpoint.json")
    require(fingerprint(box) == r["history_sha256"], "Checkpoint")
    return spec, box["books"]


def result(spec, frames):
    x = summary(frames, spec)
    x["workers"] = sorted(
        set(x["workers"])
        | {a for e in frames for r in e["frame"]["notes"] if r[0] == "amended" for a in r[2:]}
    )
    x["timely"] = 8 - len(x["misses"])
    return x


def fork(spec, rig, books, frames, n, a, kind, choice=None):
    """Replay through n-1, vary one cause. Preserve all other same-tick actions."""
    arm = spec["arm"]
    world = Pier(spec["layout"], rig, spec["shock"])
    movie = []
    for tick in range(1, 121):
        original = frames[tick - 1]
        obs = world.begin(tick)
        if tick == n and kind == "drop":
            require(a in world.deals and not obs and not world.pending, "Bad release")
            world.drop(world.notices, "withdraw")
        picks = {}
        for key, raw in obs.items():
            if tick < n or (tick == n and key != a):
                picks[key] = original["picks"][key]
                continue
            memory = books[key] if arm[1] == "1" and not (tick == n and kind == "mask") else {}
            data = observation(world, key, raw, memory, spec["day"], arm[2] == "1")
            action = choice if tick == n and kind == "swap" else select(data)
            require(action in data["options"], "Illegal alternative")
            picks[key] = dict(view=data, key=action, twin=select(data), source="rules", fork=True)
        terms = world.proposal(picks)
        answers = world.replies()
        f = world.advance(obs, picks, terms, answers)
        if tick < n:
            require(f == original["frame"], "Nonidentical prefix")
        movie.append(dict(n=tick, picks=picks, frame=f, terms=terms, answers=answers))
    measure(movie, spec, rig)
    return movie


def sample(values):
    return (
        dict(
            count=len(values),
            mean=mean(values),
            p50=median(values),
            p95=sorted(values)[int(0.95 * (len(values) - 1))],
            maximum=max(values),
        )
        if values
        else dict(count=0)
    )


def loss_table(labels):
    return {
        k: dict(
            n=len(rows),
            observed=mean(r[0] for r in rows),
            **{
                label: dict(predicted=mean(r[i] for r in rows), brier=mean((r[i] - r[0]) ** 2 for r in rows))
                for i, label in enumerate(["empty", "past", "rotated"], 1)
            },
        )
        for k, rows in labels.items()
        if rows
    }


def analyze(root):
    d, p = inputs()
    rig = d["rig"]
    worlds = study.read(root / "results.json")["runs"]
    stats = defaultdict(Counter)
    labels = defaultdict(list)
    effects = []
    examples = {}
    durations = defaultdict(list)
    margins = []
    seen = Counter()
    changes = []
    closest = None
    for r in worlds:
        seq, arm = r["seq"], r["arm"]
        spec, books = context(r, p, rig)
        data = study.read(root / f"{seq}.json")
        frames = data["frames"]
        report = result(spec, frames)
        require(report["workers"] == r["helpers"] and report["arrivals"] == r["boarded"], "Outcomes")
        counter = stats[arm]
        counter["worlds"] += 1
        counter["users"] += len(data["users"])
        counter["settled"] += bool(data["paid"])
        counter["unboarded"] += sum(t is None for t in r["boarded"].values())
        counter["late_seconds"] += sum(
            max(0, (t or 121) - report["deadlines"][a]) for a, t in r["boarded"].items()
        )
        durations["world_seconds"].append(data["end"] - data["start"])
        margins.extend(m[0] for m in data["margins"])
        rotated = permute(books)
        for a in ACTORS:
            lesson = record(7, spec["scope"], a, frames, spec["layout"]["trips"])
            for field in ("selected", "match", "renew", "finish", "relief"):
                review = field in ("renew", "relief")
                event = frames[16 if review else 0]
                if lesson[field] is None or a not in event["picks"]:
                    seen[field] += 1
                    continue
                peer = lesson["peer"] if review else None
                predictions = [forecast(book, 7, 8, peer)[field] for book in ({}, books[a], rotated[a])]
                row = [lesson[field]] + [q["p"] for q in predictions]
                bucket = "new" if not predictions[1]["n"] else "1–2" if predictions[1]["n"] < 3 else "3+"
                for k in (field, field + " " + bucket):
                    labels[k].append(row)
        for f in frames:
            tick = f["n"]
            for note in f["frame"]["notes"]:
                counter[note[0]] += 1
                if note[0] == "amended":
                    examples.setdefault("amended", dict(seq=seq, n=17, a=frames[16]["terms"]["proposer"]))
                if note[0] == "regrip":
                    examples.setdefault("regrip", dict(seq=seq, n=17, a=frames[16]["terms"]["proposer"]))
            for a, v in sorted(f["answers"].items()):
                if not v["accept"] and v["eta"] > v["due"]:
                    examples.setdefault("refusal", dict(seq=seq, n=tick, a=a, eta=v["eta"], due=v["due"]))
            for a, pick in sorted(f["picks"].items()):
                view = pick["view"]
                counter[pick["source"]] += 1
                opts = view["options"]
                val = opts.get(pick["key"])
                if isinstance(val, dict):
                    val = val["board"] if a in report["workers"] else val["alone"]
                boarded = r["boarded"][a]
                if boarded and type(val) == int and pick["key"] not in ("shorten", "relief"):
                    durations["residual"].append(boarded - val)
                    durations["absolute"].append(abs(boarded - val))
                if tick == 17:
                    durations["warning"].append(view["last"] - 17)
                    if pick["source"] != "rules":
                        durations["service_ms"].append(pick["ms"])
                if pick["changed"]:
                    other = fork(spec, rig, books, frames, tick, a, "swap", pick["twin"])
                    alt = result(spec, other)
                    gain = report["timely"] - alt["timely"]
                    effects.append(
                        dict(
                            seq=seq,
                            n=tick,
                            a=a,
                            live=pick["key"],
                            alternative=pick["twin"],
                            delta=gain,
                            actual=report,
                            other=alt,
                        )
                    )
                    if gain:
                        examples.setdefault("gain" if gain > 0 else "harm", effects[-1])
                if arm[:2] == "U1" and tick in (1, 17, 36):
                    masked = dict(
                        view, estimates={k: v for k, v in forecast({}, 7, 8).items() if k != "revision"}
                    )
                    if select(masked) != pick["key"] or ("memory" not in examples and tick == 17):
                        other = fork(spec, rig, books, frames, tick, a, "mask")
                        next_pick = other[tick - 1]["picks"][a]
                        x = dict(
                            seq=seq,
                            n=tick,
                            a=a,
                            first=pick["key"],
                            second=next_pick["key"],
                            actual=report,
                            other=result(spec, other),
                        )
                        if x["first"] != x["second"]:
                            changes.append(x)
                            examples.setdefault("change", x)
                        if tick == 17:
                            examples.setdefault("memory", x)
        if "boundary" not in examples:
            for i in range(2, 35):
                if i in (16, 17, 18):
                    continue
                prev, now = [frames[j]["frame"]["light"] for j in (i - 2, i - 1)]
                if prev["status"] != "carry" or now["status"] != "carry" or prev["crew"] != now["crew"]:
                    continue
                if any(f["terms"] for f in frames[i - 2 : i]):
                    continue
                a = prev["crew"][0]
                first, second = [
                    result(spec, fork(spec, rig, books, frames, k, a, "drop")) for k in (i, i + 1)
                ]
                for key in sorted(prev["crew"]):
                    x = dict(seq=seq, n=i, a=key, actual=first, other=second)
                    gap = abs((first["arrivals"][key] or 121) - first["deadlines"][key])
                    if not closest or closest[0] > gap:
                        closest = (gap, x)
                    if key not in first["misses"] and key in second["misses"]:
                        examples["boundary"] = x
                        break
                if "boundary" in examples:
                    break
    if closest:
        examples["nearest"] = closest[1]
    return dict(
        stats=stats,
        labels=loss_table(labels),
        censored=seen,
        effects=effects,
        changes=changes,
        samples={k: sample(v) for k, v in durations.items()},
        examples=examples,
        min_margin=min(margins, default=None),
    )


def interval(xs):
    rand = Random(8008)
    boot = sorted(mean(rand.choices(xs, k=len(xs))) for _ in range(10000))
    return [mean(xs), boot[249], boot[9749]]


def learning(rows):
    index = {(r["seed"], r["day"], r["mode"]): r for r in rows}
    report = {}
    for mode in ("incremental", "reset", "frozen", "permuted"):
        group = [r for r in rows if r["mode"] == mode]
        post = [r for r in group if r["day"] > 4]
        report[mode] = {k: sum(r[k] for r in post) for k in ("timely", "helper_miss", "useful", "users")}
        report[mode]["by_day"] = [
            dict(
                day=n,
                loss=sample([x for r in group if r["day"] == n for x in r["loss"]]),
                timely=sum(r["timely"] for r in group if r["day"] == n),
            )
            for n in range(1, 9)
        ]
        if mode == "incremental":
            continue
        comparisons = {}
        for k in ("timely", "useful", "helper_miss", "users", "net"):

            def value(r):
                return r[k] if k != "net" else r["timely"] + r["useful"] - r["helper_miss"]

            comparisons[k] = interval(
                [
                    sum(value(index[s, n, "incremental"]) - value(index[s, n, mode]) for n in range(5, 9))
                    for s in range(4801, 4809)
                ]
            )
        report[mode]["post_contrasts"] = comparisons
        report[mode]["first_changes"] = [
            next(
                (
                    n
                    for n in range(5, 9)
                    if index[s, n, "incremental"]["choices"] != index[s, n, mode]["choices"]
                ),
                None,
            )
            for s in range(4801, 4809)
        ]
    return report


if __name__ == "__main__":
    report = analyze(HOME / "verified")
    report["learning"] = learning(study.read(HOME / "learning/results.json"))
    (HOME / "analysis.json").write_bytes(encode(report))
