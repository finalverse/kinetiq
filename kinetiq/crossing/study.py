#!/usr/bin/env python3
"""The Second Crossing. Paired 2 x 2 experiment planner and summary checker.
This tool validates arithmetic and structure. The event verifier is separate.
"""
import hashlib
import json
import math
from pathlib import Path
from random import Random
import sys

ROSTER = "ABCDEFGH"
ARMS = ("U0", "H0", "U1", "H1")
CONDITIONS = ("calm", "closure")
ORDER = ((0, 1, 3, 2), (1, 2, 0, 3), (2, 3, 1, 0), (3, 0, 2, 1))
WINDOWS = ("1", "36", "76")
RULES = {"protocol":"kinetiq.crossing/1", "blocks":16, "windows":[1,36,76],
         "horizon":120, "opening":74, "max_calls_per_actor":3,
         "max_generated_tokens_per_call":32, "primary":"H1-U1",
         "interval":"percentile_block_10000_seed_7007"}


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def digest(obj):
    return sha(canonical(obj))


def valid_hash(s):
    return type(s) is str and len(s)==64 and len(set(s))>1 and all(c in "0123456789abcdef" for c in s)


def fields(x, keys):
    return type(x) is dict and set(x) == set(keys)


def integer(x, a, b):
    return type(x) is int and a <= x <= b


def unique(pairs):
    out = {}
    for k,v in pairs:
        check(k not in out, "duplicate field " + k)
        out[k] = v
    return out


def nonfinite(_):
    raise ValueError("nonfinite value")


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"), object_pairs_hook=unique,
                      parse_constant=nonfinite)


def roster(value):
    return dict.fromkeys(ROSTER, value)


