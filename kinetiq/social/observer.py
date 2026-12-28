"""Opt-in public events for a local civilization observer."""

from .session import ACTORS

KINDS = {
    "reserve": "offered",
    "amended": "amended",
    "settle": "fulfilled",
    **{
        k: "released"
        for k in (
            "withdraw",
            "revoked",
            "occupied",
            "expired",
            "closure",
            "release",
            "obstruction",
            "collision",
        )
    },
}


def observe(frames, permissions):
    if set(permissions) != set(ACTORS) or not all(v is True for v in permissions.values()):
        return []
    return [
        dict(schema="social-observer/1", second=e["n"], kind=KINDS[note[0]])
        for e in frames
        for note in e["frame"]["notes"]
        if note[0] in KINDS
    ]


def consume(row):
    if (
        set(row) != {"schema", "second", "kind"}
        or row["schema"] != "social-observer/1"
        or type(row["second"]) is not int
        or not 1 <= row["second"] <= 120
        or row["kind"] not in KINDS.values()
    ):
        raise ValueError("Unexpected field or value")
    return row["kind"]
