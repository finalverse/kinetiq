"""Identical fact boundary for deliberation, deterministic locomotion after selection."""

import json
from kinetiq.ferry.intent import encode, fingerprint
from kinetiq.crossing.planner import guarded
from .engine import Pier
from .policy import observation, select
from .memory import record, revise

ACTORS = "ABCDEFGH"


def blank():
    return {a: {} for a in ACTORS}


def evening(spec, rig, books, choose=None, save=None, intervene=None):
    arm = spec["arm"]
    day = spec["day"]
    w = Pier(spec["layout"], rig, spec["shock"])
    frames = []
    for n in range(1, 121):
        obs = w.begin(n)
        picks = {}
        for a, raw in obs.items():
            history = books[a] if arm[1] == "1" else {}
            data = observation(w, a, raw, history, day, arm[2] == "1")
            baseline = select(data)
            key = baseline
            delegated = arm[0] == "H" and n == 17
            source, ms = "rules", 0
            if delegated:
                source, key, ms = choose(a, encode(data))
                if source == "live":
                    if key not in data["options"]:
                        raise ValueError("Bad social response")
                elif source not in ("rejected", "deferred", "timeout", "unavailable") or key is not None:
                    raise ValueError("Missing receipt")
            proposal = key
            if n != 17:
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
                evidence=fingerprint(history),
                changed=source == "live" and key != baseline,
            )
        terms = w.proposal(picks)
        answers = w.replies()
        forecast = dict(n=n, picks=picks, terms=terms, answers=answers)
        if save:
            save("before", forecast)
        f = w.advance(obs, picks, terms, answers)
        event = dict(**forecast, frame=f)
        frames.append(event)
        if save:
            save("after", event)
    lessons = {a: record(day, spec["scope"], a, frames, spec["layout"]["trips"]) for a in ACTORS}
    if save:
        save("learn", lessons)
    return frames, lessons


def update(books, lessons):
    for a in ACTORS:
        revise(books[a], lessons[a])
