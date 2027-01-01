"""KINETIQ 14. The hand on the wheel: one person and a machine against two people and a litter.

    python -m kinetiq.wheel LIBRARY_DIR OPERATORS.json OUT.json [--seeds 501 548] [--bench PATH]

Seeds 501 to 548, two loads each, five conditions, 480 trials. The task is
KINETIQ 13's: a load from a rack, along a street, over a gap, down onto a
moving deck and into a cradle, with a deadline, bystanders and the workers'
next appointments, all drawn before any condition is known.

| condition          | what happens                                                           |
|--------------------|------------------------------------------------------------------------|
| strangers_litter   | KINETIQ 13's baseline, repeated: two strangers, no rehearsal           |
| operator_rested    | one operator hauls the load on the sled of a cranked winch, then lowers it onto the deck by the windlass |
| operator_tired     | the same, after twenty minutes of loaded walking                       |
| operator_outside   | the same, standing where the drawing's reach does not hold              |
| two_operators      | two people at the same crank: the force is shared, the cadence is not  |

The machine is the mechanism kernel's (ADR 0013): the winch and the windlass
are read from the sealed library by digest, and every trial's seconds, forces
and failures are the kernel's own. Tiredness is KINETIQ's model: twenty
minutes of loaded walking leave a body with the reserve the walking bodies
have after the same work, and force and cadence scale with it, with no hidden
bonus for rest and no hidden penalty for tiredness. Refusal is always
available and always counted. The primary is one rested operator with the
mechanism minus two strangers with a litter on timely safe deliveries per
person-minute, whole seeds resampled 10,000 times with seed 20261231.

This is a rehearsal of invented bodies with an invented machine. It is not a
study of human ergonomics or of real industry.
"""
import importlib.util
import json
import math
import os
import random
import sys
from pathlib import Path

from . import shared
from .shared import FRAME, G, RULES, bodies, task

CONDITIONS = ("strangers_litter", "operator_rested", "operator_tired", "operator_outside", "two_operators")
SEEDS = range(501, 549)
DECK_DROP_MM = 600          # from the quay to the deck
TIRED_SECONDS = 20 * 60     # twenty minutes of loaded walking before the trial


