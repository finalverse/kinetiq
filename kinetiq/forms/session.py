"""Simultaneous private choices and a single finite offer, followed by deterministic movement."""

import json
from kinetiq.crossing.engine import Crossing
from kinetiq.crossing.planner import guarded
from kinetiq.ferry.intent import encode, fingerprint
from kinetiq.social.session import blank, update, ACTORS
from kinetiq.social.memory import record, estimate
from kinetiq.social.policy import select, observation
from .river import River
from .contract import authorize, activate, binding

PROMPT = """Choose one ID for yourself. Reach the ferry by due, inclusive.
finish continues until review, leave takes the agreed exit, down stops the lift.
relief asks for replacement with two seconds of stationary support even if refused.
No one owes you a yes. Times assume unchanged traffic, renewal and no new queues.
Prefer timely useful work. Reply only with the JSON selection.
"""
__all__ = ["evening", "blank", "update", "ACTORS"]


def window(w, a, data):
    o = json.loads(w.observe(a))
    return dict(
        exit=data["exit"],
        finish=data["finish"],
        last=data["last"],
        offer_until=min(17, data["last"] - 2),
        lower=o["earliest"],
        unlit_margin=data["last"] - w.t,
        queue=data["queue"],
    )


def review(w, a, d, book, day, enabled):
    opts = {"finish": d["finish"], "leave": d["exit"], "down": None}
    d.update(options=opts)
    plan = None
    if enabled and w.light["status"] == "carry":
        plan, reasons = w.predict(a)
        d.update(blocker=next(iter(reasons), None) if not plan else None)
        if plan:
            opts["relief"] = plan["eta"][a]
            p = estimate(book, "service", 0.5, day)
            risk = min(0.4, 0.01 * (plan["done"] - w.t) + 0.1 * (plan["margin"] < 0.04))
            d.update(
                transfer=dict(
                    seconds=plan["steps"],
                    later=plan["later"],
                    margin=plan["margin"],
                    geometry=1.0,
                    pooled=round(p["p"] * (1 - risk), 5),
                )
            )
    return plan


def decision(d):
    if not d["review"] or "finish" not in d["options"]:
        return select(d)
    # Same historical risk discount, but evaluate the measured exit rather than +2 from here.
    renew = d["estimates"]["renew"]
    risk = (1 - renew["p"]) * 16 + renew["sd"] * 6
    exit_at = d["options"].get("relief", 121)
    if exit_at <= d["due"] and d["care"] >= 0.42 and d["finish"] + risk > d["due"]:
        return "relief"
    if d["finish"] + risk <= d["due"] + 3 * d["care"]:
        return "finish"
    return "leave" if d["exit"] < d["finish"] + risk else "finish"


def evening(spec, rig, books, choose=None, save=None, intervene=None, *, station=None):
    arm = spec["arm"]
    day = spec["day"]
    w = station if station is not None else River(spec["layout"], rig, spec["shock"])
    focal = ACTORS[int(fingerprint([spec["scope"], "visitor"])[:8], 16) % 8]
    prior = binding(str(spec["scope"]), focal)
    frames = []
    for n in range(1, 121):
        obs = Crossing.begin(w, n)
        if n == 1 and spec.get("form") == "opportunity":
            willing = w.layout["trips"][focal]["care"] < 0.9
            if willing:
                tx = authorize(prior, "echo", 1, n, "owner")
                current = activate(prior, tx, n, holding=focal in w.deals)
                w.forms[focal] = current["kind"]
                w.notices.append(["activate", focal, current["last"]])
            else:
                w.notices.append(["decline", focal])
        windows = {}
        for a in w.deals:
            d = observation(w, a, w.observe(a), books[a], day, False)
            windows[a] = window(w, a, d)
        early = arm in ("B", "C", "warning")
        call = (
            not w.reviewed
            and bool(w.deals)
            and (
                n == 17
                or (
                    early
                    and n < 17
                    and w.light["status"] == "carry"
                    and (n >= 10 or any(v["offer_until"] <= n + 3 for v in windows.values()))
                )
            )
        )
        if station is not None and early:
            call = station.review_now()
        if call:
            w.reviewed = True
            obs = {a: w.observe(a) for a in w.light["crew"]}
        picks = {}
        plans = {}
        for a, raw in obs.items():
            data = observation(w, a, raw, books[a], day, False)
            if w.forms[a] != "carrier":
                data["options"] = {k: v for k, v in data["options"].items() if not k.startswith("offer_")}
            if call and arm != "A":
                plans[a] = review(w, a, data, books[a], day, arm != "warning")
            baseline = select(data) if arm == "A" else decision(data)
            key = baseline
            source, ms = "rules", 0
            if call and arm == "C":
                source, key, ms = choose(a, encode(data))
                if source == "live":
                    if key not in data["options"]:
                        raise ValueError("Unlisted selection")
                elif source not in ("rejected", "deferred", "timeout", "unavailable") or key is not None:
                    raise ValueError("No receipt")
            proposal = key
            if not call:
                key = guarded(raw, key, True, json.loads(raw)["guard_exit"])
            if intervene:
                key = intervene(w, a, data, key)
            picks[a] = dict(
                key=key,
                proposed=proposal,
                twin=baseline,
                source=source,
                ms=ms,
                review=data["review"],
                view=data,
                evidence=fingerprint(books[a]),
                changed=source == "live" and key != baseline,
            )
        if n == 1 and spec.get("form") == "opportunity":
            picks[focal]["body_review"] = dict(
                prior=prior, choice="echo" if willing else "decline", grant=tx if willing else None
            )
        terms = None
        if call and all(p["key"] in ("finish", "relief") for p in picks.values()):
            terms = next((plans[a] for a in w.order() if a in picks and picks[a]["key"] == "relief"), None)
        if station is not None and terms:
            terms = station.intervention(terms)
        answers = w.replies()
        forecast = dict(n=n, picks=picks, terms=terms, answers=answers)
        if save:
            save("before", forecast)
        f = w.advance({} if call else obs, picks, terms, answers)
        event = dict(**forecast, frame=f, windows=windows)
        frames.append(event)
        if save:
            save("after", event)
    lessons = {a: record(day, spec["scope"], a, frames, spec["layout"]["trips"]) for a in ACTORS}
    if w.shift:
        useful = (
            w.steps > 0
            and w.light["owners"] == w.shift["next"]
            and any(r[0] == "use" for e in frames for r in e["frame"]["notes"])
        )
        for a in w.shift["eta"]:
            lessons[a].update(service=int(useful))
    if save:
        save("learn", lessons)
    return frames, lessons
