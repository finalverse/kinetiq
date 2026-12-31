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
