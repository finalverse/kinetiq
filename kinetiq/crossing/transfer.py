"""Private round trips. Only the registry binds the stable identity to local handles."""

import json
import time
from uuid import uuid4
from .journey import Journey, measurement, read_lesson, commit
from .trial import (
    ACTORS,
    HOME,
    Crossing,
    Delegate,
    Cell,
    inputs,
    decision,
    delegate,
    twin,
    mandate,
    scenario,
    transition,
    study,
    encode,
    exclusive,
    fingerprint,
)
from .verify import require, sweep

ROOT = HOME / "transfer"


def plan(rig):
    rows = []
    for seed in range(871, 875):
        layout = scenario(seed, rig)
        trips = layout["trips"]
        old = trips["A"]["body"]
        next(t for t in trips.values() if t["body"] == 0)["body"] = old
        trips["A"]["body"] = 0
        for arm in ("U1", "H1"):
            for case in ("none", "valid", "expired", "changed", "changed-none"):
                rows.append(dict(seed=seed, arm=arm, case=case, layout=layout))
    return rows


class Inlet(Crossing):
    def __init__(self, spec, rig, lesson):
        super().__init__(spec["layout"], rig, None)
        self.width = 2080 if spec["case"].startswith("changed") else 2180
        self.lesson = lesson

    def observe(self, a):
        data = json.loads(super().observe(a))
        if self.width == 2080:
            # New, narrower service rail excludes every paired lift. Pedestrians still fit.
            for k in ("offer_west", "short_west", "keep_west"):
                data["options"].pop(k, None)
            if "west" in data["grips"]:
                data["grips"]["west"] = ["turn", "turn"]
        if a == "A":
            data["west_mm"] = self.width
            if self.lesson == "valid" and self.t == 1:
                data["public_observation"] = {"west_mm": 2180, "age": 2, "expires_in": 6}
        return encode(data)


def bind(event, t):
    local = t.actors[0]
    if "effect" in event and "A" in event["effect"]["crew"]:
        effect = dict(event["effect"])
        effect["crew"] = [local if a == "A" else a for a in effect["crew"]]
        event["effect"] = effect
        for a in event["frame"]["light"]["owners"]:
            event["actions"][a]["effect"] = fingerprint(effect)
    if "A" in event["actions"]:
        event["actions"][local] = event["actions"].pop("A")
    return event


def play(j, spec, rig, status, model=None):
    t = j.editions["Inlet"]
    require(t.spec["initial"]["experiment"] == spec, "Destination setup")
    w = Inlet(spec, rig, status)
    replay = model is None
    sessions = {} if replay else {a: t.session(k) for a, k in zip(ACTORS, t.actors)}
    events = iter(t.events()) if replay else None
    if replay:
        times = {n: json.loads(v)["body"]["at"] for n, v in t.db.execute("SELECT n,packet FROM events")}
        saved = {(n, a): json.loads(v) for n, a, v in t.db.execute("SELECT n,actor,item FROM journal")}
    previous = {"pos": [0, 1]}
    movie = []
    for n in range(1, 121):
        old = {a: p["pos"] for a, p in w.people.items()}
        obs = w.begin(n)
        recorded = next(events) if replay else None
        decisions = {}
        grants = {}
        journals = {}
        for a, raw in obs.items():
            arm = spec["arm"] if a == "A" else "U1"
            local = t.actors[0] if a == "A" else a
            journals[local] = raw.decode()
            if mandate(raw)["route"]:
                if replay:
                    grants[a] = recorded["grants"][a]
                    t.authorize(grants[a], local, "decide", mandate(raw), n, times[n], False)
                else:
                    grants[a] = t.permit(sessions[a], "decide", mandate(raw), n)
                    t.authorize(grants[a], local, "decide", mandate(raw), n, int(time.time()), True)
            if replay:
                r = recorded["decisions"][a]
                source, key, ms = r["source"], r["proposal"], r["ms"]
                require(saved.pop((n, local)) == raw.decode(), "Journal mismatch")
                if source != "rules":
                    require(study.read(t.path / f"call-{n}") == fingerprint(mandate(raw)), "Wrong request")
            else:
                tic = time.monotonic()
                if arm == "H1" and delegate(raw):
                    exclusive(t.path / f"call-{n}", encode(fingerprint(mandate(raw))))
                    source, key = model.choose(raw)
                else:
                    source, key = "rules", twin(raw)
                ms = round(1000 * (time.monotonic() - tic), 3)
            decisions[a] = decision(raw, arm, source, key, ms, a in grants)
        event = bind(transition(w, obs, decisions, grants), t)
        frame = event["frame"]
        if frame["contact"]:
            sweep(old, previous, frame, rig)
        previous = frame["light"]
        if replay:
            require(recorded == event, "Transfer replay")
        else:
            permits = {
                k: t.permit(sessions["A" if k == t.actors[0] else k], v["kind"], v, n)
                for k, v in event["actions"].items()
            }
            with j.desk.locked():
                require(j.state["owner"] == "Inlet", "Inactive")
                t.append(event, permits, journals)
        movie.append(dict(frame=frame, decisions=decisions))
    if replay:
        require(not saved, "Extra journal")
    if not replay:
        for session in sessions.values():
            t.revoke(session)
    return movie


