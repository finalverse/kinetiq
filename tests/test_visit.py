from copy import deepcopy

import pytest

from kinetiq.shared import bodies
from kinetiq.visit import Dock


def test_a_claim_is_read_and_opens_nothing():
    here, there = Dock("landing", "fore_and_aft"), Dock("northlight", "short_switch")
    body = bodies()[0]
    here.admit("w", body)
    for _ in range(9):
        here.record("w", {"outcome": "seated"})
    assert here.limits("w")["cleared"]
    claim = here.leave("w")
    assert here.people() == [] and claim["seated"] == 9
    limits = there.admit("w", body, claim)
    # The method stays with the person. The clearance does not.
    assert limits["method"] == "fore_and_aft" and not limits["cleared"]
    there.record("w", {"outcome": "refused"})
    there.record("w", {"outcome": "spilled"})
    assert not there.limits("w")["cleared"]
    there.record("w", {"outcome": "seated"})
    assert there.limits("w")["cleared"] and here.people() == []


def test_a_boast_changes_no_limit():
    body = bodies()[7]
    a, b = Dock("a", "fore_and_aft"), Dock("b", "fore_and_aft")
    a.admit("w", body)
    claim = a.leave("w")
    boast = deepcopy(claim) | {"trials": 10**6, "seated": 10**6}
    assert b.admit("w", body, boast) == Dock("c", "fore_and_aft").admit("w", body)
    with pytest.raises(ValueError, match="Another body"):
        Dock("d", "fore_and_aft").admit("w", bodies()[1], claim)
    for bad in (claim | {"kilograms": 90}, claim | {"body": "0" * 64}, claim | {"method": "flight"}, {}):
        with pytest.raises(ValueError):
            Dock("e", "fore_and_aft").admit("w", body, bad)
    with pytest.raises(ValueError, match="Already here"):
        b.admit("w", body, claim)


def test_a_changed_arm_with_another_hand_needs_a_new_plan():
    dock, (a, b) = Dock("landing", "fore_and_aft"), bodies()[2:4]
    dock.admit("a", a), dock.admit("b", b)
    dock.record("a", {"outcome": "seated"})
    key, terms = dock.propose("a", "b", 9)
    dock.accept("a", key), dock.accept("b", key)
    weaker = a | {"grip_n": a["grip_n"] / 2, "arm": a["arm"] * 0.9, "leg": a["leg"] * 0.85}
    before, after = dock.limits("a"), dock.measure("a", weaker)
    assert after["kilograms"] < before["kilograms"] and after["step"] < before["step"] and not after["cleared"]
    with pytest.raises(ValueError, match="Both must agree"):
        dock.lift(key)
    with pytest.raises(ValueError, match="No such"):
        dock.accept("b", key)
    again, new = dock.propose("a", "b", 9)
    assert again != key and new["step"] < terms["step"]
    dock.accept("a", again), dock.accept("b", again)
    assert dock.lift(again)["step"] == new["step"]


def test_an_agreement_is_for_one_pair_one_load_and_one_lift():
    dock = Dock("landing", "fore_and_aft")
    for name, body in zip("abc", bodies()[4:7]):
        dock.admit(name, body)
    key, _ = dock.propose("a", "b", 8)
    dock.accept("a", key)
    with pytest.raises(ValueError, match="Both must agree"):
        dock.lift(key)
    with pytest.raises(ValueError, match="No such"):
        dock.accept("c", key)
    other, heavier = dock.propose("a", "c", 8)[0], dock.propose("a", "b", 10)[0]
    assert len({key, other, heavier}) == 3
    dock.accept("b", key)
    with pytest.raises(ValueError, match="Both must agree"):
        dock.lift(other)
    assert dock.lift(key)["pair"] == ["a", "b"]
    with pytest.raises(ValueError, match="Both must agree"):
        dock.lift(key)
    dock.accept("a", heavier), dock.accept("b", heavier)
    dock.leave("b")
    with pytest.raises(ValueError, match="Both must agree"):
        dock.lift(heavier)
    with pytest.raises(ValueError, match="Not a load"):
        dock.propose("a", "c", 500)
