"""Trusted host. Model process receives only bounded menu bytes. All paths are local."""

from pathlib import Path
import time
from hashlib import sha256

from kinetiq.ferry.cell import Cell
from kinetiq.ferry.intent import encode, fingerprint
from kinetiq.ferry.ledger import Trial, exclusive, sign
from kinetiq.ferry.world import scenario
from .engine import Crossing
from .planner import decision, Delegate, delegate, twin, MODEL, PIN
from . import study

ACTORS = "ABCDEFGH"
HOME = Path("dist/phase7")
TRUST = Path.home() / ".kinetiq-crossing-issuers"
PLAN = Path("studies/crossing-1")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def sources():
    base = Path(__file__).parent.parent
    return {
        str(path.relative_to(base)): digest(path)
        for path in [
            *(base / "ferry").glob("*.py"),
            *(
                base / "crossing" / name
                for name in ("__init__.py", "study.py", "planner.py", "trial.py", "engine.py", "verify.py")
            ),
        ]
    }


def design(root=HOME):
    return dict(
        schema="crossing/2",
        protocol=digest(PLAN / "protocol.md"),
        sources=sources(),
        host=digest(root / "host/cohort"),
        rig=study.read(root / "rig.json"),
        model=MODEL,
        pin=PIN,
        admission=digest(Path("../ai-gateway/fabric.py")),
        reference="08c495537364b4a38395b75890ff53ed520e8e19",
    )


def schedule():
    frozen = study.read(PLAN / "design.json")
    if frozen != design():
        raise ValueError("Design drift")
    plan = study.plan(digest(PLAN / "design.json"))
    for block in plan["blocks"]:
        layout = scenario(block["seed"], frozen["rig"])
        block.update(
            initial_sha256=fingerprint(layout),
            deadlines={a: t["deadline"] for a, t in layout["trips"].items()},
        )
    exclusive(PLAN / "plan.json", encode(plan))
    exclusive(PLAN / "empty.json", encode(study.freeze(plan)))
    exclusive(TRUST / "pins", encode([plan["design_sha256"], study.digest(plan)]))


def inputs():
    d = study.read(PLAN / "design.json")
    p = study.read(PLAN / "plan.json")
    pins = [digest(PLAN / "design.json"), study.digest(p)]
    if (
        d["sources"] != sources()
        or p["design_sha256"] != pins[0]
        or pins != study.read(TRUST / "pins")
        or d["protocol"] != digest(PLAN / "protocol.md")
        or study.freeze(p) != study.read(PLAN / "empty.json")
    ):
        raise ValueError("Frozen pins")
    return d, p