def plan(design):
    check(valid_hash(design), "invalid design SHA-256")
    # Deterministic fresh block identifiers from the precommitted design.
    blocks=[]
    for i in range(16):
        seed = 1000000 + int(digest([design, "crossing-1", i])[:12], 16)
        side = ("west","east")[(i//8 + i%2)%2]
        conditions = CONDITIONS if (i//4)%2==0 else CONDITIONS[::-1]
        order = [{"condition":c, "arm":ARMS[j]} for c in conditions
                 for j in ORDER[(i+CONDITIONS.index(c)*2)%4]]
        blocks.append(dict(seed=seed, closure_side=side, order=order,
                           initial_sha256=None, deadlines=roster(None)))
    check(len({b["seed"] for b in blocks})==16, "seed collision, invalidate this version")
    return dict(rules=RULES.copy(), design_sha256=design, blocks=blocks)


def freeze(p):
    check(fields(p, ["rules","design_sha256","blocks"]), "wrong plan fields")
    expected=plan(p["design_sha256"])
    check(canonical(p["rules"])==canonical(RULES), "altered rules")
    check(type(p["blocks"]) is list and len(p["blocks"])==16, "need 16 blocks")
    initials=set()
    rows=[]
    for b, spec in zip(p["blocks"],expected["blocks"]):
        check(fields(b,spec) and all(canonical(b[k])==canonical(spec[k]) for k in
              ("seed","closure_side","order")), "changed seed, side or schedule")
        initial=b["initial_sha256"]
        check(valid_hash(initial) and initial not in initials, "missing or duplicate initial digest")
        initials.add(initial)
        check(fields(b["deadlines"],ROSTER) and all(integer(t,80,118) for t in b["deadlines"].values()),
              "need eight v1-range deadlines")
        for a in b["order"]:
            rows.append(dict(seq=len(rows)+1, seed=b["seed"], **a, initial_sha256=initial,
                status="not_run", integrity="unchecked", end_second=0, evidence_sha256=None,
                boarded=roster(None), helpers=[], useful=False, manual_overrides=0,
                **{k:roster(0) for k in ("calls","live","changed","fallback","guard_changes")}))
    return dict(schema="kinetiq.crossing.results/1",protocol_sha256=digest(p), runs=rows)


def mean(numbers):
    return math.fsum(numbers)/len(numbers)


def interval(points):
    # Resample whole seeds. Both weather conditions stay together.
    r=Random(7007)
    sample=sorted(mean(r.choices(points,k=len(points))) for _ in range(10000))
    return [sample[249],sample[9749]]


def compare(values, seeds, weights):
    rows=[]
    for seed in seeds:
        pp={c:100*sum(w*values[seed,c,a]["on_time"]/8 for a,w in weights.items()) for c in CONDITIONS}
        rows.append(dict(seed=seed, **pp, pooled_pp=mean(list(pp.values()))))
    ds=[r["pooled_pp"] for r in rows]
    return {"by_seed":rows, "mean_pp":mean(ds), "calm_pp":mean([r["calm"] for r in rows]),
            "closure_pp":mean([r["closure"] for r in rows]),
            "wins_ties_losses":[sum(v>0 for v in ds),ds.count(0),sum(v<0 for v in ds)]}


def score(p, report):
    blank=freeze(p)
    check(fields(report,blank) and all(report[k]==blank[k] for k in ("schema","protocol_sha256")),
          "wrong report or protocol digest")
    check(type(report["runs"]) is list and len(report["runs"])==128,"keep 128 slots")
    seeds=[b["seed"] for b in p["blocks"]]
    times={b["seed"]:b["deadlines"] for b in p["blocks"]}
    values={}
    missing=[]
    evidence=set()
    all_calls=0
    for row, ref in zip(report["runs"],blank["runs"]):
        msg="slot %s: "%ref["seq"]
        check(fields(row,ref) and all(canonical(row[k])==canonical(ref[k]) for k in
              ("seq","seed","arm","condition","initial_sha256")),msg+"slot mismatch or unexpected fields")
        arm=row["arm"]
        seed=row["seed"]
        status=row["status"]
        checked=row["integrity"]
        t=row["end_second"]
        check(status in ("complete","interrupted","not_run") and checked in ("checked","unchecked","failed")
              and integer(t,0,120) and (status!="complete" or t==120),msg+"bad status or time")
        if status=="not_run":
            check(canonical(row)==canonical(ref),msg+"modified empty slot")
        else:
            key=row["evidence_sha256"]
            check(valid_hash(key) and key not in evidence,msg+"missing or reused evidence")
            evidence.add(key)
        check(integer(row["manual_overrides"],0,0),msg+"operator choice in primary campaign")
        check(type(row["helpers"]) is list and len(row["helpers"])<=8 and
              all(x in list(ROSTER) for x in row["helpers"]) and
              len(set(row["helpers"]))==len(row["helpers"]),msg+"invalid helper list")
        check(type(row["useful"]) is bool and (not row["useful"] or 2<=len(row["helpers"])<=8),
              msg+"useful project lacks helpers")
        metrics=("calls","live","changed","fallback","guard_changes")
        check(all(fields(row[k],ROSTER) for k in ("boarded",*metrics)),msg+"roster mismatch")
        successes=set()
        boarded=set()
        for a in ROSTER:
            when=row["boarded"][a]
            check(when is None or (integer(when,74,t) and when not in boarded),msg+"boarding gate or capacity")
            if when is not None:
                boarded.add(when)
                if when<=times[seed][a]:
                    successes.add(a)
            calls,live,changed,fallback,guard=[row[k][a] for k in metrics]
            ceiling=sum(s<=t for s in RULES["windows"]) if status=="complete" else 3
            if when is not None and when<=76:
                ceiling=min(ceiling,2)
            check(all(integer(x,0,ceiling) for x in (calls,live,changed,fallback,guard))
                  and changed<=live<=calls and live+fallback<=calls,msg+"inconsistent model counts")
            check(arm.startswith("H") or calls==0,msg+"AI in utility")
            check(arm.endswith("1") or guard==0,msg+"guard applied in unguarded arm")
        totals={k:sum(row[k].values()) for k in metrics}
        all_calls+=totals["calls"]
        if status!="complete" or checked!="checked":
            missing.append(dict(seq=row["seq"],status=status,integrity=checked))
            continue
        values[seed,row["condition"],arm]=dict(on_time=len(successes),
            helper_misses=len(set(row["helpers"])-successes), helpers=len(row["helpers"]),
            useful_worlds=int(row["useful"]), **totals)
    by_arm={}
    for arm in ARMS:
        cells=[v for (_,_,a),v in values.items() if a==arm]
        total={k:sum(v[k] for v in cells) for k in
               ("on_time","helper_misses","helpers","useful_worlds","calls","live","changed","fallback","guard_changes")}
        by_arm[arm]=dict(verified_worlds=len(cells),assigned_trips=256,
            on_time_bounds=[total["on_time"],total["on_time"]+8*(32-len(cells))],**total)
    out=dict(protocol_sha256=report["protocol_sha256"],verified_worlds=len(values),unresolved=missing,
             total_calls_including_incomplete=all_calls,by_arm=by_arm,
             scope="Summary checks only. Verify event evidence independently. No automatic promotion.")
    if missing:
        return dict(out,status="incomplete_or_unverified")
    contrasts={"H1-U1":{"H1":1,"U1":-1},"H0-U0":{"H0":1,"U0":-1},
               "U1-U0":{"U1":1,"U0":-1},"H1-H0":{"H1":1,"H0":-1},
               "interaction":{"H1":1,"U1":-1,"H0":-1,"U0":1}}
    results={k:compare(values,seeds,w) for k,w in contrasts.items()}
    primary=results["H1-U1"]
    primary["seed_bootstrap_95_pp"]=interval([r["pooled_pp"] for r in primary["by_seed"]])
    h,u=by_arm["H1"],by_arm["U1"]
    checks=dict(uplift_at_least_5pp=primary["mean_pp"]>=5,
        positive_lower_endpoint=primary["seed_bootstrap_95_pp"][0]>0,
        helper_misses_not_higher=h["helper_misses"]<=u["helper_misses"],
        useful_worlds_not_lower=h["useful_worlds"]>=u["useful_worlds"],
        changed_live_choice_present=h["changed"]>0)
    return dict(out,status="summary_complete",contrasts=results,numeric_checks=checks)


def main(args):
    if len(args)==2 and args[0]=="plan":
        data=Path(args[1]).read_bytes()
        check(data.strip(),"empty design manifest")
        out=plan(sha(data))
    elif len(args)==2 and args[0]=="freeze":
        out=freeze(read(args[1]))
    elif len(args)==3 and args[0]=="score":
        out=score(read(args[1]),read(args[2]))
    else:
        raise ValueError("use plan DESIGN | freeze PLAN.json | score PLAN.json RESULTS.json")
    print(json.dumps(out,indent=2,allow_nan=False))
    return 2 if out.get("unresolved") else 0


if __name__=="__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except (ValueError,TypeError,OSError,RecursionError) as e:
        print("Invalid study input:",e,file=sys.stderr)
        sys.exit(1)
