"""Reconstruct KINETIQ 10 outcomes from signed traces and matched replay controls."""

from math import dist
from random import Random
from kinetiq.ferry.intent import fingerprint
from kinetiq.forms.audit import measure, inspect
from kinetiq.forms.session import blank
from kinetiq.crossing.verify import require
from kinetiq.reach import CONTROLS, STATIONS, execute, capability

FIELDS = (
    "requests",
    "accepted",
    "contact",
    "resumed",
    "sustained",
    "installed",
    "useful",
    "timely",
    "helpers_late",
    "bystanders_late",
    "original_late",
    "others_late",
    "withdrawals",
    "refused",
    "approach",
    "rescued_users",
)


def count(frames, spec, rig):
    result, details = measure(frames, spec, rig)
    trips = spec["layout"]["trips"]
    position = [0, 1]
    initial = set()
    consent = None
    moving = 0
    longest = 0
    loaded = 0
    boxes = []
    approach = withdrawals = refused = 0
    for i, e in enumerate(frames):
        f = e["frame"]
        lamp = f["light"]
        crew = lamp["crew"] or lamp["owners"]
        changed = dist(position, lamp["pos"]) > 1e-6
        require(not changed or len(f["contact"]) == 18, "Floating load")
        if f["contact"]:
            require(
                len(crew) == 2 and len(set(crew)) == 2 and max(f["contact"]) <= 0.05,
                "Discontinuous support",
            )
        if e["terms"]:
            x = e["terms"]
            who = x["incoming"]
            seat = x["next"].index(who)
            t = trips[who]
            reach = capability(rig, t["body"], 1 - seat, free=t["new_grip"], target=(0.346, 1.06, 0.24))
            require(reach == x["grip"] and reach["ok"], "Ineligible access")
            votes = frames[i + 1]["answers"]
            require(set(votes) == set(x["eta"]), "Missing vote")
            for a, v in votes.items():
                agent = trips[a]
                require(
                    v["terms"] == fingerprint(x)
                    and v["accept"] == (agent["care"] >= 0.42 and x["eta"][a] <= agent["deadline"]),
                    "Assent",
                )
            refused = int(not all(v["accept"] for v in votes.values()))
        for r in f["notes"]:
            if r[0] == "ground":
                x = frames[i - 1]["terms"]
                require(
                    x
                    and not changed
                    and f["after_status"] == "approach"
                    and f["after"] == x["next"]
                    and not refused,
                    "Rest before handoff",
                )
                consent = x
            if r[0] == "reserve" and not initial:
                initial = set(r[2:])
        if consent and crew == consent["next"]:
            if lamp["status"] == "approach":
                approach = 1
            if changed:
                loaded += 1
                moving += 1
                longest = max(longest, moving)
            else:
                moving = 0
        withdrawals += sum(p["key"] in ("leave", "down") for p in e["picks"].values())
        position = lamp["pos"]
        boxes.append(
            dict(
                t=i + 1,
                pos=position,
                people={a: r[0] for a, r in f["people"].items()},
                crew=crew,
                contact=max(f["contact"], default=None),
                state=f["after_status"],
                notes=f["notes"],
                margin=f.get("margin"),
                support="installed"
                if lamp["paid"]
                else "hands"
                if f["contact"] and f["after_status"] != "approach"
                else "pier",
            )
        )
    require(loaded == details["progress"], "Motion recount")
    missed = {a for a, v in result["boarded"].items() if not v or v > trips[a]["deadline"]}
    helpers = set(result["helpers"])
    users = details["users"]
    rescued = sum(
        t <= trips[a]["deadline"] < t + users[a][1] for a in users if (t := result["boarded"][a])
    )
    return dict(
        requests=result["requests"],
        accepted=result["accepted"],
        contact=result["reached_grip"],
        resumed=result["resumed"],
        sustained=int(longest >= 3),
        installed=result["replacement_installed"],
        useful=result["replacement_useful"],
        timely=8 - len(missed),
        helpers_late=len(missed & helpers),
        bystanders_late=len(missed - helpers),
        original_late=len(missed & initial),
        others_late=len(missed - initial),
        withdrawals=withdrawals,
        refused=refused,
        approach=approach,
        rescued_users=rescued,
        arrival=result["boarded"],
        users=users,
        steps=loaded,
        minimum_margin=min((x[0] for x in details["margins"]), default=None),
    ), boxes


