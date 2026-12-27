import json
import sqlite3
from shutil import copyfile

import pytest

from kinetiq.ferry.intent import Observation, Option, rotation, utility
from kinetiq.ferry.legacy import migrate_copy
from kinetiq.residency import Harbor, Policy, ACTIONS, WORLDS


def test_two_scoped_choices():
    options = (Option("go", "east", 50), Option("offer", "east", 62, 5, 30))
    hasty, patient = (Observation("v1", d, 1, options) for d in (55, 80))
    assert hasty.resolve(utility(hasty), "v1").action == "go"
    assert patient.resolve(utility(patient), "v1").action == "offer"
    for bad in (dict(choose="m1", admin=True), {}, None, dict(choose="m9")):
        with pytest.raises(ValueError):
            patient.resolve(bad, "v1")
    with pytest.raises(ValueError):
        patient.resolve(utility(patient), "v2")
    assert [rotation(8, i+1)[0] for i in range(8)] == list(range(8))


def test_legacy_copy(tmp_path):
    policy = Policy(WORLDS, ACTIONS)
    src = tmp_path/"original"
    before = Harbor.create(src, policy, None, None).snapshot()
    copy, dest = tmp_path/"copy", tmp_path/"projection"
    copyfile(src, copy)
    receipt = migrate_copy(copy, dest, policy)
    assert receipt == json.loads(dest.read_bytes())
    assert all(before[k] == receipt[k] for k in ("revision", "state", "world"))
    assert src.read_bytes() == copy.read_bytes()
    assert "session" not in dest.read_text()
    with pytest.raises(PermissionError):
        migrate_copy(copy, dest, Policy(WORLDS, ["read"]))
    with sqlite3.connect(copy) as db:
        db.execute("UPDATE vault SET checksum=NULL")
    with pytest.raises(ValueError):
        migrate_copy(copy, dest, policy)
    assert Harbor(src, policy, None, None).snapshot() == before
