"""Independent motion counts plus authenticated controller and reducer replay."""

import json
from math import dist
from kinetiq.crossing.verify import require, sweep
from kinetiq.crossing.engine import GATE, BOARD, SOCKET, travel
from kinetiq.ferry.ledger import check, Trial
from kinetiq.ferry.intent import fingerprint
from . import study
from .vault import envelope, work, actions, TRUST
from .session import evening, ACTORS


def measure(frames, spec, rig):
    trips = spec["layout"]["trips"]
    old = {a: p["origin"] for a, p in trips.items()}
    prev = {"pos": [0, 1]}
    helpers = set()
    users = {}
    boarded = study.roster(None)
    queue = {}
    margins = []
    paid = amended = 0
    counters = {k: study.roster(0) for k in study.COUNTERS}
    for n, event in enumerate(frames, 1):
        f = event["frame"]
        l = f["light"]
        for a, r in event["picks"].items():
            if r["source"] != "rules":
                require(n == 17 and not counters["calls"][a], "Duplicate call")
                for field, v in zip(
                    study.COUNTERS, [1, r["source"] == "live", r["changed"], r["source"] != "live"]
                ):
                    counters[field][a] += int(v)
        if f["contact"]:
            margins.append([sweep(old, prev, f, rig), n])
        for r in f["notes"]:
            if r[0] == "reserve":
                require(
                    len(set(r[2:])) == 2 and all(event["picks"][a]["key"] == "offer_" + r[1] for a in r[2:]),
                    "Pair",
                )
                helpers.update(r[2:])
            if r[0] == "amended":
                x = frames[16]["terms"]
                require(
                    n == 18
                    and not amended
                    and spec["arm"][2] == "1"
                    and x
                    and set(event["answers"]) == set(x["old"] + x["next"])
                    and all(v["accept"] and v["terms"] == fingerprint(x) for v in event["answers"].values()),
                    "Consent",
                )
                amended += 1
                helpers.update(x["next"])
            if r[0] == "settle":
                require(
                    not paid and l["pos"] == SOCKET[r[1]] and f["contact"] and prev["crew"] == l["owners"],
                    "Stock",
                )
                paid = n
        if n in (17, 18) and frames[16]["terms"]:
            require(prev["pos"] == l["pos"], "Unpaid exchange")
        require(l["paid"] == int(bool(paid)), "Unverified placement")
        offset = (spec["layout"]["tie"] + n - 1) % 8
        order = ACTORS[offset:] + ACTORS[:offset]
        waiting = [a for a in order if a in queue and not boarded[a]]
        expected = min(waiting, key=queue.get) if n >= 74 and waiting else None
        for a, (pos, body, side, at) in f["people"].items():
            trip = trips[a]
            require(body == trip["body"] and dist(old[a], pos) <= trip["speed"] + 0.000003, "Motion")
            if pos == GATE:
                queue.setdefault(a, n)
            if dist(pos, BOARD) <= 0.15 and not boarded[a]:
                require(expected == a, "Boarding")
                boarded[a] = n
            require(boarded[a] == at, "Time")
            if (
                paid
                and n > paid
                and a not in helpers
                and side == l["side"]
                and a not in users
                and 18 <= old[a][1] < 51
                and pos[1] > old[a][1]
                and dist(old[a], pos) > trip["speed"] * 0.47
            ):
                gain = travel(trip, old[a], side, side, None) - travel(trip, old[a], side, side, side)
                if gain > 0:
                    users[a] = [n, gain]
        if expected:
            require(boarded[expected] == n, "Idle gate")
        prev = l
        old = {a: v[0] for a, v in f["people"].items()}
    actual = {r[1]: [e["n"], r[2]] for e in frames for r in e["frame"]["notes"] if r[0] == "use"}
    require(users == actual, "Invalid route benefit")
    return dict(
        **counters, boarded=boarded, helpers=sorted(helpers), useful=bool(users), renegotiations=amended
    ), dict(paid=paid, users=users, queue=queue, margins=margins)


def inspect(path, spec, rig, books):
    t = Trial(path, TRUST, readonly=True)
    try:
        require(t.spec["initial"] == envelope(spec, books) and t.actors == list(ACTORS), "Different history")
        proof = study.read(path / "proof.json")
        b = check(t.keys["access"], proof)
        require(
            b["world"] == t.world
            and b["head"] == t.head
            and b["spec"] == fingerprint(t.spec)
            and b["end"] >= b["start"],
            "Proof",
        )
        events = list(t.events())
        frames = []
        pending = None
        for event in events[:-1]:
            data = event["data"]
            if event["phase"] == "assent":
                require(
                    not pending and data["n"] == len(frames) + 1 and event["actions"] == actions(data),
                    "Missing assent",
                )
                pending = data
                continue
            require(event["phase"] == "steps" and data, "Phase")
            effect = None
            for f in data:
                require(f["n"] == len(frames) + 1, "Order")
                if f["picks"] or f["answers"]:
                    require(
                        pending == {k: f[k] for k in ("n", "picks", "terms", "answers")}, "Stale prediction"
                    )
                else:
                    require(pending is None, "Unused permission")
                pending = None
                frames.append(f)
                if any(r[0] == "settle" for r in f["frame"]["notes"]):
                    effect = work(f, rig)
            require(event.get("effect") == effect, "Charge")
        require(len(frames) == 120 and not pending, "Incomplete")
        calls = set()

        def recorded(a, raw):
            require(a not in calls, "Repeat")
            calls.add(a)
            marker, at = study.read(path / ("call-" + a))
            require(marker == fingerprint(json.loads(raw)) and b["start"] <= at / 1e9 <= b["end"], "Request")
            r = frames[16]["picks"][a]
            require(
                check(t.keys["access"], study.read(path / ("receipt-" + a)))
                == [t.world, a, marker, r["source"], r["proposed"], r["ms"]],
                "Provider receipt",
            )
            return r["source"], r["proposed"], r["ms"]

        replay, lessons = evening(spec, rig, books, recorded)
        for n in (60, 120):
            active = sum(not p[3] for p in replay[n - 1]["frame"]["people"].values())
            replay[n - 1]["native"] = [n // 60, 8, active, 832, 0, 0]
        require(
            {f.name for f in path.glob("receipt-*")} == {"receipt-" + a for a in calls}
            and {f.name for f in path.glob("call-*")} == {"call-" + a for a in calls}
            and replay == frames,
            "Replay",
        )
        require(
            events[-1]["phase"] == "memory"
            and events[-1]["data"] == {a: v["id"] for a, v in lessons.items()}
            and {a: json.loads(v) for a, v in t.db.execute("SELECT actor,item FROM journal")} == lessons,
            "History",
        )
        result, details = measure(frames, spec, rig)
        return (
            dict(
                **result,
                status="complete",
                integrity="checked",
                end_second=120,
                evidence_sha256=fingerprint(proof),
            ),
            dict(**details, start=b["start"], end=b["end"], frames=frames),
            lessons,
        )
    finally:
        t.close()
