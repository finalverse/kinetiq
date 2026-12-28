"""Authenticate, resimulate and independently count motion. No inference or authority writes."""

from math import dist
import json
from .engine import Crossing, travel, stance, swept, GATE, BOARD, SOCKET
from .trial import ACTORS, TRUST, Trial, study, inputs, specification, transition, mandate, snapshot
from .planner import decision
from kinetiq.ferry.ledger import check, exclusive
from kinetiq.ferry.intent import fingerprint, encode


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def sweep(old, prior, f, rig):
    light = f["light"]
    crew = light["crew"] or light["owners"]
    start, end = prior["pos"], light["pos"]
    require(len(crew) == 2 and len(f["contact"]) == 18 and dist(start, end) <= 0.650002, "Load")
    clear = []
    for i, a in enumerate(crew):
        pos, idx, *_ = f["people"][a]
        body = rig["bodies"][idx]
        require(dist(stance(i, end), pos) < 2e-6, "Stance")
        edge = (1.09 if light["side"] == "west" else 1.18) - 0.86 - body["span"] / 2 - 0.05
        clear.extend([edge, 0.34 - body["span"] / 2 - 0.05])
        palm = body["grips"][1 - i]["palm"]
        for j in range(9):
            c = [x + (y - x) * j / 8 for x, y in zip(start, end)]
            foot = stance(i, c)
            error = dist(
                [foot[0] - palm[0], foot[1] + palm[2], palm[1]], [c[0] + (2 * i - 1) * 0.52, c[1], 1.06]
            )
            require(error <= 0.05 and abs(error - f["contact"][9 * i + j]) < 2e-6, "Grip")
        for b, q in old.items():
            if b in crew:
                continue
            r = f["people"][b][0]
            clear.extend([swept(q, r, start, end) - 0.86, swept(q, r, old[a], pos) - 0.61])
    require(min(clear) >= -1e-6 and edge >= 0.01, "Proxy collision")
    return round(min(clear), 7)


