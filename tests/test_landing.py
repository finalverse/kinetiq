import pytest

from kinetiq.landing import lift, window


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


def test_refusal(rig):
    for vote in ("decline", "defer", None):
        assert lift(rig, [0, 1], ["join", vote])["events"][-1]["support"] == "rack"
    with pytest.raises(ValueError):
        lift(rig, [1, 1], ["join"] * 2)
    assert lift(rig, [0, 1], ["join"] * 2, kilograms=36)["status"] == "capability"


def test_release(rig):
    for cut in range(7):
        r = lift(rig, [0, 1], ["join"] * 2, interrupt=cut)
        assert r["status"] == "withdrawn" and r["events"][-1]["support"] == "cradle"
    assert lift(rig, [0, 1], ["join"] * 2)["status"] == "seated"


def test_matched(rig):
    a, b = [window(rig, 37, 0, k) for k in ("aware", "wait")]
    assert a["crew"] == b["crew"] and a["deadline"] == b["deadline"]
