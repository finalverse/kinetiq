#!/usr/bin/env python3
"""Phase 08 paired 2×2×2 study. Checks summary claims, not event authenticity."""
import hashlib
import json
from pathlib import Path
from random import Random
import sys

ROSTER = "ABCDEFGH"
ARMS = ("U00", "U01", "U10", "U11", "H00", "H01", "H10", "H11")
CONDITIONS = ("calm", "closure")
COUNTERS = ("calls", "live", "changed", "fallback")
RULES = dict(protocol="kinetiq.social/1", blocks=16, horizon=120, opening=74,
             max_calls_per_actor=1, primary="H11-U11", arm_bits="memory,renegotiation",
             interval="percentile_block_10000_seed_8008")


def check(ok, msg):
    if not ok:
        raise ValueError(msg)


def canonical(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def digest(x):
    return sha(canonical(x))


def valid_hash(x):
    return (type(x) is str and len(x) == 64 and len(set(x)) > 1
            and all(c in "0123456789abcdef" for c in x))


def fields(x, keys):
    return type(x) is dict and set(x) == set(keys)


def integer(x, lo, hi):
    return type(x) is int and lo <= x <= hi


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
    check(valid_hash(design), "invalid design SHA-256")
    blocks = []
    # Each arm occupies every position once per side within each condition.
    # Williams order balances immediate predecessors within each set of eight.
    for i in range(16):
        seed = (1 << 49) + 1 + int(digest([design, "social-1", i])[:12], 16)
        side = ("west", "east")[(i + i // 8) % 2]
        conditions = CONDITIONS if i < 8 else CONDITIONS[::-1]
        order = [dict(condition=c, arm=ARMS[(i + 4 * CONDITIONS.index(c) + x) % 8])
                 for c in conditions for x in (0, 1, 7, 2, 6, 3, 5, 4)]
        blocks.append(dict(seed=seed, closure_side=side, order=order, initial_sha256=None,
                           history_sha256=None, deadlines=roster(None)))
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
                             boarded=roster(None), helpers=[], useful=False, manual_overrides=0,
                             renegotiations=0, **{k: roster(0) for k in COUNTERS}))
    for key in ("initial_sha256", "history_sha256"):
        keys = [b[key] for b in p["blocks"]]
        check(all(map(valid_hash, keys)) and len(set(keys)) == 16, "missing or reused " + key)
    return dict(schema="kinetiq.social.results/1", protocol_sha256=digest(p), runs=rows)


def validate(row, ref, deadlines, evidence):
    msg = f"slot {ref['seq']}: "
    fixed = ("seq", "seed", "condition", "arm", "initial_sha256", "history_sha256")
    check(fields(row, ref) and all(canonical(row[k]) == canonical(ref[k]) for k in fixed),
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
    check(integer(row["manual_overrides"], 0, 0), msg + "operator intervention")
    n = row["renegotiations"]
    check(type(n) is int and n >= 0 and (arm[2] == "1" or n == 0), msg + "bad renegotiations")
    helpers = row["helpers"]
    check(type(helpers) is list and all(a in list(ROSTER) for a in helpers)
          and len(set(helpers)) == len(helpers), msg + "invalid helpers")
    check(type(row["useful"]) is bool and (not row["useful"] or len(helpers) >= 2),
          msg + "useful project lacks crew")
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
        check(all(integer(x, 0, int(arm[0] == "H")) for x in counts)
              and changed <= live and live + fallback <= calls, msg + "bad model attribution")
    return dict(on_time=len(successes), helpers=len(helpers), helper_misses=len(set(helpers)-successes),
                useful_worlds=int(row["useful"]), renegotiations=n,
                **{k: sum(row[k].values()) for k in COUNTERS})


def mean(xs):
    return sum(xs) / len(xs)


def compare(values, seeds, weights):
    by_seed = []
    for s in seeds:
        pp = {c: 12.5 * sum(w * values[s, c, a]["on_time"] for a, w in weights.items())
              for c in CONDITIONS}
        by_seed.append(dict(seed=s, **pp, pooled_pp=mean(pp.values())))
    ds = [r["pooled_pp"] for r in by_seed]
    return dict(by_seed=by_seed, mean_pp=mean(ds), calm_pp=mean([r["calm"] for r in by_seed]),
                closure_pp=mean([r["closure"] for r in by_seed]),
                wins_ties_losses=[sum(x > 0 for x in ds), ds.count(0), sum(x < 0 for x in ds)])


def score(p, report):
    blank = freeze(p)
    check(fields(report, blank) and all(report[k] == blank[k] for k in ("schema", "protocol_sha256")),
          "wrong results schema or plan digest")
    check(type(report["runs"]) is list and len(report["runs"]) == 256, "keep all 256 slots")
    times = {b["seed"]: b["deadlines"] for b in p["blocks"]}
    values, missing, evidence, calls = {}, [], set(), 0
    for row, ref in zip(report["runs"], blank["runs"]):
        stats = validate(row, ref, times[ref["seed"]], evidence)
        calls += stats["calls"]
        if row["status"] != "complete" or row["integrity"] != "checked":
            missing.append({k: row[k] for k in ("seq", "status", "integrity")})
        else:
            values[row["seed"], row["condition"], row["arm"]] = stats
    by_arm = {}
    for arm in ARMS:
        cells = [v for (_, _, a), v in values.items() if a == arm]
        totals = {k: sum(v[k] for v in cells) for k in stats}
        lo = totals["on_time"]
        by_arm[arm] = dict(verified_worlds=len(cells), assigned_trips=256,
                           on_time_bounds=[lo, lo + 8 * (32 - len(cells))], **totals)
    out = dict(protocol_sha256=report["protocol_sha256"], verified_worlds=len(values),
               unresolved=missing, total_calls_including_incomplete=calls, by_arm=by_arm,
               scope="Summary checks only. Verify event evidence independently. No automatic promotion.")
    h_lo, h_hi = by_arm["H11"]["on_time_bounds"]
    u_lo, u_hi = by_arm["U11"]["on_time_bounds"]
    out["primary_assigned_bounds_pp"] = [100*(h_lo-u_hi)/256, 100*(h_hi-u_lo)/256]
    if missing:
        return dict(out, status="incomplete_or_unverified")
    pairs = ("H11-U11", "U11-U01", "U11-U10", "U11-U00", "H11-H01", "H11-H10", "H11-H00", "H11-U00")
    contrasts = {k: {k[:3]: 1, k[4:]: -1} for k in pairs}
    for controller in ("U", "H"):
        contrasts[controller + "_memory_x_renegotiation"] = {
            controller + bits: weight for bits, weight in (("11", 1), ("10", -1), ("01", -1), ("00", 1))}
    for i, name in enumerate(("model", "memory", "renegotiation")):
        contrasts["pooled_" + name] = {a: .25 if a[i] in "H1" else -.25 for a in ARMS}
    results = {k: compare(values, times, w) for k, w in contrasts.items()}
    primary = results["H11-U11"]
    ds = [r["pooled_pp"] for r in primary["by_seed"]]
    primary["worst_seed_pp"] = min(ds)
    primary["leave_one_seed_out_pp"] = [
        dict(omitted=row["seed"], pp=mean(ds[:i] + ds[i+1:]))
        for i, row in enumerate(primary["by_seed"])]
    rng = Random(8008)
    samples = sorted(mean(rng.choices(ds, k=len(ds))) for _ in range(10000))
    primary["seed_bootstrap_95_pp"] = [samples[249], samples[9749]]
    h, u = by_arm["H11"], by_arm["U11"]
    checks = dict(uplift_at_least_5pp=primary["mean_pp"] >= 5, positive_lower_endpoint=samples[249] > 0,
                  helper_misses_not_higher=h["helper_misses"] <= u["helper_misses"],
                  useful_worlds_not_lower=h["useful_worlds"] >= u["useful_worlds"],
                  changed_live_choice_present=h["changed"] > 0)
    return dict(out, status="summary_complete", contrasts=results, numeric_checks=checks)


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
