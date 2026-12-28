"""Travel experiment. No source journal, reservation, local name or authority on the wire."""

from uuid import uuid4
from math import dist
from kinetiq.crossing.journey import Journey, commit
from kinetiq.crossing.verify import require
from kinetiq.crossing.engine import travel, route, walk, speed, GATE, BOARD
from kinetiq.crossing.planner import Delegate
from kinetiq.ferry.ledger import sign, check, Trial, exclusive
from kinetiq.ferry.world import scenario
from .vault import HOME, TRUST, encode, fingerprint
from . import study

CASES = ("absent", "informative", "known", "irrelevant", "expired", "invalidated")
TEXT = """Choose a permitted crossing for yourself before your inclusive deadline. Inspect costs 6 seconds then takes the fastest checked route. West is always safe to take directly. East only if verified. Prefer earliest arrival. Return one option ID.\n"""


def schedule(rig):
    return [
        dict(
            seed=seed,
            case=k,
            arm=arm,
            trip=dict(scenario(seed, rig)["trips"]["A"], body=seed % 2),
            delay=(0 if seed < 5803 else 48),
        )
        for seed in range(5801, 5805)
        for arm in ("U11", "H11")
        for k in CASES
    ]


def create_journey(root, s):
    # Same registry protocol with a layout-specific destination form.
    root.mkdir(mode=0o700)
    ids = {}
    for name, body in (("Pier", 1), ("Inlet", s["trip"]["body"])):
        key = uuid4().hex
        t = Trial.create(root / name, TRUST, [key, "neighbor"], dict(place=name, body=body), work=0)
        ids[name] = [t.world, key]
        t.close()
    desk = Trial.create(root / "registry", TRUST, [uuid4().hex], dict(editions=ids), work=0)
    desk.close()
    return Journey(root, TRUST)


def claim(s, j):
    src = j.editions["Pier"]
    kind = s["case"]
    return dict(
        metric="west-signal" if kind == "irrelevant" else "east-signal",
        unit="s",
        value=0 if kind == "invalidated" else s["delay"],
        geometry="berth/1" if kind == "invalidated" else "berth/2",
        issuer="public-observer",
        source=src.world,
        audience=j.editions["Inlet"].world,
        at=0,
        expires=2 if kind == "expired" else 9,
    )


def facts(s, j, blob, rig):
    src = j.editions["Pier"]
    evidence = list(src.events())[0]["data"]
    head = fingerprint(
        __import__("json").loads(src.db.execute("SELECT packet FROM events WHERE n=1").fetchone()[0])
    )
    require(evidence == claim(s, j) and bool(blob) == (s["case"] != "absent"), "Origin")
    state = "absent"
    if blob:
        v = check(src.keys["access"], blob)
        require(v == dict(evidence, evidence=head), "Corrupt measurement")
        state = (
            "expired"
            if v["expires"] <= 2
            else "invalidated"
            if v["geometry"] != "berth/2"
            else "irrelevant"
            if v["metric"] != "east-signal"
            else "valid"
        )
    trip = s["trip"]
    # A marked shortcut at this berth has 45 cm lateral clearance, including clothing.
    fits = rig["bodies"][trip["body"]]["span"] + 0.10 <= 0.45
    if s["case"] == "known":
        state = "known"
    known = state in ("known", "valid")
    w = 1 + travel(trip, trip["origin"], "west", None, None)
    e = 1 + travel(trip, trip["origin"], "east", None, "east")
    view = dict(
        local_display=s["delay"] if state == "known" else None,
        due=trip["deadline"],
        fits=fits,
        west=w,
        east_clear=e,
        inspection=6,
        opens=74,
        options={"west": max(74, w)},
    )
    if fits:
        if known:
            view["options"]["east"] = max(74, e + (s["delay"] if state == "known" else v["value"]))
        else:
            view["options"]["inspect"] = None
    return state, view


