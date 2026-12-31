"""Bounded relief at a supported stop on a fictional work route.

Seconds are relative to arrival at the support. Slack remains private to
the prospective helper. A rule may suppress an offer, never accept one.
"""

from dataclasses import asdict, dataclass

from .landing import lift


@dataclass(frozen=True)
class Stop:
    lead: int
    partner: int
    helper: int
    fatigue: int
    distance: int
    approach: int
    onward: int
    available: int
    due: int
    hard: bool
    open: bool
    willing: bool

    def __post_init__(self):
        ids = (self.lead, self.partner, self.helper)
        if len(set(ids)) != 3 or any(type(i) != int or not 0 <= i < 8 for i in ids):
            raise ValueError("crew")
        for name, maximum in {
            "fatigue": 40,
            "distance": 6000,
            "approach": 12,
            "onward": 45,
            "available": 120,
            "due": 180,
        }.items():
            v = getattr(self, name)
            if type(v) != int or not 0 < v <= maximum:
                raise ValueError(name)
        if (
            self.distance < 100
            or self.onward > self.available
            or any(type(v) != bool for v in (self.hard, self.open, self.willing))
        ):
            raise ValueError("schedule")


def assess(rig, stop):
    """A prospective offer includes approach, supported handoff, lift and onward travel."""
    traces = [
        lift(rig, [stop.lead, i], ["join", "join"], carry_mm=stop.distance)
        for i in (stop.partner, stop.helper)
    ]
    if traces[0]["status"] != "seated":
        raise ValueError("incumbent cannot carry")
    handover = stop.approach + 3
    occupied = handover + traces[1]["seconds"]
    return {
        "normal": stop.fatigue + traces[0]["seconds"],
        "occupied": occupied,
        "slack": stop.available - stop.onward - occupied,
        "capable": stop.open and traces[1]["status"] == "seated",
        "traces": traces,
        "handover": handover,
    }


def resolve(rig, stop, ask, answer, *, wait_only=False, withdraw=None):
    """The rack bears the load during negotiation. Withdrawal ends the trial on a cradle."""
    if (
        type(ask) != bool
        or type(wait_only) != bool
        or answer not in ("join", "decline", "defer", "missing")
    ):
        raise ValueError("invalid request")
    m = assess(rig, stop)
    permitted = m["capable"] and (not stop.hard or m["slack"] >= 0)
    offer = ask and permitted
    agree = offer and answer == "join"
    helped = agree and not wait_only
    delay = (m["handover"] if agree else 2) if offer else 0
    if withdraw is not None and not helped:
        raise ValueError("no accepted transfer")
    trace = m["traces"][int(helped)]
    leave = 0
    if helped:
        if withdraw is not None:
            trace = lift(
                rig,
                [stop.lead, stop.helper],
                ["join", "join"],
                carry_mm=stop.distance,
                interrupt=withdraw,
            )
        leave = delay + trace["seconds"]
    start = delay + (0 if helped else stop.fatigue)
    finish = start + trace["seconds"]
    arrival = leave + stop.onward
    late = max(0, arrival - stop.available)
    if late and stop.hard:
        raise ValueError("return exceeds deadline")
    return {
        "asked": offer and not wait_only,
        "answer": answer if offer and not wait_only else "none",
        "helped": helped,
        "delay": delay,
        "start": start,
        "finish": finish,
        "leave": leave,
        "arrival": arrival,
        "late": late,
        "timely": finish <= stop.due and trace["status"] == "seated",
        "trace": trace,
    }


def matched(rig, seed, index):
    import random

    if type(seed) != int or seed < 0 or type(index) != int or index not in (0, 1):
        raise ValueError("sample")
    rng = random.Random(12000000 + 2 * seed + index)
    stop = Stop(
        *rng.sample(range(8), 3),
        rng.randint(5, 25),
        rng.randrange(1200, 3001, 300),
        rng.randint(2, 6),
        rng.randint(6, 14),
        rng.randint(17, 48),
        rng.randint(19, 39),
        rng.randrange(4) == 0,
        rng.randrange(12) != 0,
        rng.randrange(5) != 0,
    )
    m = assess(rig, stop)
    request = stop.fatigue > 9
    vote = "join" if stop.willing else "decline"
    records = {}
    for label in ("original", "relief", "silence", "wait", "reserve"):
        ask = request and (
            label in ("relief", "wait") or label == "reserve" and m["slack"] >= 0
        )
        records[label] = resolve(rig, stop, ask, vote, wait_only=label == "wait")
    return {"seed": seed, "index": index, "stop": asdict(stop), "outcomes": records}
