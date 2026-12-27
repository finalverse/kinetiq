from concurrent.futures import ThreadPoolExecutor
from threading import Event
from shutil import copytree, ignore_patterns
import sqlite3

import pytest

from kinetiq.ferry.intent import Observation, Option, encode
from kinetiq.ferry.ledger import Trial
from kinetiq.ferry.planner import request
from kinetiq.ferry.world import World, scenario


def test_late_response_after_turn():
    w = World(scenario(11, {}), {})
    # The fixture only exercises a pending reply across a revision change.
    for body in w.people.values():
        body["pos"] = [24, 1]
    old = w.begin(1)["A"]
    ready = Event()

    def delayed():
        assert ready.wait(5)
        return {"choose": "m0"}

    with ThreadPoolExecutor(max_workers=1) as pool:
        reply = pool.submit(delayed)
        w.step({})
        w.begin(2)
        current = w.see("A")
        ready.set()
        with pytest.raises(ValueError, match="Stale"):
            old.resolve(reply.result(), current.revision)
    assert not w.light["paid"]


def test_canary_stays_scoped_after_new_session(tmp_path):
    t = Trial.create(tmp_path / "local", tmp_path / "external", "AB", {"world": "test"})
    marker = "private-A-input-723"
    a, b = t.session("A"), t.session("B")
    target = {"kind": "decide", "choice": "decline"}
    public = {"n": 1, "actions": {"A": target}}
    ticket = t.permit(a, "decide", target, 1)
    t.append(public, {"A": ticket}, {"A": marker})
    t.revoke(a)
    fresh = t.session("A", ("decide",))
    with pytest.raises(PermissionError):
        t.permit(fresh, "export", target, 2)
    with pytest.raises(PermissionError):
        t.append(dict(public, n=2), {"A": t.permit(b, "decide", target, 2)}, {})
    other = Observation("other", 15, 0.3, (Option("wait", "here", 10),))
    assert marker.encode() not in encode([list(t.events()), request(other)])
    assert not t.db.execute("SELECT item FROM journal WHERE actor='B'").fetchall()
    t.close()


@pytest.mark.parametrize("attack", ["missing", "edition", "swapped", "missing_history"])
def test_issuer_substitution(tmp_path, attack):
    anchors = tmp_path / "issuer"
    path = tmp_path / "trial"
    t = Trial.create(path, anchors, "AB", {})
    t.append(dict(n=1, actions={}), {}, {})
    other = Trial.create(tmp_path / "other", anchors, "AB", {})
    if attack == "missing_history":
        with t.db:
            t.db.execute("DELETE FROM events")
    t.close()
    other.close()
    if attack == "missing":
        # Restore the entire trust directory except the progress database.
        # On Windows SQLite can retain the creation handle until collection.
        anchors = copytree(anchors, tmp_path / "incomplete", ignore=ignore_patterns("witness"))
        assert not (anchors / t.world / "witness").exists()
    if attack == "edition":
        (path / "edition").write_text(other.world)
    if attack == "swapped":
        (path / "spec.json").write_bytes((other.path / "spec.json").read_bytes())
        (path / "edition").write_text(other.world)
        # Even a complete copy must not verify under a different existing witness.
    for readonly in (True, False):
        with pytest.raises((PermissionError, ValueError, sqlite3.OperationalError)):
            Trial(path, anchors, readonly=readonly)
    if attack == "missing":
        assert not (anchors / t.world / "witness").exists()
