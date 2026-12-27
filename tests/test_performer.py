"""No licensed weights required. Full model checks live in tools/bench_world.py."""
import json

import pytest
from jsonschema import Draft202012Validator

from kinetiq.state import PROFILE, STATE, identity_key, profile, validate
from kinetiq.agent import JobError, Session


def test_state_profile():
    for schema in (STATE, PROFILE):
        Draft202012Validator.check_schema(schema)
    default = profile()
    validate(PROFILE, json.loads(json.dumps(default)))
    for field, value in (("mix", -1), ("turn", 36), ("smile", float("nan")),
                         ("legs", True), ("seconds", .1), ("palette", "file:///"),
                         ("seed", -1), ("target", 2**31), ("path", "raw")):
        with pytest.raises(ValueError):
            profile(**{field: value})


def test_invariants():
    key = identity_key(profile())
    assert key == identity_key(profile(turn=30, wave=0, seconds=6, smile=.1, palette="ember"))
    assert key == identity_key(profile(target=5))
    assert key == identity_key(profile(seed=34, target=17, mix=1))
    assert key == identity_key(profile(target=17, mix=.32))
    assert identity_key(profile(mix=.4)) == identity_key(profile(seed=63, target=17, mix=.6))
    for change in (dict(shoulders=.3), dict(legs=.1), dict(mix=.4), dict(seed=20)):
        assert key != identity_key(profile(**change))


@pytest.mark.parametrize("phase", [-1, True, 1.1, float("inf")])
def test_mcp_checks_before_loading(tmp_path, phase):
    s = Session(tmp_path / "job")
    with pytest.raises(JobError) as err:
        s.call("perform", dict(profile=profile(), phase=phase))
    assert err.value.code == "invalid"
