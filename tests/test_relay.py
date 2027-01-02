"""Contracts for dry rehearsals, trial attribution and restart."""

import json
from copy import deepcopy
from dataclasses import replace

import pytest

from kinetiq.relay import Assignment, Resident, product_rate, run, verify
from kinetiq.relay.bench import Fixture
from kinetiq.relay.contact import episodes
from kinetiq.relay.service import digest
from kinetiq.relay.technique import (
    adapt,
    deterministic,
    observation,
    rehearse,
    remember,
    validate,
)
from kinetiq.relay.verify import panel

A, B = Resident("a", "short"), Resident("b", "tall")
JOB = Assignment("dev/0/pair", A, B, support=True)


def execute(task=JOB, bench=None, **options):
    record = run(task, bench or Fixture(), **options)
    assert verify(json.loads(json.dumps(record)))["reason"] == record["reason"]
    return record


def rehash(r):
    parent = digest(r["header"])
    for e in r["events"]:
        e["parent"] = parent
        e.pop("id")
        e["id"] = parent = digest(e)


@pytest.mark.parametrize("phase", ["rest", "accept", "finished"])
def test_once(phase):
    class Count(Fixture):
        def __init__(self):
            self.calls = []

        def trial(self, stage, task, fit, reserve):
            self.calls.append((stage, fit["actor"]))
            return super().trial(stage, task, fit, reserve)

    b = Count()
    record = execute(bench=b, until=None if phase == "finished" else phase)
    assert execute(bench=b, checkpoint=json.loads(json.dumps(record))) == execute()
    assert b.calls == [("haul", "a"), ("lift", "b")]
    with pytest.raises(ValueError):
        execute(replace(JOB, mass_g=21000), checkpoint=record)


@pytest.mark.parametrize(
    "changes,stop",
    [
        ({"partner": None}, "absent"),
        ({"partner": replace(B, agrees=False)}, "declined"),
        ({"partner": replace(B, reserve=0.08)}, "declined"),
        ({"partner": replace(B, appointment_s=8)}, "declined"),
        ({"partner": replace(B, body="no-fit")}, "lift_failed"),
        ({"lead": replace(A, body="no-fit")}, "haul_failed"),
        ({"partner": replace(B, reserve=0.16), "rehearsal_s": 12}, "unavailable"),
        ({"withdraw_at_rest": True}, "withdrawn"),
        ({"support": None}, "no_transfer"),
        ({"support": False}, "no_transfer"),
    ],
)
def test_both_participants_can_stop(changes, stop):
    r = execute(replace(JOB, **changes))
    assert r["reason"] == stop and not r["success"]
    assert "lift" not in {e["kind"] for e in r["events"]}
    if stop in ("declined", "absent"):
        assert r["seconds"] == 2


def test_actual_failed_work_and_return_are_charged():
    class Stall(Fixture):
        def trial(self, stage, task, fit, reserve):
            return dict(
                super().trial(stage, task, fit, reserve), done=False, seconds=91
            )

    r = execute(bench=Stall())
    assert r["seconds"] == 101 and r["late"] == {"a": 11, "b": 11}
    assert r["labor_s"] == 202 and not r["success"]


def test_scope_cosmetics_and_accounting():
    solo = execute(replace(JOB, partner=None, solo=True))
    pair = execute()
    renamed = execute(replace(JOB, partner=replace(B, name="blue hat")))
    assert solo["labor_s"] == solo["seconds"]
    assert pair["labor_s"] == 2 * pair["seconds"] == renamed["labor_s"]
    assert product_rate([]) is None
    assert product_rate([solo, pair]) == 120 / (solo["labor_s"] + pair["labor_s"])
    assert [
        x["data"]["result"] for x in renamed["events"] if "result" in x["data"]
    ] == [x["data"]["result"] for x in pair["events"] if "result" in x["data"]]


@pytest.mark.parametrize(
    "case",
    [
        "actor",
        "drawing",
        "exposure",
        "seconds",
        "duplicate",
        "order",
        "missing",
        "kernel",
    ],
)
def test_reader_refuses_rehashed_inconsistency(case):
    record = execute()
    log = record["events"]
    lift = next(e["data"] for e in log if e["kind"] == "lift")
    if case == "actor":
        lift["actor"] = "a"
    if case == "drawing":
        lift["fit"]["drawing"] = "stale"
    if case == "exposure":
        record["labor_s"] += 1
    if case == "seconds":
        lift["result"]["seconds"] += 1
    if case == "duplicate":
        log.insert(3, deepcopy(log[3]))
    if case == "order":
        log[1], log[2] = log[2], log[1]
    if case == "missing":
        lift["fit"]["contact"]["palm"]["samples"] = 0
    if case == "kernel":
        lift["result"]["input"]["force"] = 5
    rehash(record)
    with pytest.raises(ValueError):
        verify(record)


def test_data_boundaries():
    with pytest.raises(ValueError):
        replace(JOB, partner=A)
    with pytest.raises(ValueError):
        replace(JOB, mass_g=24)
    with pytest.raises(ValueError):
        replace(B, reserve=float("nan"))
    assert episodes([None]) is None
    assert episodes([24, 11, 0, 55, 12]) == {
        "near": 2,
        "incursion": True,
        "minimum_mm": 0,
    }
    row = {"index": 0, "method": "pair", "result": execute()}
    assert panel([row], [0], ["pair"])["pair"]["successes"] == 1
    for invalid in ([], [row, row], [dict(row, index=1)]):
        with pytest.raises(ValueError):
            panel(invalid, [0], ["pair"])