def trip(path, spec, rig, model):
    j = Journey.create(path, scenario=spec)
    src, dst = j.editions["Pier"], j.editions["Inlet"]
    secret = uuid4().hex
    share = spec["case"] not in ("none", "changed-none")
    commit(src, src.actors[0], "observe", dict(west_mm=2180, share=share), secret)
    proof = src.head
    blob = measurement(src, dst.world, 0, 2 if spec["case"] == "expired" else 8) if share else None
    ticket = j.depart("Inlet")
    who = j.identity
    j.close()
    j = Journey(path)
    j.move("accept", ticket)
    j.close()
    j = Journey(path)
    require(j.identity == who and j.state["owner"] == "Inlet", "Restore")
    j.move("ack", ticket["nonce"])
    src, dst = j.editions["Pier"], j.editions["Inlet"]
    geometry = "west/2" if spec["case"].startswith("changed") else "west/1"
    lesson = read_lesson(blob, src.keys["access"], src.world, dst.world, 2, geometry, proof)
    require(lesson == ("none" if not share else spec["case"]), "Lesson")
    with Cell(
        HOME / "host/cohort", src.world, [src.actors[0], fingerprint([src.world, "neighbor"])[:32]]
    ) as cell:
        for n in (1, 2):
            tick = cell.project(n, [(False, 0, 0), (True, n, 5)])
            commit(src, "neighbor", "tick", dict(native=tick, position=[n, 5]))
    play(j, spec, rig, lesson, model)
    j.remember("Inlet", dict(status=lesson, observation=blob, reference=proof if blob else None))
    back = j.depart("Pier")
    j.move("accept", back)
    j.move("ack", back["nonce"])
    j.remember("Pier", dict(home=True))
    j.close()
    j = Journey(path, readonly=True)
    src, dst = j.editions["Pier"], j.editions["Inlet"]
    require(j.identity == who and j.state["owner"] == "Pier" and dst.n == 121 and src.n == 4, "Return")
    movie = verify_roundtrip(j, spec, rig)
    require(secret not in str(list(dst.db.iterdump())) and secret not in str(movie), "Canary leak")
    j.close()
    exclusive(path / "movie.json", encode(movie))
    picks = [f["decisions"]["A"] for f in movie if "A" in f["decisions"]]
    return dict(
        seed=spec["seed"],
        arm=spec["arm"],
        case=spec["case"],
        lesson=lesson,
        moves=[r["executed"] for r in picks],
        calls=[r["source"] for r in picks if r["source"] != "rules"],
        contact=sum(
            bool(f["frame"]["contact"])
            and "A" in (f["frame"]["light"]["crew"] or f["frame"]["light"]["owners"])
            for f in movie
        ),
        board=movie[-1]["frame"]["people"]["A"][3],
    )


def verify_roundtrip(j, spec, rig):
    src, dst = j.editions["Pier"], j.editions["Inlet"]
    require(
        j.state == dict(owner="Pier", pending=None, ack=None) and dst.n == 121 and src.n == 4,
        "Incomplete return",
    )
    receipt = list(dst.events())[-1]["data"]
    observed, *peers, home = src.events()
    share = spec["case"] not in ("none", "changed-none")
    require(
        observed["data"] == dict(west_mm=2180, share=share)
        and home["data"] == dict(home=True)
        and [p["data"]["native"][:3] for p in peers] == [[1, 2, 1], [2, 2, 1]],
        "Pier history",
    )
    evidence = fingerprint(json.loads(src.db.execute("SELECT packet FROM events WHERE n=1").fetchone()[0]))
    lesson = read_lesson(
        receipt["observation"],
        src.keys["access"],
        src.world,
        dst.world,
        2,
        "west/2" if spec["case"].startswith("changed") else "west/1",
        evidence,
    )
    require(lesson == receipt["status"] == ("none" if not share else spec["case"]), "Evidence status")
    movie = play(j, spec, rig, lesson)
    calls = {
        f"call-{n}"
        for n, f in enumerate(movie, 1)
        for mandate_raw in [f["decisions"].get("A")]
        if mandate_raw and mandate_raw["source"] != "rules"
    }
    require(len(calls) <= 3 and set(calls) == {f.name for f in dst.path.glob("call-*")}, "Budget")
    return movie


def main():
    rig = inputs()[0]["rig"]
    rows = plan(rig)
    ROOT.mkdir(mode=0o700)
    exclusive(ROOT / "schedule.json", encode(rows))
    model = Delegate("../ai-gateway")
    try:
        out = []
        for i, spec in enumerate(rows, 1):
            if spec["arm"] == "H1":
                model.yield_capacity(lambda: False)
            result = trip(ROOT / str(i), spec, rig, model)
            print(i, result, flush=True)
            out.append(result)
        exclusive(ROOT / "results.json", encode(out))
    finally:
        model.close()


if __name__ == "__main__":
    main()
