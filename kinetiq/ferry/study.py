#!/usr/bin/env python3
"""Generate and score the prespecified Last Ferry summary. Python standard library only.

A well-formed summary is not evidence of agency, physics, privacy or valid signatures.
Independently derive it from verified event receipts before making any claim.
"""
import hashlib
import itertools
import json
from pathlib import Path
import re
import sys

SEEDS = range(601, 609)
RESIDENTS = "ABCDEFGH"
CONDITIONS = ("calm", "closure")
POLICIES = ("utility", "local_ai")
ARMS = tuple(itertools.product(CONDITIONS, POLICIES))
# Balanced crossover order. Never expose run IDs or future events to residents.
ORDER = ((0, 1, 3, 2), (1, 2, 0, 3), (2, 3, 1, 0), (3, 0, 2, 1))
HORIZON = 120
RULES = dict(schema="kinetiq.ferry.protocol/1", horizon=HORIZON, closure_tick=36,
             decision_windows=[[1, 35], [36, 75], [76, 120]],
             attempts_per_resident=3, max_generated_tokens=192,
             score="first_verified_arrival_at_or_before_deadline")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def integer(v, low, high):
    return type(v) is int and low <= v <= high


def mapping(v, keys):
    return type(v) is dict and set(v) == set(keys)


def valid_hash(s):
    return isinstance(s, str) and re.fullmatch("[0-9a-f]{64}", s) is not None and len(set(s)) > 1


def fingerprint(obj):
    raw = json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return hashlib.sha256(raw).hexdigest()


def unique(pairs):
    row = {}
    for key, value in pairs:
        require(key not in row, "duplicate JSON key: " + key)
        row[key] = value
    return row


def reject_constant(_):
    raise ValueError("non-finite JSON value")


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique,
                      parse_constant=reject_constant)


def by_actor(value):
    return dict.fromkeys(RESIDENTS, value)