def specification(row, d, p):
    block = p["blocks"][(row["seq"] - 1) // 8]
    layout = scenario(block["seed"], d["rig"])
    if fingerprint(layout) != row["initial_sha256"] or block["deadlines"] != {
        a: t["deadline"] for a, t in layout["trips"].items()
    }:
        raise ValueError("Scenario mismatch")
    return dict(
        layout=layout,
        arm=row["arm"],
        seq=row["seq"],
        design=p["design_sha256"],
        shock=block["closure_side"] if row["condition"] == "closure" else None,
    )


def mandate(raw):
    import json

    return dict(plan=fingerprint(json.loads(raw)), route=json.loads(raw)["guard_exit"], kind="decide")


def transition(w, obs, decisions, grants):
    if set(decisions) != set(obs):
        raise ValueError("Missing decision")
    codes = {a: r["executed"] for a, r in decisions.items()}
    frame = w.apply(obs, codes)
    actions = {a: dict(kind="decide", proposal=fingerprint(r)) for a, r in decisions.items() if codes[a]}
    event = dict(n=w.t, actions=actions, frame=frame, decisions=decisions, grants=grants)
    if any(r[0] == "settle" for r in frame["notes"]):
        effect = dict(
            id="jetty-assembly", crew=w.light["owners"], site=w.lit, candidate=w.rig["lamp"]["mesh"], tick=w.t
        )
        event["effect"] = effect
        for a in effect["crew"]:
            actions[a] = dict(kind="work", effect=fingerprint(effect))
    return event


def snapshot(w):
    return [w.people, w.light, w.inbox, {a: d.__dict__ for a, d in w.deals.items()}]


def run(path, spec, rig, binary, provider=None, stop=lambda: False, hook=lambda x: None, trust=TRUST):
    w = Crossing(spec["layout"], rig, spec["shock"])
    t = Trial.create(path, trust, ACTORS, spec)
    sessions = {a: t.session(a) for a in ACTORS}
    keys = [fingerprint([a, t.world])[:32] for a in ACTORS]
    started = time.time()
    counter = {k: study.roster(0) for k in ("calls", "live", "changed", "guard_changes", "fallback")}
    arm = spec["arm"]
    try:
        with Cell(binary, t.world, keys) as native:
            for n in range(1, 121):
                if stop():
                    raise InterruptedError
                obs = w.begin(n)
                grants = {
                    a: t.permit(sessions[a], "decide", mandate(raw), n)
                    for a, raw in obs.items()
                    if mandate(raw)["route"]
                }
                decisions = {}
                for a in w.order():
                    if a not in obs:
                        continue
                    if stop():
                        raise InterruptedError
                    raw = obs[a]
                    tic = time.monotonic()
                    if arm.startswith("H") and delegate(raw):
                        exclusive(path / f"call-{n}-{a}", encode([fingerprint(mandate(raw)), time.time_ns()]))
                        counter["calls"][a] += 1
                        source, k = provider.choose(raw) if provider else ("unavailable", None)
                    else:
                        source, k = "rules", twin(raw)
                    r = decision(raw, arm, source, k, round(1000 * (time.monotonic() - tic), 3), a in grants)
                    decisions[a] = r
                    counter["live"][a] += int(source == "live")
                    counter["changed"][a] += int(r["changed"])
                    counter["guard_changes"][a] += int(r["guarded"])
                if stop():
                    raise InterruptedError
                if any(raw != w.observe(a) for a, raw in obs.items()):
                    raise ValueError("Stale plan")
                for a, g in grants.items():
                    t.authorize(g, a, "decide", mandate(obs[a]), n, int(time.time()), True)
                event = transition(w, obs, decisions, grants)
                if n % 60 == 0:
                    event["native"] = native.project(
                        n // 60, [(not p["arrived"], *p["pos"]) for p in w.people.values()]
                    )
                reserve = any(r[0] == "reserve" for r in event["frame"]["notes"])
                if reserve:
                    hook("before_reservation")
                if "effect" in event:
                    hook("after_install")
                permits = {a: t.permit(sessions[a], v["kind"], v, n) for a, v in event["actions"].items()}
                t.append(
                    event,
                    permits,
                    {a: o.decode() for a, o in obs.items()},
                    snapshot(w) if n % 20 == 0 else None,
                    hook,
                )
                if reserve:
                    hook("after_reservation")
                if w.light["status"] == "carry":
                    hook("during_carry")
                if "effect" in event:
                    hook("settled_unacknowledged")
        proof = sign(
            t.signers["access"],
            dict(
                head=t.head,
                scope=t.world,
                keys=t.spec["keys"],
                seq=spec["seq"],
                start=started,
                end=time.time(),
                spec=fingerprint(spec),
            ),
        )
        exclusive(path / "proof.json", encode(proof))
        return dict(
            **counter,
            boarded={a: p["arrived"] for a, p in w.people.items()},
            helpers=sorted(a for a, p in w.people.items() if p["helped"]),
            useful=any(p["uses"] for p in w.people.values()),
            evidence_sha256=fingerprint(proof),
            status="complete",
            end_second=120,
            integrity="checked",
        )
    finally:
        t.close()


def campaign():
    from .verify import inspect

    d, p = inputs()
    if d != design():
        raise ValueError("Runtime drift")
    out = HOME / "primary"
    out.mkdir(mode=0o700)
    ledger = study.freeze(p)
    provider = Delegate("../ai-gateway")
    try:
        for row in ledger["runs"]:
            seq = row["seq"]
            path = out / str(seq)
            spec = specification(row, d, p)
            try:
                if row["arm"].startswith("H"):
                    provider.yield_capacity(lambda: (out / "STOP").exists())
                result = run(
                    path, spec, d["rig"], HOME / "host/cohort", provider, lambda: (out / "STOP").exists()
                )
                independent, _ = inspect(path, spec, d["rig"])
                if result != independent:
                    raise ValueError("Independent count mismatch")
                row.update(result)
            except Exception as exc:
                import traceback

                traceback.print_exc()
                failure = dict(
                    seq=seq, reason=type(exc).__name__, calls=[f.name for f in path.glob("call-*")]
                )
                exclusive(out / f"failure-{seq}.json", encode(failure))
                for k in failure["calls"]:
                    row["calls"][k[-1]] += 1
                row.update(status="interrupted", integrity="failed", evidence_sha256=fingerprint(failure))
            exclusive(out / f"row-{seq}.json", encode(row))
            print(seq, row["status"], row["arm"], sum(row["calls"].values()), flush=True)
            if (out / "STOP").exists():
                break
    finally:
        provider.close()
        exclusive(out / "results.json", encode(ledger))
        exclusive(out / "score.json", encode(study.score(p, ledger)))
