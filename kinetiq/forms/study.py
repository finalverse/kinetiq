#!/usr/bin/env python3
"""KINETIQ 09 matched form study. Validate and score a verifier's summary.

Run plan DESIGN, freeze PLAN.json or score PLAN.json RESULTS.json.
No native execution, event authentication, persistence or promotion is performed.
"""
import hashlib
import json
from pathlib import Path
from random import Random
import sys

ROSTER = "ABCDEFGH"
ARMS = "ABC"
TRAFFIC = ("calm", "closure")
FORMS = ("stable", "opportunity")
CONDITIONS = tuple((t, f) for t in TRAFFIC for f in FORMS)
COUNTERS = ("calls", "live", "changed", "fallback")
RELIEF = ("requests", "accepted", "reached_grip", "resumed",
          "replacement_installed", "replacement_useful")
COUNTS = (*RELIEF, "form_switches", "false_feasible", "critical_violations", "manual_overrides")
PINS = ("initial_sha256", "history_sha256")
FIXED = ("seq", "seed", "traffic", "form", "arm", *PINS)
RULES = dict(protocol="kinetiq.forms/1", blocks=16, horizon=120, opening=74,
             max_calls_per_actor=1, max_calls_per_C_world=2, primary="B-A:opportunity",
             interval="percentile_block_10000_seed_9009")


def check(ok, message):
    if not ok:
        raise ValueError(message)


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def digest(value):
    return sha(canonical(value))


def valid_hash(value):
    return (type(value) is str and len(value) == 64 and len(set(value)) > 1
            and all(c in "0123456789abcdef" for c in value))


def fields(value, keys):
    return type(value) is dict and set(value) == set(keys)


def integer(value, lo, hi):
    return type(value) is int and lo <= value <= hi


def unique(pairs):
    obj = {}
    for k, v in pairs:
        check(k not in obj, "duplicate field: " + k)
        obj[k] = v
    return obj


def nonfinite(_):
    raise ValueError("nonfinite value")


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique,
                      parse_constant=nonfinite)


def roster(value):
    return dict.fromkeys(ROSTER, value)