def plan():
    blocks = []
    for i, seed in enumerate(SEEDS):
        runs = [{"condition": ARMS[a][0], "policy": ARMS[a][1]} for a in ORDER[i % 4]]
        # Each Latin order occurs once with each potential closure side.
        side = ("west", "east")[(i + i // 4) % 2]
        blocks.append(dict(seed=seed, closure_side=side, initial_sha256=None,
                           deadlines=by_actor(None), order=runs))
    return dict(rules=RULES.copy(), design_sha256=None, blocks=blocks)


def freeze(p):
    expected = plan()
    require(mapping(p, expected) and fingerprint(p["rules"]) == fingerprint(RULES),
            "protocol fields or scoring rules changed")
    require(valid_hash(p["design_sha256"]), "supply the frozen design manifest SHA-256")
    require(type(p["blocks"]) is list and len(p["blocks"]) == len(SEEDS), "need 8 blocks")
    seen = set()
    runs = []
    for b, spec in zip(p["blocks"], expected["blocks"]):
        require(mapping(b, spec) and all(fingerprint(b[k]) == fingerprint(spec[k])
                                         for k in ("seed", "order", "closure_side")),
                "block identity, side or order changed")
        initial = b["initial_sha256"]
        require(valid_hash(initial) and initial not in seen, "expected unique initial state per seed")
        seen.add(initial)
        require(mapping(b["deadlines"], RESIDENTS) and
                all(integer(n, 1, HORIZON) for n in b["deadlines"].values()),
                "need eight fixed integer deadlines per seed")
        for arm in b["order"]:
            runs.append(dict(seq=len(runs) + 1, seed=b["seed"], **arm,
                             initial_sha256=initial, status="not_run", end_tick=0,
                             integrity="unchecked", evidence_sha256=None,
                             arrivals=by_actor(None), attempts=by_actor(0), accepted=by_actor(0),
                             overrides=0, fallback_choices=0))
    return dict(schema="kinetiq.ferry.results/1", protocol_sha256=fingerprint(p), runs=runs)


def score(p, results):
    template = freeze(p)
    require(mapping(results, template) and
            all(results[k] == template[k] for k in ("schema", "protocol_sha256")),
            "summary does not match frozen protocol")
    require(type(results["runs"]) is list and len(results["runs"]) == len(template["runs"]),
            "retain all 32 rows, including not_run")
    deadlines = {b["seed"]: b["deadlines"] for b in p["blocks"]}
    seen, values, attempts, choices, coverage, excluded = set(), {}, 0, 0, [], []
    for row, ref in zip(results["runs"], template["runs"]):
        label = "row %d: " % ref["seq"]
        require(mapping(row, ref) and all(fingerprint(row[k]) == fingerprint(ref[k])
                for k in ("seq", "seed", "policy", "condition", "initial_sha256")),
                label + "unexpected fields, mismatched state, or changed run order")
        seed, policy, cond = row["seed"], row["policy"], row["condition"]
        status, end = row["status"], row["end_tick"]
        require(status in ("not_run", "interrupted", "complete") and
                row["integrity"] in ("checked", "unchecked", "failed"), label + "unknown status")
        require(integer(end, 0, HORIZON) and (status != "complete" or end == HORIZON),
                label + "invalid final tick")
        if status == "not_run":
            require(fingerprint(row) == fingerprint(ref), label + "nonempty not_run row")
        else:
            evidence = row["evidence_sha256"]
            require(valid_hash(evidence) and evidence not in seen, label + "missing or reused evidence")
            seen.add(evidence)
        require(all(integer(row[k], 0, 0) for k in ("overrides", "fallback_choices")),
                label + "manual or mixed control is outside the primary study")
        require(all(mapping(row[k], RESIDENTS) for k in ("arrivals", "attempts", "accepted")),
                label + "resident IDs do not match")
        on_time = active = 0
        for actor in RESIDENTS:
            tick = row["arrivals"][actor]
            require(tick is None or integer(tick, 1, end), label + "invalid arrival tick")
            on_time += int(tick is not None and tick <= deadlines[seed][actor])
            n, a = row["attempts"][actor], row["accepted"][actor]
            require(integer(n, 0, 3 if policy == "local_ai" else 0) and integer(a, 0, n),
                    label + "AI calls or accepted choices inconsistent")
            attempts += n
            choices += a
            active += int(a > 0)
        if policy == "local_ai":
            coverage.append(dict(seed=seed, condition=cond, actors_with_accepted_choice=active))
        if status == "complete" and row["integrity"] == "checked":
            values[(seed, cond, policy)] = on_time
        else:
            excluded.append(dict(seq=row["seq"], status=status, integrity=row["integrity"]))
    # Keep unverified trips in the denominator. Unknown worlds contribute 0..8.
    bounds = {}
    for cond, policy in ARMS:
        counts = [values[(s, cond, policy)] for s in SEEDS if (s, cond, policy) in values]
        total = len(RESIDENTS) * len(SEEDS)
        bounds[cond + "/" + policy] = dict(verified_worlds=len(counts), scheduled_trips=total,
            minimum_verified_on_time=sum(counts),
            upper_including_unknown=sum(counts) + (len(SEEDS)-len(counts))*len(RESIDENTS))
    output = dict(protocol_sha256=results["protocol_sha256"], verified_worlds=len(values),
                  model_attempts=attempts, accepted_model_choices=choices,
                  live_choice_coverage=coverage, unresolved=excluded, trip_bounds=bounds,
                  scope="Summary arithmetic only. Independent trace review required.")
    if excluded:
        return dict(output, status="incomplete_or_unverified")
    contrasts = {}
    for cond in CONDITIONS:
        rows = []
        for s in SEEDS:
            u, a = [values[(s, cond, policy)] for policy in POLICIES]
            rows.append(dict(seed=s, utility=u, local_ai=a, delta_pp=(a-u)*100/len(RESIDENTS)))
        ds = [r["delta_pp"] for r in rows]
        contrasts[cond] = dict(per_seed=rows, mean_delta_pp=sum(ds)/len(ds),
                               wins=sum(x > 0 for x in ds), ties=ds.count(0),
                               losses=sum(x < 0 for x in ds))
    shifts = [{"seed": a["seed"], "difference_in_differences_pp": b["delta_pp"]-a["delta_pp"]}
              for a, b in zip(contrasts["calm"]["per_seed"], contrasts["closure"]["per_seed"])]
    return dict(output, status="summary_complete", contrasts=contrasts, paired_changes=shifts,
                closure_minus_calm_delta_pp=sum(s["difference_in_differences_pp"] for s in shifts)/len(shifts))


def main(argv):
    if argv == ["plan"]:
        result = plan()
    elif len(argv) == 2 and argv[0] == "freeze":
        result = freeze(read(argv[1]))
    elif len(argv) == 3 and argv[0] == "score":
        result = score(read(argv[1]), read(argv[2]))
    else:
        raise ValueError("use plan | freeze PROTOCOL.json | score PROTOCOL.json RESULTS.json")
    print(json.dumps(result, indent=2, allow_nan=False))
    return 2 if result.get("status") == "incomplete_or_unverified" else 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except (ValueError, OSError, TypeError, RecursionError) as exc:
        print("Invalid study input:", exc, file=sys.stderr)
        sys.exit(1)
