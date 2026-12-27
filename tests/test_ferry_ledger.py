from shutil import copyfile
import sqlite3

import pytest

from kinetiq.ferry.ledger import Trial, fingerprint


@pytest.fixture
def vault(tmp_path):
    t = Trial.create(tmp_path/"edition", tmp_path/"trust", "ABC", {"stock": 1})
    yield t
    t.close()


def authorize(t, n=1):
    effect = {"crew": ["A","B"], "id": "unit1"}
    actions = {a: dict(kind="work", effect=fingerprint(effect)) for a in "AB"}
    event = dict(n=n, actions=actions, effect=effect)
    return event, {a:t.permit(t.session(a), "work", item, n) for a,item in actions.items()}


def test_independent_sessions(vault, tmp_path):
    t = vault
    ev, signed = authorize(t)
    read = t.session("A", ())
    with pytest.raises(PermissionError):
        t.permit(read, "work", ev["actions"]["A"], 1)
    with pytest.raises(PermissionError):
        t.append(ev, {"A": signed["B"], "B": signed["B"]}, {})
    other = Trial(t.path, tmp_path/"trust")
    with pytest.raises(PermissionError):
        other.append(ev, signed, {})
    t.revoke(t.sessions[signed["B"]["body"]["session"]])
    with pytest.raises(PermissionError):
        t.append(ev, signed, {})
    t.append(*authorize(t), {"B":"marker"}, snapshot={"count":1})
    with pytest.raises(PermissionError):
        other.append(*authorize(other), {})
    other.close()
    with pytest.raises(PermissionError):
        t.append(*authorize(t, 2), {})
    t.verify()
    assert t.n == 1


def test_receipt_rollback(vault, tmp_path):
    t = vault
    copyfile(t.path/"world", tmp_path/"old")
    ev, signed = authorize(t)
    def crash(where):
        if where == "before_ack":
            raise InterruptedError
    with pytest.raises(InterruptedError):
        t.append(ev, signed, {}, failure=crash)
    t.verify()
    assert t.n == 0
    t.append(ev, signed, {})
    t.close()
    copyfile(tmp_path/"old", t.path/"world")
    with pytest.raises(PermissionError):
        Trial(t.path, tmp_path/"trust")


@pytest.mark.parametrize("attack", ["UPDATE effects SET receipt='x'", "UPDATE journal SET actor='C'",
                                    "UPDATE checkpoints SET snapshot='{}'", "DELETE FROM permits"])
def test_tamper(vault, tmp_path, attack):
    t = vault
    t.append(*authorize(t), {"A":"canary"}, snapshot={"state":1})
    t.close()
    with sqlite3.connect(t.path/"world") as db:
        db.execute(attack)
    with pytest.raises(ValueError):
        Trial(t.path,tmp_path/"trust")


def test_wrong_issuer_and_expiry(vault, monkeypatch):
    t = vault
    e,p = authorize(t)
    with pytest.raises(PermissionError):
        t.append(e, {"A":p["A"]}, {})
    monkeypatch.setattr("time.time", lambda:t.deadline+2)
    with pytest.raises(PermissionError):
        t.append(e,p,{})
    assert t.n == 0
