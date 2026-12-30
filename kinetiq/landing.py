"""Make Room. Bounded rigid panel and support transfers in fictional worksites."""

import math

from .reach import capability


def lift(rig, pair, votes, *, kilograms=8, carry_mm=3600, interrupt=None, free=True):
    """Report every support transition. A stopped load remains on a cradle."""
    if len(pair) != 2 or len(set(pair)) != 2 or len(votes) != 2:
        raise ValueError("two distinct carriers and independent votes required")
    if (
        not 0 < kilograms <= 40
        or not 100 <= carry_mm <= 30000
        or type(free) is not bool
    ):
        raise ValueError("invalid measured inputs")
    checks = [
        capability(rig, index, hand, per_hand=kilograms / 4, free=free)
        for index in pair
        for hand in (0, 1)
    ]
    events = []

    def emit(second, phase, holder, mm):
        events.append({"second": second, "phase": phase, "support": holder, "mm": mm})

    emit(0, "approach", "rack", 0)
    emit(2, "offer", "rack", 0)

    def result(reason):
        return {
            "checks": checks,
            "events": events,
            "status": reason,
            "seconds": events[-1]["second"],
        }

    if not all(x == "join" for x in votes):
        return result("declined")
    if not all(c["ok"] for c in checks):
        return result("capability")
    steps = math.ceil(carry_mm / (min(c["step"] for c in checks) * 1000))
    if interrupt is not None and (
        type(interrupt) is not int or not 0 <= interrupt <= steps
    ):
        raise ValueError("unknown cut")
    emit(4, "grip", "rack", 0)
    for step in range(steps + 1):
        mm = round(carry_mm * step / steps)
        emit(5 + step, "step" if step else "lift", "pair", mm)
        if step == interrupt:
            emit(6 + step, "lower", "cradle", mm)
            emit(7 + step, "release", "cradle", mm)
            return result("withdrawn")
    for j, phase in enumerate(
        ("align", "place", "secure", "release", "clear"), 6 + steps
    ):
        emit(j, phase, "pair" if phase == "align" else "bearings", carry_mm)
    return result("seated")


def window(rig, seed, window_id, controller):
    """Matched early/late request prefixes with helpers who have their own deadlines."""
    if controller not in ("original", "aware", "wait", "silence") or window_id not in (
        0,
        1,
    ):
        raise ValueError("unknown counterfactual")
    import random

    rng = random.Random(11_000_000 + 2 * seed + window_id)
    pair = rng.sample(range(8), 3)
    tired = rng.randrange(4, 22)
    slack = rng.randrange(4, 19)
    request = controller in ("aware", "wait") and tired > 9 and slack >= 9
    vote = rng.randrange(5) > 0 and slack > 10
    accepted = controller == "aware" and request and vote
    # The midpoint bearing takes full support before the original helper releases.
    start = lift(rig, pair[:2], ["join", "join"], carry_mm=1800)
    end = lift(
        rig,
        [pair[0], pair[2] if accepted else pair[1]],
        ["join", "join"],
        carry_mm=1800,
    )
    delay = 3 * request + 5 * (request and vote)
    time = start["seconds"] + end["seconds"] + delay + (0 if accepted else tired)
    due = rng.randint(43, 60)
    late = accepted and 5 + end["seconds"] > slack
    return {
        "seed": seed,
        "window": window_id,
        "controller": controller,
        "crew": pair,
        "request": controller == "aware" and request,
        "accepted": accepted,
        "delay": delay,
        "deadline": due,
        "helper_late": late,
        "finish": time,
        "service": time <= due and start["status"] == end["status"] == "seated",
        "support": [start, end],
    }
