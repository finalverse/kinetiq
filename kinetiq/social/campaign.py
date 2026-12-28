"""One-way freeze, run and read-only reconstruction. No repeated slots."""

from pathlib import Path
from hashlib import sha256
from time import time
import subprocess
from kinetiq.ferry.intent import encode, fingerprint
from kinetiq.ferry.ledger import exclusive
from kinetiq.ferry.world import scenario, stream
from kinetiq.crossing.planner import Delegate, MODEL, PIN
from kinetiq.crossing.verify import require
from . import study
from .vault import HOME, PLAN, TRUST, BINARY, run
from .session import blank, update, ACTORS
from .audit import inspect


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def sources():
    base = Path("kinetiq")
    paths = [Path("uv.lock"), Path("pyproject.toml"), PLAN / "protocol.md"]
    for folder in ("social", "crossing", "ferry"):
        paths.extend((base / folder).glob("*.py"))
    paths.extend([*base.glob("*.py"), *(p for p in Path("integrations/residency").iterdir() if p.is_file())])
    return {str(p): digest(p) for p in sorted(paths)}


def design():
    ext = Path("../ai-gateway")
    files = [ext / s for s in ("fabric.py", "fabric_budget.py", "capabilities.json")]
    files += [
        Path("../finalverse/tools/living/scheduler.py"),
        Path("../_workspace/sentience/MODEL-RESIDENCY-POLICY.json"),
    ]
    return dict(
        model=MODEL,
        pin=PIN,
        sources=sources(),
        external={f.name: digest(f) for f in files},
        host=digest(BINARY),
        assets={p.name: digest(p) for p in sorted((HOME / "assets").glob("*")) if p.is_file()},
        rig=study.read(HOME / "rig.json"),
        schema="social/1",
        reference="af2ffb3a207da3aeece24d4ea13678971cef5f7b",
    )


def preflight():
    code = """import fabric,json
row=fabric.route('resident')
print(json.dumps([row['id'],row['digest'],fabric.CAPABILITIES['context']]))"""
    import json

    row = json.loads(
        subprocess.check_output([__import__("sys").executable, "-B", "-c", code], cwd="../ai-gateway")
    )
    require(row[:2] == [MODEL, PIN] and row[2] >= 4096, "Model route changed")


def layout(seed, day, rig):
    # Repeat the resident's embodiment and blend stable service tastes with fresh trip noise.
    draw = seed if day == 7 else (1 << 51) + int(fingerprint([seed, day])[:12], 16)
    target = scenario(draw, rig)
    recurring = scenario((1 << 52) + seed, rig)
    for a, t in target["trips"].items():
        profile = recurring["trips"][a]
        t.update(body=profile["body"], care=round(0.72 * profile["care"] + 0.28 * t["care"], 3))
    return target


def history(i, seed, rig, create=False):
    books = blank()
    proof = []
    for day in range(1, 7):
        spec = dict(
            scope=seed,
            day=day,
            arm="U01",
            layout=layout(seed, day, rig),
            shock=stream(seed, day, "road").choice([None, None, "east", "west"]),
        )
        path = HOME / "warm" / str(i) / str(day)
        if create:
            run(path, spec, rig, blank())
        row, _, lessons = inspect(path, spec, rig, blank())
        update(books, lessons)
        proof.append(row["evidence_sha256"])
    checkpoint = dict(scope=seed, books=books, proof=proof)
    f = HOME / "warm" / str(i) / "checkpoint.json"
    if create:
        exclusive(f, encode(checkpoint))
    require(study.read(f) == checkpoint, "Bad checkpoint")
    return books, fingerprint(checkpoint)


def freeze():
    d = study.read(PLAN / "design.json")
    require(d == design(), "Design drift")
    preflight()
    p = study.plan(digest(PLAN / "design.json"))
    exclusive(HOME / "template.json", encode(p))
    for i, b in enumerate(p["blocks"]):
        seed = b["seed"]
        _, past = history(i, seed, d["rig"], True)
        plan = layout(seed, 7, d["rig"])
        b.update(
            initial_sha256=fingerprint(plan),
            history_sha256=past,
            deadlines={a: t["deadline"] for a, t in plan["trips"].items()},
        )
        print("checkpoint", i + 1, flush=True)
    empty = study.freeze(p)
    exclusive(PLAN / "plan.json", encode(p))
    exclusive(PLAN / "empty.json", encode(empty))
    exclusive(TRUST / "pins", encode([p["design_sha256"], study.digest(p)]))