def journey(s, v, key):
    trip = s["trip"]
    require(key in v["options"] or key is None, "Out of scope")
    inspect = 6 if key == "inspect" else 0
    if not key:
        return dict(side=None, inspection=0, board=None, path=[])
    side = ("east" if v["east_clear"] + s["delay"] < v["west"] else "west") if inspect else key
    require(
        side == "west"
        or v["fits"]
        and (inspect or v["options"].get("east") == max(74, v["east_clear"] + s["delay"])),
        "Local validation",
    )
    pos = trip["origin"]
    nodes = route(pos, side, None)
    path = []
    board = None
    for n in range(1, 121):
        if n > inspect + (s["delay"] if side == "east" else 0):
            if nodes:
                pos = walk(pos, nodes[0], speed(trip, side, pos, "east"))
                if pos == nodes[0]:
                    nodes.pop(0)
            elif n >= 74:
                require(pos == GATE, "Missing gate")
                board = n
                pos = BOARD
        path.append(pos)
        if board:
            break
    return dict(side=side, inspection=inspect, board=board, path=path)


def rule(view):
    if "inspect" in view["options"]:
        return "inspect" if max(74, view["east_clear"] + 6) < view["west"] else "west"
    return min(view["options"], key=view["options"].get)


def run_one(root, s, rig, model):
    j = create_journey(root, s)
    src = j.editions["Pier"]
    commit(src, src.actors[0], "observe", claim(s, j), uuid4().hex)
    blob = (
        None if s["case"] == "absent" else sign(src.signers["access"], dict(claim(s, j), evidence=src.head))
    )
    ticket = j.depart("Inlet")
    j.close()
    j = Journey(root, TRUST)
    j.move("accept", ticket)
    j.close()
    j = Journey(root, TRUST)
    j.move("ack", ticket["nonce"])
    state, v = facts(s, j, blob, rig)
    if s["arm"] == "H11" and len(v["options"]) > 1:
        exclusive(root / "request", encode(fingerprint(v)))
        source, key = model.choose(encode(v), TEXT)
    else:
        source, key = "rules", rule(v)
    j.remember("Inlet", dict(spec=fingerprint(s), claim=blob, state=state, seen=v, choice=key, source=source))
    j.remember("Inlet", journey(s, v, key))
    ticket = j.depart("Pier")
    j.move("accept", ticket)
    j.move("ack", ticket["nonce"])
    j.close()


def inspect_one(root, s, rig):
    j = Journey(root, TRUST, readonly=True)
    try:
        require(j.state == dict(owner="Pier", pending=None, ack=None) and j.desk.n == 6, "Missing return")
        dst = j.editions["Inlet"]
        a, b = [e["data"] for e in dst.events()]
        state, v = facts(s, j, a["claim"], rig)
        require(
            dst.spec["initial"]["body"] == s["trip"]["body"]
            and a["seen"] == v
            and a["state"] == state
            and a["spec"] == fingerprint(s),
            "Incorrect input",
        )
        if s["arm"] == "H11" and len(v["options"]) > 1:
            require(
                study.read(root / "request") == fingerprint(v)
                and (a["source"] == "live") == bool(a["choice"]),
                "Request",
            )
        else:
            require(
                a["choice"] == rule(v) and a["source"] == "rules" and not (root / "request").exists(),
                "Controller",
            )
        require(journey(s, v, a["choice"]) == b, "Motion")
        return dict(
            seed=s["seed"],
            case=s["case"],
            arm=s["arm"],
            fits=v["fits"],
            status=state,
            source=a["source"],
            choice=a["choice"],
            inspection=b["inspection"],
            side=b["side"],
            board=b["board"],
            timely=int(bool(b["board"]) and b["board"] <= s["trip"]["deadline"]),
        )
    finally:
        j.close()


def series(rig, root=HOME / "berth", create=False):
    cases = schedule(rig)
    model = None
    if create:
        root.mkdir(mode=0o700)
        exclusive(root / "schedule.json", encode(cases))
        model = Delegate("../ai-gateway")
    require(study.read(root / "schedule.json") == cases, "Schedule")
    rows = []
    try:
        for i, s in enumerate(cases):
            path = root / str(i)
            if create:
                run_one(path, s, rig, model)
            rows.append(inspect_one(path, s, rig))
        if create:
            exclusive(root / "results.json", encode(rows))
        else:
            require(study.read(root / "results.json") == rows, "Transfer drift")
    finally:
        if model:
            model.close()
    return rows


if __name__ == "__main__":
    series(study.read(HOME / "rig.json"), create=True)
