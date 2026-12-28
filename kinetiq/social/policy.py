"""Shared observations and deterministic utility. A model may speak once at the early review."""

from math import dist, ceil
import json
from kinetiq.crossing.engine import stance, SOCKET, travel, rehearsal
from .memory import forecast

PROMPT = """Choose your own one social action ID. You are carrying a shared lamp. Board by due (inclusive).
finish continues until next review, keeping the chance of lighting the path. leave takes the agreed unlit exit.
down stops the lift. relief asks a third person to replace you after a two-second hold.
shorten offers a two-second exchange with an earlier release. Nobody must agree.
Times are optimistic seconds subject to traffic. Prefer finishing if safe, otherwise protect your deadline.
Return only the specified JSON selection.\n"""


def fit(body, side):
    return all(rehearsal(body, side, i, [0, 1], 1)["ok"] for i in (0, 1))


def remaining(w):
    l = w.light
    motion = ceil(dist(l["pos"], SOCKET[l["side"]]) / 0.65)
    approach = max(
        ceil(dist(w.people[a]["pos"], stance(i, l["pos"])) / w.layout["trips"][a]["speed"])
        for i, a in enumerate(l["crew"])
    )
    return {
        "approach": max(1, approach) + motion + 6,
        "grip": motion + 6 - l["age"],
        "carry": motion + 4,
        "align": 4 - l["age"],
        "install": 2 - l["age"],
    }[l["status"]]


def candidates(w, a):
    l = w.light
    i = l["crew"].index(a)
    found = []
    for b in w.order():
        q = w.people[b]
        if b in l["crew"] or q["queue"] or q["arrived"] or dist(l["pos"], q["pos"]) > 16:
            continue
        if not fit(w.rig["bodies"][q["body"]], l["side"]):
            continue
        steps = max(1, ceil(dist(q["pos"], stance(i, l["pos"])) / w.layout["trips"][b]["speed"]))
        if w.t + 2 + steps + 2 <= 36:
            found.append((steps, b))
    return sorted(found)


def observation(w, a, raw, book, day, enabled):
    d = json.loads(raw)
    p = w.people[a]
    t = w.layout["trips"][a]
    l = w.light
    active = a in w.deals
    peer = next((b for b in l["crew"] if b != a), None) if active else None
    pred = forecast(book, day, 8, peer)
    go = {k: o for k, o in d["options"].items() if k.startswith("go_")}
    fast = min(go, key=lambda k: (go[k]["eta"], k))
    no = go[fast]
    data = dict(
        now=w.t,
        due=t["deadline"],
        care=t["care"],
        queue=no["queue"],
        signals=len(d["mail"]),
        walk=no["eta"],
        last=no["last"],
        fast=fast,
        posted=w.closed,
        review=active,
        estimates={key: v for key, v in pred.items() if key != "revision"},
        options={},
    )
    if active:
        side = l["side"]
        i = l["crew"].index(a)
        # Both grips retain their actual side. The first walk is after settlement.
        work = remaining(w)
        home = travel(t, stance(i, SOCKET[side]), side, None, side)
        depart = go["go_" + side]
        data.update(
            exit=depart["eta"],
            last=depart["last"],
            side=side,
            grip=i,
            done=w.t + work - 1,
            finish=w.t + work + home,
            release=w.deals[a].release,
        )
        if w.t == 17:
            options = {"finish": data["finish"], "leave": data["exit"], "down": None}
            if enabled and l["status"] == "carry":
                options["shorten"] = min(w.t + 8, 35)
                possible = candidates(w, a)
                if possible:
                    data["approach"] = possible[0][0]
                    options["relief"] = data["exit"] + 2
            data["options"] = options
        else:
            data["options"] = {"keep_" + side: data["finish"], "go_" + side: data["exit"], "stop": None}
    else:
        data["options"] = {fast: no["eta"], "stop": None}
        for k, o in d["options"].items():
            if o["kind"] == "offer":
                data["options"][k] = dict(board=o["eta"] + 1, alone=o["unmatched"], work=o["effort"])
    return data


def select(d):
    opts = d["options"]
    est = d["estimates"]
    renew = est["renew"]["p"]
    due = d["due"]
    if d["review"]:
        if d["now"] == 17:
            risk = (1 - renew) * 16 + est["renew"]["sd"] * 6
            # If the unlit contingency is about to vanish, consider a
            # mutually acceptable transfer while there is still time.
            window = due - d["exit"]
            if "relief" in opts and 2 <= window <= risk + 5 and d["care"] < 0.94:
                return "relief"
            if "shorten" in opts and 9 <= window <= 15 and d["care"] < 0.52:
                return "shorten"
            if d["finish"] + risk <= due + 3 * d["care"]:
                return "finish"
            if "relief" in opts and d["exit"] + 2 <= due:
                return "relief"
            if "shorten" in opts and d["last"] >= 26 and d["finish"] <= due:
                return "shorten"
            return "leave" if d["exit"] < d["finish"] + risk else "finish"
        return ("keep_" if d["finish"] <= due or d["finish"] <= d["exit"] else "go_") + d["side"]

    def cost(v):
        return v + max(0, v - due) * 2 + 35 * (v > due)

    def score(k):
        o = opts[k]
        if not isinstance(o, dict):
            return cost(o)
        selected = est["selected"]["p"]
        reliable = renew * est["finish"]["p"]
        benefit = 44 * d["care"] * reliable
        conditional = cost(o["board"]) + 0.12 * o["work"] + 18 * (1 - renew) - benefit
        return selected * conditional + (1 - selected) * cost(o["alone"])

    return min((k for k in opts if k != "stop"), key=lambda k: (score(k), k))


def reply(w, terms, a):
    t = w.layout["trips"][a]
    seat = terms["next"].index(a) if a in terms["next"] else None
    s = terms["site"]
    if seat is None:
        eta = terms["exit_eta"]
    elif terms["kind"] == "shorten":
        eta = terms["until"] + travel(t, w.people[a]["pos"], s, None, None)
    else:
        eta = 19 + terms["steps"] + 2 + remaining(w) + travel(t, stance(seat, SOCKET[s]), s, None, s)
    return dict(eta=eta, due=t["deadline"], accept=eta <= t["deadline"] and t["care"] >= 0.42)
