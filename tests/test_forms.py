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


def fixtures():
    return dict(
        bodies=[
            dict(form=str(i), span=0.38, grips=[dict(error=0, palm=[x, 1.06, 0.24]) for x in (0.34, -0.34)])
            for i in range(8)
        ]
    )


def test_custody_moves_before_service():
    from kinetiq.forms.controls import demo

    frames = demo(fixtures())
    notes = [r[0] for e in frames for r in e["frame"]["notes"]]
    assert notes[:8] == ["reserve", "grip", "propose", "ground", "amended", "grip", "regrip", "resume"]
    assert "use" in notes and notes.count("settle") == 1
    assert min(e["frame"].get("margin", 1) for e in frames) >= 0
    at = next(i for i, e in enumerate(frames) if e["terms"])
    x = frames[at]["terms"]
    assert (
        frames[at]["frame"]["people"][x["incoming"]][0]
        != frames[at + 1]["frame"]["people"][x["incoming"]][0]
    )
    assert len(frames[at + 1]["answers"]) == 3


def test_blocked_and_refused(monkeypatch):
    from kinetiq.forms.controls import control, exercise
    from kinetiq.forms.session import evening, blank
    from kinetiq.forms.river import River

    rig = fixtures()
    s = control(rig)
    answer = River.replies
    for failure in ("late", "wrong", "silent", "closure", "decline"):

        def change(w):
            votes = answer(w)
            if votes:
                if failure == "late":
                    w.pending = dict(w.pending, by=w.t - 1)
                if failure == "closure":
                    w.closed = "east"
                if failure == "wrong":
                    votes["D"]["terms"] = "other"
                if failure == "silent":
                    return {}
                if failure == "decline":
                    votes["D"]["accept"] = False
            return votes

        monkeypatch.setattr(River, "replies", change)
        f, _ = evening(s, rig, blank(), intervene=exercise)
        assert any(e["terms"] for e in f)
        assert not any(r[0] == "amended" for e in f for r in e["frame"]["notes"])
    with pytest.raises(ValueError):
        vacate([0, 0], [0, 0], 1, 1)


def test_history_parity_and_placebo():
    from kinetiq.forms.session import evening, blank
    from kinetiq.social.session import evening as original
    from kinetiq.forms.controls import control

    rig = fixtures()
    s = dict(control(rig), arm="A")
    f, _ = evening(s, rig, blank())
    g, _ = original(dict(s, arm="U10"), rig, blank())
    assert [e["frame"]["people"] for e in f] == [e["frame"]["people"] for e in g]
    assert f == evening(dict(s, color="#123456"), rig, blank())[0]


def test_host_projection():
    from kinetiq.forms.recipe import appearance, preview_move
    from kinetiq.ferry.intent import fingerprint

    look = dict(
        schema="finalverse.avatar/1",
        family="echo",
        seed=23,
        height_cm=174,
        build_pct=90,
        color="#5234FA",
        edge="#55ABFF",
        greeting="wave",
        gait="calm",
        style="moss",
        hat="none",
    )
    assert appearance(dict(look, controller="other")) == look
    with pytest.raises(ValueError):
        appearance(dict(look, seed=True))
    args = (binding("pier", "T"), [1, 2, 3], [2, 3, 4], 1, "pin")

    def host(req):
        assert req["end"] == [2, 4, -3]
        return dict(request=fingerprint(req), clear=True)

    assert preview_move(*args, host) == "clear"
    assert preview_move(*args) == "unverified"
    assert preview_move(*args, lambda req: dict(request="old", clear=True)) == "unverified"


def test_role_change_and_recovery(tmp_path):
    from kinetiq.forms.dressing import change, recover, volunteer
    from kinetiq.ferry.ledger import Trial

    path, trust = tmp_path / "scene", tmp_path / "issuer"
    t = Trial.create(path, trust, ["X"], dict(promise="lamp"), work=0)
    initial = recover(t, "X")[0]
    tx = authorize(initial, "echo", 1, 3, "owner")
    change(t, t.session("X"), "stage", 1, tx)
    t.close()
    t = Trial(path, trust)
    s = t.session("X")
    with pytest.raises(ValueError):
        change(t, s, "activate", 3, tx, holding=True)
    c = change(t, s, "activate", 3, tx)
    assert change(t, s, "activate", 3, tx) == c and t.n == 2
    assert volunteer(c, 6, True, True) == "guide"
    assert volunteer(c, 6, True, False) == "refuse"
    assert t.spec["initial"]["promise"] == "lamp" and initial["stable_key"] == c["stable_key"]
    d = change(t, s, "suspend", 4)
    assert volunteer(d, 6, True, True) == "refuse"
    t.revoke(s)
    with pytest.raises(PermissionError):
        change(t, s, "stage", 5, authorize(d, "carrier", 3, 6, "owner"))
    t.close()
