import pytest

from kinetiq import direct
from kinetiq.state import profile


def test_explain_and_lock():
    p, trace = direct.interpret("Smile and wave, cobalt")
    assert p["smile"] == .95 and p["wave"] == 1
    assert trace["changes"]["palette"] == ["jade", "cobalt"]
    with pytest.raises(PermissionError):
        direct.interpret("taller")
    assert direct.interpret("taller", locked=False)[0]["legs"] == .8
    for text in ("do not smile", "neutral and smile", "run script", "", "x"*321):
        with pytest.raises(ValueError):
            direct.interpret(text)


def test_remote_grant_and_retry():
    calls = []

    def adapter(text, schema, feedback):
        calls.append(feedback)
        return {"actions": ["wave"], "path": "bad"} if not feedback else {"actions": ["wave"]}

    with pytest.raises(PermissionError):
        direct.interpret("wave", model="remote", remote=adapter)
    assert not calls
    _, trace = direct.interpret("wave", model="remote", remote=adapter, allow_remote=True)
    assert trace["attempts"] == len(calls) == 2
    with pytest.raises(ValueError):
        direct.interpret("wave", model="remote", remote=lambda *_: {"actions": ["shell"]},
                         allow_remote=True)


def test_missing_cancel_and_approval(tmp_path):
    assert len(direct.discover(tmp_path)["missing"]) == 3
    with pytest.raises(InterruptedError):
        direct.rehearse(None, profile(), cancelled=lambda: True)
    with pytest.raises(PermissionError):
        direct.deliver(None, {"profile": profile()}, "stale", tmp_path/"test")
    assert not (tmp_path/"test").exists()
