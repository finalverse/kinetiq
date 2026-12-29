"""Presentation descriptors and pure checks. Admission belongs to the scoped ledger."""

from math import isfinite
from kinetiq.ferry.intent import fingerprint

# Support, footprint radius, functional reach, maximum supported load, signals.
KINDS = {
    "carrier": ("biped", 0.25, 0.44, 8, ["approach", "carry", "release", "point"]),
    "echo": ("flight", 0.19, 12, 0, ["approach", "inspect", "point", "guide"]),
    "rooted": ("anchor", 0.55, 4, 0, ["witness", "point"]),
    "porter": ("wheels", 0.45, 0.32, 15, ["approach", "couple", "release"]),
}


def recipe(kind):
    support, radius, reach, load, actions = KINDS[kind]
    form = dict(
        schema="kinetiq.form/1",
        kind=kind,
        support=support,
        axes="ENU",
        units="m",
        radius=radius,
        reach=reach,
        load=load,
        scale=1,
        topology="articulated" if kind == "carrier" else "rigid",
        signals=actions + ["greet", "refuse"],
        greeting="two pulses",
        surface={"porter": "coupler", "carrier": "palm"}.get(kind, "none"),
        perception="line of sight",
        payload="local:" + kind,
        fallback="suspend",
        provenance="synthetic",
    )
    return dict(form, revision=fingerprint(form))


def check_action(form, action, load=0, distance=0, visible=True, allowed=True):
    if form != recipe(form["kind"]) or any(
        type(v) not in (int, float) or not isfinite(v) or v < 0 for v in (load, distance)
    ):
        raise ValueError("Unknown form or invalid request")
    margin = form["reach"] - distance
    reason = (
        "scope"
        if not allowed
        else "capability"
        if action not in form["signals"]
        else "capacity"
        if load > form["load"]
        else "visibility"
        if not visible
        else "reach"
        if margin < 0
        else None
    )
    return dict(
        ok=not reason,
        reason=reason,
        reach_margin=margin,
        load_margin=form["load"] - load,
        revision=form["revision"],
        alternatives=[k for k in form["signals"] if k in ("guide", "witness", "refuse")] if allowed else [],
    )


def binding(edition, key):
    if not edition or not key:
        raise ValueError("Unbound")
    return dict(
        schema="kinetiq.binding/1",
        edition=edition,
        stable_key=key,
        revision=1,
        kind="carrier",
        edge="#55abff",
        greeting="two pulses",
    )


def authorize(current, kind, expected, tick, lease):
    if (
        lease != "owner"
        or current["revision"] != expected
        or kind not in KINDS
        or type(tick) != int
        or tick < 1
    ):
        raise ValueError("No authority")
    intent = dict(
        prior=fingerprint(current), kind=kind, form=recipe(kind)["revision"], at=tick, lease=lease
    )
    return dict(intent, id=fingerprint(intent))


def activate(current, tx, tick, *, holding):
    if current.get("last") == tx["id"]:
        return current
    if (
        holding
        or tick != tx["at"]
        or authorize(current, tx["kind"], current["revision"], tick, tx["lease"]) != tx
    ):
        raise ValueError("Stale grant or occupied grip")
    return dict(current, revision=current["revision"] + 1, kind=tx["kind"], last=tx["id"], suspended=False)