def controls(frames, spec, rig):
    # Cold reconstruction for each alternative. The same scoped choices are
    # reused only against byte-identical observations. No extra inference.
    decisions = {a: p for f in frames for a, p in f["picks"].items() if p["source"] != "rules"}

    def reuse(a, raw):
        from kinetiq.ferry.intent import encode

        p = decisions[a]
        require(raw == encode(p["view"]), "Mismatched observation")
        return p["source"], p["proposed"], p["ms"]

    mark = next((i for i, f in enumerate(frames) if f["terms"]), None)
    if mark is None:
        return {}
    out = {}
    for c in CONTROLS:
        trial, _ = execute(spec, rig, blank(), reuse, control=c)
        require(
            trial[:mark] == frames[:mark] and trial[mark]["picks"] == frames[mark]["picks"],
            "Different opening",
        )
        require(not any(e["terms"] for e in trial), "Unexpected request")
        if c == "delay":
            for i in [mark, mark + 1]:
                for field in ["people", "light", "contact"]:
                    require(trial[i]["frame"][field] == frames[i]["frame"][field], "Mismatched wait")
        out[c] = count(trial, spec, rig)
    return out


def inspect_case(path, spec, rig, anchors):
    result, detail, _ = inspect(path, spec, rig, blank(), anchors=anchors, executor=execute)
    frames = detail["frames"]
    original, film = count(frames, spec, rig)
    twins = controls(frames, spec, rig)
    event = next((e for e in frames if e["terms"]), None)
    votes = frames[event["n"]]["answers"] if event else {}
    return dict(
        seed=spec["scope"],
        station=spec["station"],
        arm=spec["arm"],
        opening=fingerprint(spec["layout"]),
        outcome=original,
        terms=event and event["terms"],
        votes=votes,
        twin={c: twins[c][0] if c in twins else original for c in CONTROLS},
        receipt=result["evidence_sha256"],
        live=sum(result["live"].values()),
        fallback=sum(result["fallback"].values()),
        changed=sum(result["changed"].values()),
    ), dict(factual=film, **{k: v[1] for k, v in twins.items()})


def interval(values):
    rng = Random(10317)
    n = len(values)
    res = sorted(sum(rng.choices(values, k=n)) / n for _ in range(10000))
    return [round(v, 4) for v in (sum(values) / n, res[249], res[9749])]


def summarize(rows, seeds):
    table = {(x["seed"], x["station"], x["arm"]): x for x in rows}
    require(len(table) == len(rows) == len(seeds) * len(STATIONS) * 3, "Enrollment")
    arms = {}

    def totals(name, cells):
        arms[name] = {k: sum(x[k] for x in cells) for k in FIELDS}

    for name, a in zip(("original", "predictive", "model"), "ABC"):
        group = [x for x in rows if x["arm"] == a]
        totals(name, [x["outcome"] for x in group])
        if a != "A":
            for c in CONTROLS:
                totals(c if a == "B" else "model_" + c, [x["twin"][c] for x in group])
    paired = {}
    for a, b in [
        ("B", "A"),
        ("C", "B"),
        ("B", "silent"),
        ("B", "delay"),
        ("C", "silent"),
        ("C", "delay"),
    ]:
        series = []
        for seed in seeds:
            diff = 0
            for s in STATIONS:
                q = table[seed, s, a]
                require(len({table[seed, s, r]["opening"] for r in "ABC"}) == 1, "Mismatched schedule")
                alternate = q["twin"][b] if b in CONTROLS else table[seed, s, b]["outcome"]
                diff += q["outcome"]["timely"] - alternate["timely"]
            series.append(100 * diff / (8 * len(STATIONS)))
        paired[a + "-" + b] = interval(series)
    return dict(
        blocks=len(seeds),
        arms=arms,
        worlds=len(rows),
        live=sum(r["live"] for r in rows),
        changed=sum(r["changed"] for r in rows),
        fallback=sum(r["fallback"] for r in rows),
        paired_pp=paired,
    )