def inspect(path, spec, rig, trust=TRUST, partial=False):
    t = Trial(path, trust, readonly=True)
    try:
        require(t.spec["initial"] == spec and t.actors == list(ACTORS), "Swapped edition")
        w = Crossing(spec["layout"], rig, spec["shock"])
        arm = spec["arm"]
        trips = spec["layout"]["trips"]
        old = {a: v["origin"] for a, v in trips.items()}
        markers = set()
        waiters = {}
        helpers = set()
        counts = {k: study.roster(0) for k in ("calls", "live", "changed", "guard_changes", "fallback")}
        boarded = study.roster(None)
        users = {}
        paid = 0
        movie = []
        sessions = {}
        prior = {"pos": [0, 1]}
        journals = {(a, n): json.loads(v) for a, n, v in t.db.execute("SELECT actor,n,item FROM journal")}
        for n, blob in t.db.execute("SELECT n,packet FROM events ORDER BY n"):
            packet = check(t.keys["access"], json.loads(blob))
            event = packet["event"]
            obs = w.begin(n)
            dec = event["decisions"]
            grants = event["grants"]
            require(set(grants) == {a for a, o in obs.items() if mandate(o)["route"]}, "Consent set")
            for a, r in dec.items():
                raw = obs[a]
                require(raw.decode() == journals.pop((a, n)), "Changed observation")
                if a in grants:
                    t.authorize(grants[a], a, "decide", mandate(raw), n, packet["at"], False)
                expected = decision(raw, arm, r["source"], r["proposal"], r["ms"], a in grants)
                require(expected == r, "Choice")
                if r["source"] != "rules":
                    marker = f"call-{n}-{a}"
                    markers.add(marker)
                    require(study.read(path / marker)[0] == fingerprint(mandate(raw)), "No request")
                    counts["calls"][a] += 1
                counts["live"][a] += int(r["source"] == "live")
                counts["changed"][a] += int(r["changed"])
                counts["guard_changes"][a] += int(r["guarded"])
            for a, token in [*grants.items(), *packet["approvals"].items()]:
                key = token["body"]["session"]
                require(sessions.setdefault(key, a) == a, "Shared identity")
            replay = transition(w, obs, dec, grants)
            if n % 60 == 0:
                active = sum(not x["arrived"] for x in w.people.values())
                replay["native"] = [n // 60, 8, active, 832, 0, 0]
            require(replay == event, "Nonreproducible state")
            if n % 20 == 0:
                require(packet["checkpoint"] == fingerprint(snapshot(w)), "Checkpoint")
            f = event["frame"]
            l = f["light"]
            if "effect" in event:
                require(
                    not paid
                    and l["pos"] == SOCKET[l["side"]]
                    and f["contact"]
                    and set(l["owners"]) <= helpers
                    and prior["crew"] == l["owners"],
                    "Placement",
                )
                paid = n
            require(l["paid"] == int(bool(paid)), "Stock")
            for note in f["notes"]:
                if note[0] == "reserve":
                    _, side, *pair = note
                    require(
                        len(set(pair)) == 2
                        and all(dec[a]["executed"] in ("offer_" + side, "short_" + side) for a in pair),
                        "Match",
                    )
                    helpers.update(pair)
            margin = sweep(old, prior, f, rig) if f["contact"] else None
            eligible = [a for a in w.order() if a in waiters and waiters[a] < n and not boarded[a]]
            expected_board = min(eligible, key=waiters.get) if n >= 74 and eligible else None
            for a, (pos, body, side, first) in f["people"].items():
                trip = trips[a]
                require(body == trip["body"] and dist(old[a], pos) <= trip["speed"] + 0.000003, "Motion")
                if pos == GATE:
                    waiters.setdefault(a, n)
                if not boarded[a] and dist(pos, BOARD) <= 0.15:
                    require(expected_board == a, "Gate capacity")
                    boarded[a] = n
                require(first == boarded[a], "Boarding")
                if (
                    paid
                    and paid < n
                    and a not in l["owners"]
                    and side == l["side"]
                    and a not in users
                    and 18 <= old[a][1] < 51
                    and pos[1] > old[a][1]
                    and dist(old[a], pos) > trip["speed"] * 0.47
                ):
                    gain = travel(trip, old[a], side, side, None) - travel(trip, old[a], side, side, side)
                    if gain > 0:
                        users[a] = [n, gain]
                require((users.get(a) or []) == w.people[a]["uses"], "Unsupported route benefit")
            if expected_board:
                require(boarded[expected_board] == n, "Idle queue")
            old = {a: r[0] for a, r in f["people"].items()}
            prior = l
            movie.append(dict(frame=f, decisions=dec, margin=margin))
        if partial:
            return t.n, paid
        require(
            t.n == 120 and not journals and markers == {p.name for p in path.glob("call-*")}, "Evidence gap"
        )
        proof = study.read(path / "proof.json")
        b = check(t.keys["access"], proof)
        require(
            b["scope"] == t.world
            and b["head"] == t.head
            and b["keys"] == t.spec["keys"]
            and b["spec"] == fingerprint(spec)
            and b["seq"] == spec["seq"],
            "Proof",
        )
        row = dict(
            **counts,
            boarded=boarded,
            helpers=sorted(helpers),
            useful=bool(users),
            evidence_sha256=fingerprint(proof),
            status="complete",
            end_second=120,
            integrity="checked",
        )
        return row, dict(frames=movie, paid=paid, users=users, queue=waiters, start=b["start"], end=b["end"])
    finally:
        t.close()


def verify(root, out):
    d, p = inputs()
    ledger = study.freeze(p)
    out.mkdir(mode=0o700)
    last = 0
    for row in ledger["runs"]:
        seq = row["seq"]
        source = root / "primary"
        spec = specification(row, d, p)
        result, movie = inspect(source / str(seq), spec, d["rig"])
        require(last <= movie["start"] <= movie["end"], "Order")
        last = movie["end"]
        row.update(result)
        require(row == study.read(source / f"row-{seq}.json"), "Slot disagreement")
        exclusive(out / f"{seq}.json", encode(movie))
    require(ledger == study.read(root / "primary/results.json"), "Ledger mismatch")
    exclusive(out / "verified.json", encode(ledger))
    exclusive(out / "score.json", encode(study.score(p, ledger)))
