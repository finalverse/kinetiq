"""Private operator. Witness each decision before movement and pair each paid effect with two work grants."""

from pathlib import Path
from time import time, time_ns, perf_counter
import json
from kinetiq.ferry.intent import fingerprint, encode
from kinetiq.ferry.ledger import Trial, exclusive, sign
from kinetiq.ferry.cell import Cell
from kinetiq.crossing.verify import require
from .session import evening, ACTORS
from .session import PROMPT

HOME = Path("dist/phase9")
TRUST = Path.home() / ".kinetiq-forms-issuers"
PLAN = Path("studies/forms-1")
BINARY = HOME / "host/cohort"


def envelope(spec, books):
    return dict(spec=spec, history={a: fingerprint(books[a]) for a in ACTORS})


def actions(record):
    items = {}
    for a, r in record["picks"].items():
        if r["key"] is not None:
            items[a] = dict(kind="decide", choice=fingerprint(r), proposal=fingerprint(record["terms"]))
    for a, r in record["answers"].items():
        items[a] = dict(kind="decide", answer=fingerprint(r))
    return items


def work(f, rig):
    l = f["frame"]["light"]
    return dict(id="pier-unit", crew=l["owners"], site=l["side"], tick=f["n"], mesh=rig["lamp"]["mesh"])


def run(path, spec, rig, books, model=None, hook=lambda x: None, cancel=lambda: False,
        *, anchors=None, binary=None, executor=None):
    t = Trial.create(path, anchors or TRUST, ACTORS, envelope(spec, books))
    sessions = {a: t.session(a) for a in ACTORS}
    start = time()
    buffer = []

    def write(kind, data, items, private=None, effect=None):
        event = dict(n=t.n + 1, phase=kind, data=data, actions=items)
        if effect:
            event.update(effect=effect)
        grants = {a: t.permit(sessions[a], item["kind"], item, event["n"]) for a, item in items.items()}
        t.append(
            event, grants, private or {}, failure=(lambda x: hook("inside") if x == "before_ack" else None)
        )

    def choose(a, raw):
        exclusive(path / ("call-" + a), encode([fingerprint(json.loads(raw)), time_ns()]))
        hook("request")
        tic = perf_counter()
        source, key = model.choose(raw, PROMPT) if model else ("unavailable", None)
        hook("dispatch")
        ms = round(1000 * (perf_counter() - tic), 4)
        exclusive(
            path / ("receipt-" + a),
            encode(sign(t.signers["access"], [t.world, a, fingerprint(json.loads(raw)), source, key, ms])),
        )
        return source, key, ms

    def flush():
        if buffer:
            effect = None
            last = buffer[-1]
            items = {}
            if any(x[0] == "settle" for x in last["frame"]["notes"]):
                effect = work(last, rig)
                items = {a: dict(kind="work", effect=fingerprint(effect)) for a in effect["crew"]}
            write("steps", buffer, items, effect=effect)
            buffer.clear()
            if effect:
                hook("lost_ack")

    def save(kind, x):
        if cancel():
            raise InterruptedError
        if kind == "before":
            if x["picks"] or x["answers"]:
                flush()
                write("assent", x, actions(x))
                if x["terms"]:
                    hook("proposal")
                if x["answers"]:
                    hook("response")
        elif kind == "after":
            n = x["n"]
            f = x["frame"]
            if n % 60 == 0:
                x["native"] = native.project(n // 60, [(not p[3], *p[0]) for p in f["people"].values()])
            buffer.append(x)
            if n % 15 == 0 or f["notes"] or n in (17, 18):
                flush()
                for note in f["notes"]:
                    hook(note[0])
        else:
            flush()
            items = {a: dict(kind="decide", remember=fingerprint(v)) for a, v in x.items()}
            write("memory", {a: v["id"] for a, v in x.items()}, items, x)
            hook("memory")

    try:
        keys = [fingerprint([t.world, spec["scope"], a])[:32] for a in ACTORS]
        with Cell(binary or BINARY, t.world, keys) as native:
            _, lessons = (executor or evening)(spec, rig, books, choose, save)
        proof = sign(
            t.signers["access"],
            dict(head=t.head, world=t.world, spec=fingerprint(t.spec), start=start, end=time()),
        )
        exclusive(path / "proof.json", encode(proof))
        return lessons
    finally:
        t.close()
