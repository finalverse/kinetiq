"""Appearance projections never transfer an owner, personal media, rights or simulation state."""

import re
from math import isfinite
from kinetiq.ferry.intent import fingerprint
from .contract import recipe

OPTIONS = dict(
    family=("human", "echo", "rooted"),
    greeting=("wave", "bow", "pulse"),
    gait=("calm", "brisk", "glide", "sway"),
    style=("linen", "moss", "ember"),
    hat=("none", "cap", "hood"),
)
LIMITS = dict(seed=(0, 2**32 - 1), height_cm=(135, 210), build_pct=(70, 140))


def appearance(data):
    if type(data) is not dict or data.get("schema") != "finalverse.avatar/1":
        raise ValueError("Unknown recipe")
    out = {"schema": data["schema"]}
    for name, choices in OPTIONS.items():
        if data.get(name) not in choices:
            raise ValueError(name)
        out[name] = data[name]
    for name, (lo, hi) in LIMITS.items():
        if type(data.get(name)) is not int or not lo <= data[name] <= hi:
            raise ValueError(name)
        out[name] = data[name]
    for name in ("color", "edge"):
        if type(data.get(name)) is not str or not re.fullmatch("#[0-9a-fA-F]{6}", data[name]):
            raise ValueError(name)
        out[name] = data[name]
    return out


def preview_move(current, start, end, tick, collision_pin, query=None):
    """Only answer a local geometry question. Live admission stays with the host."""
    form = recipe(current["kind"])

    def east_up_south(enu):
        if len(enu) != 3 or not all(type(v) in (float, int) and isfinite(v) for v in enu):
            raise ValueError("Invalid position")
        x, y, z = enu
        return [x, z, -y]

    req = dict(
        schema="kinetiq.motion/1",
        binding=fingerprint(current),
        form=form["revision"],
        tick=tick,
        collision=collision_pin,
        start=east_up_south(start),
        end=east_up_south(end),
        radius_m=form["radius"],
        axes="east-up-south",
    )
    if form["support"] == "anchor" and req["start"] != req["end"]:
        return "rooted"
    if query is None or not collision_pin:
        return "unverified"
    key = fingerprint(req)
    response = query(req)
    if not isinstance(response, dict) or response.get("request") != key:
        return "unverified"
    return "clear" if response.get("clear") is True else "blocked"