def reading(clearance, ok=False):
    return {
        "clearance": {"minimum_mm": clearance},
        "pad": {"p95": 4 if ok else 10},
        "short_mm": 0 if ok else 12,
        "far_phase": 0.25,
        "side": "right",
        "wrist_deg": 61,
        "passed": ok,
    }


def test_lesson_survives_new_body_without_access_or_pose():
    first = reading(90)
    plan = deterministic(observation(first))
    history = rehearse(
        first, lambda obs, h: (plan, {"source": "fixed"}), lambda a: reading(10, True)
    )
    lesson = json.loads(json.dumps(remember(first, history)))
    assert adapt(lesson, reading(55))["normal_mm"] == -45
    assert "operator" not in lesson and "pose" not in lesson
    with pytest.raises(ValueError):
        adapt(dict(lesson, frame="unknown"), first)
    for edit in (
        {"force": 1},
        {"rest_s": True},
        {"normal_mm": 500},
        {"roll_deg": float("inf")},
    ):
        with pytest.raises(ValueError):
            validate(dict(plan, **edit))


def test_fallback_and_refusal_do_not_impersonate_live_success():
    def timeout(*args):
        raise TimeoutError

    history = rehearse(reading(120), timeout, lambda a: reading(10, True))
    assert all(h["origin"]["source"] == "fallback" for h in history)
    decline = dict(deterministic(observation(reading(50))), role="decline")
    history = rehearse(reading(50), lambda *args: (decline, {"source": "fixed"}), None)
    with pytest.raises(ValueError):
        remember(reading(50), history)


def test_stationary_contact_cannot_mask_wrong_units_or_missing_readback():
    class Bad(Fixture):
        def fit(self, stage, actor):
            f = super().fit(stage, actor)
            f["contact"]["source"] = "metal"
            return f

    with pytest.raises(ValueError):
        run(JOB, Bad())


def test_swivel_preserves_bones_and_places_grip():
    from types import SimpleNamespace

    import numpy as np

    from kinetiq.relay.contact import swivel

    hand = SimpleNamespace(
        centre=np.array([0.08, 0, 0]), wrist=np.zeros(3), axes=np.eye(3)
    )
    arm = SimpleNamespace(
        hand=hand,
        along=np.array([0.0, 0.0, 1.0]),
        upper=np.array([0.3, 0, 0]),
        lower=np.array([0.27, 0, 0]),
    )
    p = np.array([0.0, 1.25, 0.75])
    target = np.array([0.0, 1.1, 0.52])
    result = swivel(arm, p, target, arm.along, 0.0)
    assert np.linalg.norm(result["elbow"] - p) == pytest.approx(0.3)
    assert np.linalg.norm(result["elbow"] - result["wrist"]) == pytest.approx(0.27)
    np.testing.assert_allclose(
        result["rot"] @ hand.centre + result["wrist"], target, atol=1e-9
    )


def test_previous_label_did_not_bind_another_operator():
    from kinetiq import wheel
    from kinetiq.shared import task

    # The old analysis remains a reproducible historical control.
    class Single:
        def __init__(self):
            self.operators = []

        def operator(self, *args):
            self.operators.append(args)
            return args

        def load(self, *a):
            return a

        def parse(self, s):
            return s

        def trial(self, d, op, ld, *rest):
            assert op is self.operators[0]
            return {"done": True, "failure": "ok", "seconds": 12, "force_applied_n": 90}

        def as_dict(self, t):
            return t

    t = task(501, 0)
    op = Fixture().fit("haul", A)["operator"]
    bench = Single()
    row = wheel.machine_trial(
        bench,
        {"haul_winch": "a", "windlass": "b"},
        {t.pair[0]: {"crank": op}},
        t,
        t.pair[0],
        "two_operators",
    )
    assert len(row["bodies"]) == 2 and len(bench.operators) == 1


def test_high_arc_keeps_the_elbow_to_the_working_side():
    from types import SimpleNamespace

    import numpy as np

    from kinetiq.relay.contact import swivel

    hand = SimpleNamespace(
        centre=np.array([0.08, 0, 0]), wrist=np.zeros(3), axes=np.eye(3)
    )
    arm = SimpleNamespace(
        hand=hand,
        along=np.array([0.0, 0.0, 1.0]),
        side="right",
        upper=np.array([0.27, 0, 0]),
        lower=np.array([0.24, 0, 0]),
    )
    sh = np.array([-0.04, 1.38, 0.81])
    pose = swivel(arm, sh, np.array([0, 1.30, 0.52]), arm.along, 0.0)
    assert pose["elbow"][0] > sh[0]
    assert pose["elbow"][1] < sh[1] + 0.15
    assert pose["wrist_bend"] < 90


def test_reject_unsupported_or_invalid_stance_before_ik():
    from kinetiq.relay.contact import Interface, measure

    with pytest.raises(ValueError):
        measure(None, Interface(), [0, 0, 0.71])
    with pytest.raises(ValueError):
        Interface(kind="brake")