def plan(design):
    """Derive one schedule from the exact precommitted design file digest."""
    check(valid_hash(design), "invalid design SHA-256")
    blocks = []
    for i in range(16):
        # Disjoint from the Phase 08 seed range and exactly representable in JS.
        seed = (1 << 50) + 1 + int(digest([design, "forms-1", i])[:12], 16)
        side = (i // 4) % 2
        rank = 4 * (i // 8) + i % 4
        order = []
        # Williams order for four traffic/form conditions within each side.
        # Each side sees all six arm orders plus two different cyclic orders.
        perm = ("ABC", "BCA", "CAB", "CBA", "BAC", "ACB")[(rank + side) % 6]
        for offset in (0, 1, 3, 2):
            index = (i + offset) % 4
            traffic, form = CONDITIONS[index]
            for a in perm:
                arm = ARMS[(ARMS.index(a) + index) % 3]
                order.append(dict(traffic=traffic, form=form, arm=arm))
        blocks.append(dict(seed=seed, closure_side=("west", "east")[side], order=order,
                           initial_sha256=None, history_sha256=None, deadlines=roster(None)))
    check(len({b["seed"] for b in blocks}) == 16, "seed collision")
    return dict(rules=RULES.copy(), design_sha256=design, blocks=blocks)


def freeze(p):
    check(fields(p, ("rules", "design_sha256", "blocks")), "wrong plan fields")
    template = plan(p["design_sha256"])
    check(canonical(p["rules"]) == canonical(RULES), "altered rules")
    check(type(p["blocks"]) is list and len(p["blocks"]) == 16, "need 16 blocks")
    rows = []
    for b, ref in zip(p["blocks"], template["blocks"]):
        check(fields(b, ref) and all(canonical(b[k]) == canonical(ref[k])
              for k in ("seed", "closure_side", "order")), "changed seed, side or order")
        check(fields(b["deadlines"], ROSTER) and all(integer(t, 80, 118)
              for t in b["deadlines"].values()), "need eight integer deadlines in 80..118")
        for slot in b["order"]:
            rows.append(dict(seq=len(rows)+1, seed=b["seed"], **slot,
                             initial_sha256=b["initial_sha256"], history_sha256=b["history_sha256"],
                             status="not_run", integrity="unchecked", end_second=0, evidence_sha256=None,
                             boarded=roster(None), helpers=[], useful=False,
                             **dict.fromkeys(COUNTS, 0), **{k: roster(0) for k in COUNTERS}))
    for key in PINS:
        hashes = [b[key] for b in p["blocks"]]
        check(all(map(valid_hash, hashes)) and len(set(hashes)) == 16, "missing or reused " + key)
    return dict(schema="kinetiq.forms.results/1", protocol_sha256=digest(p), runs=rows)


def validate(row, ref, deadlines, evidence):
    msg = f"slot {ref['seq']}: "
    check(fields(row, ref) and all(canonical(row[k]) == canonical(ref[k]) for k in FIXED),
          msg + "slot mismatch")
    arm, status, tick = row["arm"], row["status"], row["end_second"]
    check(status in ("complete", "interrupted", "not_run")
          and row["integrity"] in ("checked", "unchecked", "failed")
          and integer(tick, 0, 120) and (status != "complete" or tick == 120), msg + "bad status/time")
    if status == "not_run":
        check(canonical(row) == canonical(ref), msg + "modified empty slot")
    else:
        key = row["evidence_sha256"]
        check(valid_hash(key) and key not in evidence, msg + "missing or duplicate evidence")
        evidence.add(key)
    check(all(type(row[k]) is int and row[k] >= 0 for k in COUNTS), msg + "invalid count")
    check(row["form"] == "opportunity" or row["form_switches"] == 0,
          msg + "stable form cannot change capability")
    check(row["requests"] <= int(arm != "A"), msg + "paid relief outside arm budget")
    check(all(row[a] >= row[b] for a, b in zip(RELIEF, RELIEF[1:]))
          and row["replacement_installed"] <= 1, msg + "invalid relief funnel")
    helpers = row["helpers"]
    check(type(helpers) is list and all(a in list(ROSTER) for a in helpers)
          and len(set(helpers)) == len(helpers), msg + "invalid helpers")
    check(type(row["useful"]) is bool and (not (row["useful"] or row["requests"]) or len(helpers) >= 2),
          msg + "invalid useful flag or missing crew")
    # A different crew can install a useful lamp after a failed relief.
    if row["replacement_installed"]:
        check(row["replacement_useful"] == int(row["useful"]), msg + "replacement use mismatch")
    check(all(fields(row[k], ROSTER) for k in ("boarded", *COUNTERS)), msg + "roster mismatch")
    occupied, successes = set(), set()
    for a in ROSTER:
        t = row["boarded"][a]
        if t is not None:
            check(integer(t, 74, tick) and t not in occupied, msg + "bad boarding time or capacity")
            occupied.add(t)
            if t <= deadlines[a]:
                successes.add(a)
        counts = [row[k][a] for k in COUNTERS]
        calls, live, changed, fallback = counts
        check(all(integer(x, 0, int(arm == "C" and a in helpers)) for x in counts)
              and changed <= live and live + fallback <= calls, msg + "bad model attribution")
    calls = sum(row["calls"].values())
    check(calls <= 2, msg + "at most two carriers may make one attempt each")
    return dict(on_time=len(successes), unboarded=len(ROSTER)-len(occupied), helpers=len(helpers),
                helper_misses=len(set(helpers)-successes), useful_worlds=int(row["useful"]),
                **{k: row[k] for k in COUNTS}, **{k: sum(row[k].values()) for k in COUNTERS})


def mean(values):
    return sum(values) / len(values)


def contrast(values, seeds, high, low, form, draws):
    """Take every difference before resampling to preserve all paired cells."""
    weights = {"opportunity": 1, "stable": -1} if form == "interaction" else {form: 1}
    by_seed = []
    for s in seeds:
        pp = {t: 12.5 * sum(w * (values[s, t, f, high]["on_time"] - values[s, t, f, low]["on_time"])
                            for f, w in weights.items()) for t in TRAFFIC}
        by_seed.append(dict(seed=s, **pp, pooled_pp=mean(pp.values())))
    ds = [r["pooled_pp"] for r in by_seed]
    samples = sorted(sum(ds[i] for i in draw) / len(ds) for draw in draws)
    return dict(by_seed=by_seed, mean_pp=mean(ds), calm_pp=mean([r["calm"] for r in by_seed]),
                closure_pp=mean([r["closure"] for r in by_seed]), worst_seed_pp=min(ds),
                wins_ties_losses=[sum(x > 0 for x in ds), ds.count(0), sum(x < 0 for x in ds)],
                seed_bootstrap_95_pp=[samples[249], samples[9749]],
                leave_one_seed_out_pp=[dict(omitted=s, pp=mean(ds[:i]+ds[i+1:]))
                                       for i, s in enumerate(seeds)])


def score(p, report):
    blank = freeze(p)
    check(fields(report, blank) and all(report[k] == blank[k] for k in ("schema", "protocol_sha256")),
          "wrong results schema or plan digest")
    check(type(report["runs"]) is list and len(report["runs"]) == 192, "keep all 192 slots")
    times = {b["seed"]: b["deadlines"] for b in p["blocks"]}
    values, missing, evidence = {}, [], set()
    totals = dict.fromkeys(("calls", "critical_violations", "manual_overrides"), 0)
    for row, ref in zip(report["runs"], blank["runs"]):
        stats = validate(row, ref, times[ref["seed"]], evidence)
        for key in totals:
            totals[key] += stats[key]
        if (row["status"] != "complete" or row["integrity"] != "checked"
                or row["critical_violations"] or row["manual_overrides"]):
            missing.append({k: row[k] for k in ("seq", "status", "integrity",
                                                 "critical_violations", "manual_overrides")})
        else:
            values[row["seed"], row["traffic"], row["form"], row["arm"]] = stats
    by_cell = {}
    for arm in ARMS:
        for form in FORMS:
            cells = [v for (_, _, f, a), v in values.items() if (a, f) == (arm, form)]
            sums = {k: sum(v[k] for v in cells) for k in stats}
            lo = sums["on_time"]
            by_cell[f"{arm}:{form}"] = dict(verified_worlds=len(cells), assigned_trips=256,
                                            on_time_bounds=[lo, lo + 8 * (32-len(cells))], **sums)
    out = dict(protocol_sha256=report["protocol_sha256"], verified_worlds=len(values),
               unresolved=missing, including_incomplete=totals, by_cell=by_cell,
               scope="Summary checks only. Verify event evidence independently. No automatic promotion.")
    b_lo, b_hi = by_cell["B:opportunity"]["on_time_bounds"]
    a_lo, a_hi = by_cell["A:opportunity"]["on_time_bounds"]
    out["primary_assigned_bounds_pp"] = [100*(b_lo-a_hi)/256, 100*(b_hi-a_lo)/256]
    if missing:
        return dict(out, status="incomplete_or_unverified")
    rng = Random(9009)
    draws = [rng.choices(range(16), k=16) for _ in range(10000)]
    contrasts = {f"{hi}-{lo}:{form}": contrast(values, times, hi, lo, form, draws)
                 for hi, lo in ("BA", "CB") for form in ("opportunity", "stable", "interaction")}
    return dict(out, status="summary_complete", contrasts=contrasts)


def main(argv):
    if len(argv) == 2 and argv[0] == "plan":
        data = Path(argv[1]).read_bytes()
        check(data.strip(), "empty manifest")
        out = plan(sha(data))
    elif len(argv) == 2 and argv[0] == "freeze":
        out = freeze(read(argv[1]))
    elif len(argv) == 3 and argv[0] == "score":
        out = score(read(argv[1]), read(argv[2]))
    else:
        raise ValueError("use plan DESIGN | freeze PLAN.json | score PLAN.json RESULTS.json")
    print(json.dumps(out, indent=2, allow_nan=False))
    return 2 if out.get("unresolved") else 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except (ValueError, TypeError, OSError, RecursionError) as e:
        print("Invalid study input:", e, file=sys.stderr)
        sys.exit(1)
