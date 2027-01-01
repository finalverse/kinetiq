"""KINETIQ 14, the hand on the wheel: the parts that need no mesh and no kernel."""
import math

import pytest

from kinetiq.shared import FRAME, G
from kinetiq.wheel import CONDITIONS, SEEDS, TIRED_SECONDS, operator_for, reserve_after_walking, summary, why_not


class Bench:
    """Stands in for the kernel's binding: an operator record is the tuple it was given."""

    def operator(self, reach, grip, force, cadence_mhz, stamina, at, shoulder):
        return dict(reach=reach, grip=grip, force=force, cadence_mhz=cadence_mhz, stamina=stamina, at=at, shoulder=shoulder)


RECORD = dict(reach=600, grip=300, force=250, cadence_mhz=800, stamina=600, at=[0, 0, 900], shoulder=1400)


def test_the_study_is_48_seeds_two_loads_five_conditions():
    assert len(SEEDS) == 48 and SEEDS[0] == 501 and SEEDS[-1] == 548
    assert len(CONDITIONS) == 5 and CONDITIONS[0] == "strangers_litter"
    assert TIRED_SECONDS == 20 * 60


def test_the_kernels_word_for_an_unfinished_trial():
    assert why_not(dict(done=True, failure="ok")) == "ok"
    assert why_not(dict(done=False, failure="jam")) == "jam"
    assert why_not(dict(done=False, failure="ok", load_speed_mm_s=0)) == "load_did_not_move"
    assert why_not(dict(done=False, failure="ok", load_speed_mm_s=12)) == "stamina_ran_out"


def test_tiredness_is_the_hand_law_on_the_load_actually_carried():
    body = dict(grip_n=400.0)
    hold = 0.42 * 400.0
    # a light load keeps every hand under the 80 percent line: twenty minutes cost nothing
    light = hold * 0.8 * 4 / G - FRAME - 1
    r, h = reserve_after_walking(body, TIRED_SECONDS, light)
    assert h == hold and r == 1.0
    # a heavy load drains the reserve by (x - 0.8) / 16 a second and can spend all of it
    heavy = hold * 1.2 * 4 / G - FRAME
    r, _ = reserve_after_walking(body, TIRED_SECONDS, heavy)
    assert r == 0.0
    r, _ = reserve_after_walking(body, 16, heavy)
    assert math.isclose(r, 1.0 - 16 * (1.2 - 0.8) / 16, abs_tol=1e-9)
    # a stronger body with the same load is less tired
    r2, _ = reserve_after_walking(dict(grip_n=800.0), 16, heavy)
    assert r2 > r


def test_the_operator_record_scales_with_the_reserve_and_nothing_else():
    m = Bench()
    rested = operator_for(m, RECORD, dict(grip_n=400.0))
    assert rested["force"] == 250 and rested["cadence_mhz"] == 800 and rested["stamina"] == 600 and rested["at"] == (0, 0, 900)
    spent = operator_for(m, RECORD, dict(grip_n=400.0), reserve=0.0)
    assert spent["force"] == 125 and spent["cadence_mhz"] == 480 and spent["stamina"] == 0
    half = operator_for(m, RECORD, dict(grip_n=400.0), reserve=0.5)
    assert 125 < half["force"] < 250 and half["reach"] == 600 and half["grip"] == 300
    outside = operator_for(m, RECORD, dict(grip_n=400.0), outside=True)
    assert outside["at"] == (0, 0, 1200) and outside["force"] == 250
    assert RECORD["at"] == [0, 0, 900], "the record itself is never changed"


def rows_for(seeds, per_minute):
    """Synthetic trial rows: every condition delivers in `per_minute` timely safe deliveries per person-minute."""
    out = []
    for s in seeds:
        for load in (0, 1):
            for c in CONDITIONS:
                people = 2 if c in ("strangers_litter", "two_operators") else 1
                timely = per_minute[c] > 0
                minutes = 1 / per_minute[c] if timely else 2.0
                out.append(dict(seed=s, load=load, condition=c, bodies=[0], kilograms=10.0, outcome="delivered" if timely else "machine failed",
                                installed=timely, timely=timely, seconds=minutes * 60 / people, person_minutes=minutes, failure="ok" if timely else "load_did_not_move",
                                spilled=False, swept=0, waiting=0.0, late=[0.0] * people, refused=False))
    return out


def test_the_primary_is_per_person_minute_with_whole_seeds_resampled():
    seeds = range(501, 511)
    better = rows_for(seeds, dict(strangers_litter=0.5, operator_rested=1.0, operator_tired=0.8, operator_outside=0.0, two_operators=0.6))
    s = summary(better, draws=200)
    assert s["trials"] == 100 and s["seeds"] == [501, 510]
    assert s["primary"]["estimate"][0] == pytest.approx(0.5) and s["primary"]["passes"]
    assert s["conditions"]["operator_outside"]["machine_failed"] == 20 and s["conditions"]["operator_outside"]["timely"] == 0.0
    assert s["secondary"]["two_operators minus operator_rested"][0] == pytest.approx(-0.4) and not s["second_operator_earned"]
    worse = rows_for(seeds, dict(strangers_litter=1.0, operator_rested=0.5, operator_tired=0.5, operator_outside=0.0, two_operators=0.5))
    w = summary(worse, draws=200)
    assert w["primary"]["estimate"][0] == pytest.approx(-0.5) and not w["primary"]["passes"]
    assert "not evidence" in w["note"]
