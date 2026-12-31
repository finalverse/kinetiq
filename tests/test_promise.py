from dataclasses import replace

import pytest

from kinetiq.promise import Stop, assess, matched, resolve


@pytest.fixture
def rig():
    return {
        "bodies": [
            {
                "form": str(i),
                "grips": [{"palm": [0.34, 1.06, 0.24]}, {"palm": [-0.34, 1.06, 0.24]}],
            }
            for i in range(8)
        ]
    }


s = Stop(0, 1, 2, 15, 1800, 3, 12, 18, 30, False, True, True)


def test_booking(rig):
    assert assess(rig, s)["slack"] < 0
    assert not resolve(rig, replace(s, hard=True), True, "join")["asked"]
    assert resolve(rig, s, True, "join")["late"] > 0
    for v in ("decline", "defer", "missing"):
        assert resolve(rig, s, True, v)["leave"] == 0
    with pytest.raises(ValueError):
        replace(s, helper=1)
    with pytest.raises(ValueError):
        resolve(rig, s, True, "join", wait_only=True, withdraw=0)


def test_support(rig):
    r = resolve(rig, s, True, "join", withdraw=1)
    assert not r["timely"] and r["trace"]["events"][-1]["support"] == "cradle"
    assert not resolve(rig, replace(s, open=False), True, "join")["helped"]
    assert not resolve(rig, s, False, "join")["helped"]


def test_pair(rig):
    for i in range(48):
        for w in range(2):
            r = matched(rig, i, w)["outcomes"]
            assert r["original"] == r["silence"]
            assert r["relief"]["delay"] == r["wait"]["delay"]
            assert not r["reserve"]["late"]
