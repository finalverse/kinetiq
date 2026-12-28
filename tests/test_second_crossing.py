import json
from copy import deepcopy
import pytest
from kinetiq.ferry.world import scenario
from kinetiq.crossing.engine import Crossing, timing, swept, travel
from kinetiq.crossing.planner import guarded, twin, decision
from kinetiq.ferry.intent import encode


def pier(shock=None):
    rig = dict(
        bodies=[dict(span=0.32, grips=[dict(error=0, palm=[v, 1.06, 0.24]) for v in (0.34, -0.34)])] * 8,
        lamp={"mesh": "fixture"},
    )
    return Crossing(scenario(701, rig), rig, shock)


@pytest.mark.parametrize("offset", range(8))
def test_staged_mail(offset):
    w = pier()
    w.layout["tie"] = offset
    for n in range(1, 37):
        obs = w.begin(n)
        if n == 36:
            assert json.loads(obs["D"])["mail"] == [["C", 1, 36], ["E", 1, 36]]
        w.apply(obs, {k: ("ask" if k in "CE" else "go_loop") for k in obs} if n == 1 else {})
    assert not w.inbox["D"]


def test_inclusive():
    assert [timing(s, 30, 90, 0)["slack"] for s in (59, 60, 61)] == [1, 0, -1]
    assert timing(1, 6, 74, 2)["eta"] == 76
    assert swept([1, 0], [-1, 0], [0, 1], [0, -1]) == 0


def test_guard_only_with_prior_mandate():
    raw = encode(
        dict(
            deadline=90,
            guard_exit="go",
            options=dict(
                wait=dict(kind="wait", optimistic=91), stop=dict(kind="decline"), go=dict(kind="go", slack=0)
            ),
        )
    )
    assert guarded(raw, "wait", True, "go") == "go"
    assert guarded(raw, "wait", False, "go") == "wait"
    assert guarded(raw, "wait", True, None) == "wait"
    assert guarded(raw, "stop", True, "go") == "stop"
    assert guarded(raw.replace(b"91", b"90"), "wait", True, "go") == "wait"


def test_close_before_menu():
    w = pier("east")
    for n in range(1, 36):
        obs = w.begin(n)
        w.apply(obs, {"A": "offer_east", "H": "offer_east"} if n == 1 else {})
    assert w.deals and not w.lit
    other = deepcopy(w)
    other.shock = None
    obs = w.begin(36)
    assert not w.deals and "keep_east" not in json.loads(obs["A"])["options"]
    assert "go_east" not in json.loads(obs["H"])["options"]
    old = other.begin(36)
    other.apply(old, dict(A="go_loop", H="keep_east"))
    assert other.people["H"]["goal"] == "east" and not other.deals
    assert not other.light["paid"]


def test_unknowns_and_parity():
    w = pier()
    raw = w.begin(1)["C"]
    assert w.observe("C") == raw == encode(json.loads(raw))
    assert b"seed" not in raw and b"shock" not in raw
    d = decision(raw, "H0", "deferred", None, 1, True)
    assert d["executed"] is None and d["alternative"] == twin(raw)
    with pytest.raises(ValueError):
        decision(raw, "H0", "live", "spend", 0, False)
    p = w.people["C"]
    p["pos"] = [9, 53]
    modes = json.loads(w.observe("C"))["options"]
    assert [k for k in modes if k.startswith("go_")] == ["go_finish"]


def test_backtrack_and_revoke():
    w = pier()
    t = w.layout["trips"]["A"]
    assert travel(t, [9, 37], "west", "east", None) > travel(t, [9, 37], "east", "east", None)
    assert travel(t, [9, 16], "east", "east", None) > travel(t, [9, 16], "east", "east", "east")
    for n in range(1, 17):
        obs = w.begin(n)
        w.apply(obs, dict(A="offer_east", H="offer_east") if n == 1 else {})
    pos = w.people["A"]["pos"]
    obs = w.begin(17, revoked=["A"])
    f = w.apply(obs, {}, revoked=["A"])
    assert w.people["A"]["pos"] == pos and not f["contact"] and not w.light["paid"]


def test_final_queue():
    w = pier()
    w.t = 75
    for a in "AB":
        w.people[a].update(pos=[0, 77], queue=75)
    obs = w.begin(76)
    assert "A" not in obs and "B" not in obs and json.loads(obs["C"])["next"] is None
    w.apply(obs, {})
    assert sum(p["arrived"] == 76 for p in w.people.values()) == 1


def test_obstructed_carry_stops_before_impact():
    w = pier()
    for n in range(1, 17):
        obs = w.begin(n)
        w.apply(obs, dict(A="offer_east", H="offer_east") if n == 1 else {})
    assert w.light["status"] == "carry"
    w.people["D"]["pos"] = list(w.light["pos"])
    f = w.apply(w.begin(17), {})
    assert any(note[0] == "occupied" for note in f["notes"])
    assert not f["contact"] and not w.light["paid"] and not w.deals
