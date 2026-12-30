"""Synthetic regression tests that need neither model downloads nor private evidence."""

from copy import deepcopy
import pytest
from kinetiq.reach import scenario, execute, capability
from kinetiq.reach_audit import count, controls, interval
from kinetiq.forms.session import blank
from kinetiq.forms.contract import binding, authorize, activate


@pytest.fixture
def rig():
    return dict(
        bodies=[
            dict(
                form=str(i),
                span=0.352,
                grips=[dict(palm=[x, 1.06, 0.24], error=0) for x in (0.34, -0.34)],
            )
            for i in range(8)
        ]
    )


def test_capability_is_not_identity(rig):
    assert capability(rig, 4, 0)["ok"]
    assert capability(rig, 4, 0, target=(0.346, 1.06, 0.24))["reason"] == "reach"
    assert capability(rig, 3, 1, target=(0.346, 1.06, 0.24))["ok"]
    assert capability(rig, 3, 1, target=(0.346, 1.60, 0.24))["reason"] == "contact"
    assert capability(rig, 3, 1, per_hand=8)["reason"] == "mass"
    assert capability(rig, 3, 1, free=False)["reason"] == "hand"
    assert not capability(rig, 3, 1, kind="echo")["ok"]
    owner = binding("home", "keeper")
    change = authorize(owner, "echo", 1, 11, "owner")
    with pytest.raises(ValueError):
        activate(owner, change, 11, holding=True)
    projected = activate(owner, change, 11, holding=False)
    assert all(projected[k] == owner[k] for k in ("stable_key", "edition", "edge", "greeting"))
    with pytest.raises(ValueError):
        activate(binding("other", "keeper"), change, 11, holding=False)


@pytest.mark.parametrize(
    "kw",
    [
        dict(index=-1),
        dict(index=True),
        dict(hand=2),
        dict(free=1),
        dict(per_hand=float("nan")),
        dict(target=(1, 1, float("inf"))),
    ],
)
def test_grip_schema(rig, kw):
    with pytest.raises(ValueError):
        capability(rig, **dict({"index": 0, "hand": 0}, **kw))


def test_single_layout_and_assignment_integrity(rig):
    spec = scenario(91119, "near", "predictive", rig)
    assert scenario(91119, "bend", "original", rig)["layout"] == spec["layout"]
    spec["layout"]["trips"]["A"]["deadline"] += 1
    with pytest.raises(ValueError):
        execute(spec, rig, blank())


def test_cooperation_controls_and_recount(rig):
    found = False
    for seed in range(91111, 91150):
        s = scenario(seed, "near", "predictive", rig)
        f, _ = execute(s, rig, blank())
        if not any(row["terms"] for row in f):
            continue
        found = True
        twins = controls(f, s, rig)
        assert set(twins) == {"silent", "delay"}
        assert all(x[0]["accepted"] == 0 for x in twins.values())
        altered = deepcopy(f)
        next(row["frame"] for row in altered if row["frame"]["contact"])["contact"][0] = 1.0
        with pytest.raises(ValueError):
            count(altered, s, rig)
        altered = deepcopy(f)
        first = next(row["answers"] for row in altered if row["answers"])
        v = next(iter(first.values()))
        v["accept"] = not v["accept"]
        with pytest.raises(ValueError):
            count(altered, s, rig)
        break
    assert found
    assert interval([0, 0]) == [0, 0, 0]
