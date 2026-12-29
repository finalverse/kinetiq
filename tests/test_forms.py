"""Contracts for the opening failure and fresh embodied editions."""

import pytest
from kinetiq.forms.contract import recipe, check_action, binding, authorize, activate
from kinetiq.forms.planner import vacate
from kinetiq.crossing.engine import swept


def test_occupied_grip():
    start = [0.774328, 4.301044]
    lamp = [1.634328, 4.541044]
    target = [1.532559, 5.28726]
    assert swept(start, target, lamp, lamp) == pytest.approx(0.535507, abs=1e-6)
    outward = vacate(start, lamp, 0, 1.244)
    assert swept(start, outward, lamp, lamp) >= 0.87 and outward[0] < start[0]


def test_one_life():
    current = binding("river", "visit")
    assert check_action(recipe("carrier"), "carry")["ok"]
    assert not check_action(recipe("echo"), "carry")["ok"]
    assert not check_action(recipe("rooted"), "approach")["ok"]
    assert check_action(recipe("porter"), "couple", load=3)["ok"]
    assert not check_action(recipe("porter"), "couple", load=40)["ok"]
    tx = authorize(current, "echo", 1, 10, "owner")
    with pytest.raises(ValueError):
        activate(current, tx, 10, holding=True)
    nxt = activate(current, tx, 10, holding=False)
    assert nxt["stable_key"] == current["stable_key"] and nxt["revision"] == 2
    assert activate(nxt, tx, 11, holding=False) == nxt
    with pytest.raises(ValueError):
        activate(binding("other", "visit"), tx, 10, holding=False)