def bench(path=None):
    """The kernel's Python binding, by path: the kernel is Core's and private, this study only reads its numbers."""
    path = path or os.environ.get("FINALVERSE_BENCH")
    if not path:
        raise SystemExit("FINALVERSE_BENCH must name the mechanism binding (bench/mechanism.py)")
    spec = importlib.util.spec_from_file_location("mechanism", path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def reserve_after_walking(body, seconds, kilograms):
    """KINETIQ 13's hand law applied to loaded walking, unchanged: each of the carrier's hands bears a quarter of the
    litter and its load, x = newtons / (42 percent of grip), and the reserve drains by (x - 0.8) / 16 a second above
    the 80 percent line and recovers by (0.8 - x) / 150 below it. A light load therefore costs nothing in twenty
    minutes and a heavy one can spend the whole reserve; neither is a hidden bonus or penalty."""
    hold = 0.42 * body["grip_n"]
    x = (kilograms + FRAME) * G / 4 / hold
    reserve = 1.0
    dt = 1.0
    for _ in range(int(seconds)):
        reserve = min(1.0, reserve - dt * ((x - 0.8) / 16 if x > 0.8 else (x - 0.8) / 150))
        reserve = max(0.0, reserve)
    return reserve, hold


def operator_for(m, record, body, reserve=1.0, outside=False):
    """The kernel's operator record for a body at this interface, scaled by what is left in it."""
    o = dict(record)
    o["force"] = int(round(o["force"] * (0.5 + 0.5 * reserve)))
    o["cadence_mhz"] = int(round(o["cadence_mhz"] * (0.6 + 0.4 * reserve)))
    o["stamina"] = int(round(o["stamina"] * reserve))
    at = list(o["at"])
    if outside:
        at[2] += 300  # a standing point 300 mm further back than the drawing's reach allows
    return m.operator(o["reach"], o["grip"], o["force"], o["cadence_mhz"], o["stamina"], tuple(at), o["shoulder"])


def why_not(t):
    """The kernel's word for an unfinished trial. A trial that ends with failure "ok" and done false was stopped by the
    body, not the machine: the load did not move under the body's force, or the body's stamina ran out first."""
    if t["done"] or t["failure"] != "ok":
        return t["failure"]
    return "load_did_not_move" if not t.get("load_speed_mm_s") else "stamina_ran_out"


def machine_trial(m, drawings, ops, t, body_index, condition, trace=None):
    body = bodies()[body_index]
    rec = ops.get(str(body_index), ops.get(body_index, {})).get("crank")
    out = dict(seed=t.seed, load=t.load, condition=condition, bodies=[body_index] + ([int(t.pair[1]) if t.pair[0] == body_index else int(t.pair[0])] if condition == "two_operators" else []),
               kilograms=t.kilograms)
    if not rec:
        return out | dict(outcome="no fit", installed=False, timely=False, seconds=0.0, person_minutes=0.0, failure="operator_out_of_reach", spilled=False, swept=0, waiting=0.0, late=[0.0], refused=False)
    reserve = 1.0
    if condition == "operator_tired":
        reserve, _ = reserve_after_walking(body, TIRED_SECONDS, t.kilograms)
    # the operator answers alone: a body whose reserve is spent, or whose next appointment is too close, refuses
    nominal = 4 + t.street / RULES["pace"] + 24
    refuses = reserve < 0.15 or (t.willing[0] is False and nominal + t.travel[0] > t.appointment[0])
    if refuses:
        return out | dict(outcome="refused", installed=False, timely=False, seconds=4.0, person_minutes=round(4 / 60, 3), failure="ok", spilled=False, swept=0, waiting=0.0, late=[0.0], refused=True)
    people = 2 if condition == "two_operators" else 1
    op = operator_for(m, rec, body, reserve, outside=condition == "operator_outside")
    mass_g = int(round((t.kilograms + FRAME) * 1000))
    # the street: the load on the sled of the haul winch, the operator at its crank
    haul = m.as_dict(m.trial(m.parse(drawings["haul_winch"]), op, m.load(mass_g, 0, int(round(t.street * 1000)), 300), 7200))
    now, swept, failure = 4.0, 0, why_not(haul)
    if not haul["done"]:
        return out | dict(outcome="machine failed", installed=False, timely=False, seconds=round(now, 1), person_minutes=round(people * now / 60, 3), failure=failure, spilled=failure in ("runaway", "break"),
                          swept=int(failure == "operator_inside_swept_volume"), waiting=round(sum(max(0.0, now - max(4.0, b)) for b in t.bystanders), 1), late=[0.0] * people, refused=False)
    if people == 2:
        # the force is shared, the cadence is not: the kernel's seconds stand, the second pair of hands costs its minutes
        pass
    now += haul["seconds"] + 6.0   # and six seconds to unhook the sled
    # the gap: the sled is walked across on two planks, the operator steadying it
    now += 6.5
    # the deck: wait until it is near level, then lower the load by the windlass
    a, period, phase = t.deck
    waited = 0.0
    while abs(a * math.sin(2 * math.pi * (now + waited) / period + phase)) > 0.6 * a:
        waited += 0.1
    now += waited
    lower = m.as_dict(m.trial(m.parse(drawings["windlass"]), op, m.load(mass_g, DECK_DROP_MM, 0, 300), 7200))
    if not lower["done"]:
        failure = why_not(lower)
        return out | dict(outcome="machine failed", installed=False, timely=False, seconds=round(now, 1), person_minutes=round(people * now / 60, 3), failure=failure, spilled=failure in ("runaway", "break"),
                          swept=int(failure == "operator_inside_swept_volume"), waiting=round(sum(max(0.0, now - max(4.0, b)) for b in t.bystanders), 1), late=[0.0] * people, refused=False)
    now += lower["seconds"] + 2.0
    # the cradle: four pins, the load is already on a rope and centred by the drum
    now += 4.0
    spilled = 0 < t.brim < 0.4 * a / shared.SPAN    # an open pot on a moving deck can still slop
    late = [round(max(0.0, now + t.travel[i] - t.appointment[i]), 1) for i in range(people)]
    installed = not spilled
    return out | dict(outcome="spilled" if spilled else "delivered", installed=installed, timely=installed and now <= t.due, seconds=round(now, 1),
                      person_minutes=round(people * now / 60, 3), failure="ok", spilled=spilled, swept=0,
                      waiting=round(sum(max(0.0, now - max(4.0, b)) for b in t.bystanders), 1), late=late, refused=False,
                      kernel=dict(haul_seconds=haul["seconds"], haul_force_n=haul["force_applied_n"], lower_seconds=lower["seconds"], reserve=round(reserve, 3)))


def litter_trial(t):
    r = shared.trial(t.seed, t.load, "strangers")
    people = 2
    return dict(seed=t.seed, load=t.load, condition="strangers_litter", bodies=list(t.pair), kilograms=t.kilograms, outcome=r["outcome"], installed=r["installed"], timely=r["timely"],
                seconds=r["seconds"], person_minutes=round(people * r["seconds"] / 60, 3), failure="ok", spilled=r["spilled"], swept=0, waiting=r["waiting"], late=r["late"],
                refused=r["outcome"] == "refused")


def study(m, drawings, ops, seeds=SEEDS):
    rows = []
    for s in seeds:
        for load in (0, 1):
            t = task(s, load)
            here = t.pair[0]
            for c in CONDITIONS:
                rows.append(litter_trial(t) if c == "strangers_litter" else machine_trial(m, drawings, ops, t, here, c))
    return rows


def summary(rows, draws=10_000):
    by = {c: {} for c in CONDITIONS}
    for r in rows:
        by[r["condition"]].setdefault(r["seed"], []).append(r)
    seeds = sorted(by["strangers_litter"])
    dice = random.Random(20261231)
    picks = [dice.choices(range(len(seeds)), k=len(seeds)) for _ in range(draws)]

    def per_minute(r):
        return (1.0 if r["timely"] and r["installed"] and not r["spilled"] else 0.0) / max(r["person_minutes"], 1e-6) if r["person_minutes"] else 0.0

    def contrast(a, b, f):
        d = [sum(f(x) for x in by[a][s]) / 2 - sum(f(x) for x in by[b][s]) / 2 for s in seeds]
        v = sorted(sum(d[i] for i in p) / len(p) for p in picks)
        return [round(x, 4) for x in (sum(d) / len(d), v[int(0.025 * draws)], v[int(0.975 * draws) - 1])]

    mean = lambda c, f: sum(f(r) for s in seeds for r in by[c][s]) / sum(len(by[c][s]) for s in seeds)
    table = {c: dict(timely=round(mean(c, lambda r: float(r["timely"])), 4), installed=round(mean(c, lambda r: float(r["installed"])), 4),
                     per_person_minute=round(mean(c, per_minute), 4), refused=sum(r["refused"] for s in seeds for r in by[c][s]),
                     spilled=sum(r["spilled"] for s in seeds for r in by[c][s]), machine_failed=sum(r["outcome"] == "machine failed" for s in seeds for r in by[c][s]),
                     no_fit=sum(r["outcome"] == "no fit" for s in seeds for r in by[c][s]), in_swept_volume=sum(r["swept"] for s in seeds for r in by[c][s]),
                     seconds=round(mean(c, lambda r: r["seconds"]), 1), person_minutes=round(mean(c, lambda r: r["person_minutes"]), 2),
                     bystander_seconds=round(mean(c, lambda r: r["waiting"]), 1), late_seconds=round(mean(c, lambda r: sum(r["late"])), 1),
                     late_people=sum(x > 0 for s in seeds for r in by[c][s] for x in r["late"]))
             for c in CONDITIONS}
    timely = lambda r: float(r["timely"])
    primary = contrast("operator_rested", "strangers_litter", per_minute)
    return dict(trials=len(rows), seeds=[seeds[0], seeds[-1]], conditions=table,
                primary=dict(name="one rested operator with a mechanism minus two strangers with a litter, timely safe deliveries per person-minute", estimate=primary,
                             passes=primary[1] > 0),
                per_trial=dict(name="the same, timely safe deliveries per trial", estimate=contrast("operator_rested", "strangers_litter", timely)),
                secondary={f"{a} minus {b}": contrast(a, b, per_minute) for a, b in (("operator_tired", "operator_rested"), ("operator_outside", "operator_rested"),
                                                                                    ("two_operators", "operator_rested"), ("two_operators", "strangers_litter"))},
                second_operator_earned=contrast("two_operators", "operator_rested", per_minute)[1] > 0,
                note="Simulated bodies and an invented machine are not evidence about real workers, real industry or real automation.")


def main(argv):
    lib_dir, ops_path, out = Path(argv[0]), Path(argv[1]), Path(argv[2])
    seeds = SEEDS
    if "--seeds" in argv:
        i = argv.index("--seeds")
        seeds = range(int(argv[i + 1]), int(argv[i + 2]) + 1)
    m = bench(argv[argv.index("--bench") + 1] if "--bench" in argv else None)
    lib = json.loads((lib_dir / "Library.json").read_text())
    drawings = {r["name"]: (lib_dir / f"{r['name']}.txt").read_text() for r in lib["drawings"] if r["name"] in ("haul_winch", "windlass")}
    ops = json.loads(ops_path.read_text())["bodies"]
    rows = study(m, drawings, ops, seeds)
    result = dict(summary(rows), library_sealed=lib["sealed"], drawings={k: m.digest(m.parse(v)) for k, v in drawings.items()}, rows=rows)
    out.write_text(json.dumps(result, indent=1))
    print(json.dumps({k: result[k] for k in ("trials", "primary", "per_trial", "second_operator_earned")}))


if __name__ == "__main__":
    main(sys.argv[1:])