def inputs():
    d, p = (study.read(PLAN / k) for k in ("design.json", "plan.json"))
    require(
        d["sources"] == sources()
        and p["design_sha256"] == digest(PLAN / "design.json")
        and [p["design_sha256"], study.digest(p)] == study.read(TRUST / "pins")
        and study.freeze(p) == study.read(PLAN / "empty.json"),
        "Protocol drift",
    )
    return d, p


def spec_for(r, block, rig, revision):
    seed = block["seed"]
    start = layout(seed, 7, rig)
    require(
        r["initial_sha256"] == fingerprint(start)
        and block["deadlines"] == {a: t["deadline"] for a, t in start["trips"].items()},
        "Layout",
    )
    return dict(
        seq=r["seq"],
        scope=seed,
        day=7,
        arm=r["arm"],
        checkpoint=r["history_sha256"],
        layout=start,
        shock=block["closure_side"] if r["condition"] == "closure" else None,
        revision=revision,
    )


def campaign():
    d, p = inputs()
    require(design() == d, "Runtime drift")
    preflight()
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    require(not subprocess.check_output(["git", "status", "--porcelain"]), "Dirty deployment")
    root = HOME / "primary"
    root.mkdir(mode=0o700)
    exclusive(TRUST / "execution", encode([revision, study.digest(p), time()]))
    provider = Delegate("../ai-gateway")
    ledger = study.freeze(p)
    try:
        for r in ledger["runs"]:
            n = r["seq"]
            block = (n - 1) // 16
            if n % 16 == 1:
                books, past = history(block, r["seed"], d["rig"])
            require(past == r["history_sha256"], "Checkpoint mismatch")
            spec = spec_for(r, p["blocks"][block], d["rig"], revision)
            path = root / str(n)
            if (root / "STOP").exists():
                break
            try:
                run(path, spec, d["rig"], books, provider, cancel=lambda: (root / "STOP").exists())
                result, _, _ = inspect(path, spec, d["rig"], books)
                r.update(result)
            except Exception as err:
                import traceback

                traceback.print_exc()
                failure = dict(error=type(err).__name__, seq=n, markers=[f.name for f in path.glob("call-*")])
                exclusive(root / f"error-{n}.json", encode(failure))
                for name in failure["markers"]:
                    r["calls"][name[-1]] = 1
                r.update(status="interrupted", integrity="failed", evidence_sha256=fingerprint(failure))
            exclusive(root / f"row-{n}.json", encode(r))
            print(n, r["arm"], r["status"], sum(r["live"].values()), flush=True)
    finally:
        provider.close()
        exclusive(root / "ledger.json", encode(ledger))
        exclusive(root / "summary.json", encode(study.score(p, ledger)))


def verify(root, out):
    d, p = inputs()
    ledger = study.freeze(p)
    revision, pin, last = study.read(TRUST / "execution")
    require(pin == study.digest(p), "Revision")
    out.mkdir(mode=0o700)
    for r in ledger["runs"]:
        n = r["seq"]
        block = (n - 1) // 16
        if n % 16 == 1:
            books, past = history(block, r["seed"], d["rig"])
        require(past == r["history_sha256"], "Warmup drift")
        spec = spec_for(r, p["blocks"][block], d["rig"], revision)
        row, data, _ = inspect(root / str(n), spec, d["rig"], books)
        require(last <= data["start"], "Order")
        last = data["end"]
        r.update(row)
        require(r == study.read(root / f"row-{n}.json"), "Different summary")
        exclusive(out / f"{n}.json", encode(data))
    require(ledger == study.read(root / "ledger.json"), "Ledger")
    exclusive(out / "results.json", encode(ledger))
    exclusive(out / "score.json", encode(study.score(p, ledger)))
