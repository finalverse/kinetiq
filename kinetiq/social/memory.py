"""Edition-local observations. No global reputations or cross-edition actor IDs."""

from math import sqrt
from kinetiq.ferry.intent import fingerprint


def revise(events, event):
    if event["id"] in events:
        if event != events[event["id"]]:
            raise ValueError("Conflicting observation")
        return
    events[event["id"]] = event


def forget(events, partner):
    return {k: v for k, v in events.items() if v["peer"] != partner}


def estimate(events, field, prior, day, peer=None):
    eligible = [
        v
        for v in events.values()
        if v["day"] < day and day - v["day"] <= 12 and v.get(field) is not None and v["source"] == "direct"
    ]
    specific = [v for v in eligible if peer and v["peer"] == peer]
    personal = len(specific) >= 3
    mass, total = 3 * prior, 3
    for e in eligible:
        weight = 0.78 ** (day - 1 - e["day"]) * (2 if personal and e["peer"] == peer else 1)
        mass += weight * e[field]
        total += weight
    p = mass / total
    return dict(
        p=round(p, 5), sd=round(sqrt(p * (1 - p) / (total + 1)), 5), n=len(eligible), personal=personal
    )


def seats(candidates, stock=True):
    """Conditional on these public, eligible offers in arbitration order."""
    return {k: int(stock and len(candidates) > 1 and i < 2) for i, k in enumerate(candidates)}


def forecast(events, day, count, peer=None):
    both = estimate(events, "match", 0.8, day)
    # Marginalize unknown arbitration rank before simultaneous bids. All
    # candidates share the public upper bound, even with different histories.
    cap = 0 if count < 2 else 2 / count
    selection = estimate(events, "selected", cap, day)
    selection["p"] = min(int(100000 * cap) / 100000, selection["p"], both["p"])
    if count < 2:
        both["p"] = 0
    return dict(
        match=both,
        selected=selection,
        renew=estimate(events, "renew", 0.8, day, peer),
        relief=estimate(events, "relief", 0.1, day, peer),
        finish=estimate(events, "finish", 0.72, day),
        revision=fingerprint(events),
    )


def record(day, scope, actor, frames, trips):
    """Censor peer intention on external interruption. Only expose witnessed labels."""
    choice = frames[0]["picks"][actor]["key"]
    offered = choice.startswith("offer")
    joined = None
    side = choice.split("_")[-1]
    peer = None
    cause = renew = relief = None
    terms = None
    for n, f in enumerate(frames, 1):
        for note in f["frame"]["notes"]:
            tag = note[0]
            if tag == "reserve" and actor in note[2:]:
                joined = n
                peer = next(x for x in note[2:] if x != actor)
                terms = f["frame"]["deals"][actor]["release"]
            if (
                peer
                and actor in note[1:]
                and tag in ("occupied", "closure", "revoked", "expired", "obstruction", "collision")
            ):
                cause = tag
        if peer and n == 17 and peer in f["picks"]:
            key = f["picks"][peer]["key"]
            relief = int(key == "relief")
            if key in ("leave", "down"):
                renew = 0
        if peer and n == 36 and actor in f["picks"] and peer in f["picks"] and not cause:
            other = f["picks"][peer]["key"]
            if f["picks"][actor]["review"] and f["picks"][peer]["review"]:
                renew = int(other.startswith("keep"))
    final = frames[-1]["frame"]
    arrived = final["people"][actor][3]
    # A rejected bid cannot observe the other bids. Only label a public
    # pair when a same-site pair was actually announced.
    paired = any(r[0] == "reserve" and r[1] == side for r in frames[0]["frame"]["notes"])
    return dict(
        id=fingerprint([scope, actor, day]),
        source="direct",
        day=day,
        task="lamp",
        role="bidder" if offered else "walker",
        site=side,
        release=terms,
        peer=peer,
        match=int(paired) if offered else None,
        selected=int(bool(joined)) if offered else None,
        renew=renew,
        relief=relief,
        interruption=cause,
        delay=arrived - trips[actor]["deadline"] if arrived else None,
        finish=int(
            actor in final["light"]["owners"] and bool(arrived) and arrived <= trips[actor]["deadline"]
        )
        if joined
        else None,
    )


def correct(events, prior, replacement):
    """Owner-local correction with optimistic concurrency and the same audience."""
    key = prior["id"]
    if events.get(key) != prior or any(
        replacement.get(k) != prior[k] for k in ("day", "id", "peer", "source")
    ):
        raise ValueError("Stale correction or changed scope")
    events[key] = dict(replacement, supersedes=fingerprint(prior))
