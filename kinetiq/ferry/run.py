"""Frozen campaign harness. Never replace an occupied trial slot or call a model in replay."""
from copy import deepcopy
from hashlib import sha256
import json
import math
from pathlib import Path
import time
from uuid import uuid4

from . import study
from .cell import Cell
from .intent import encode, fingerprint, utility
from .ledger import Trial, exclusive
from .planner import Fabric, MODEL, PIN
from .world import World, scenario, BOARD, SOCKET, HAND_LIMIT

ACTORS = study.RESIDENTS
FAILURES = ("deferred","unavailable","rejected","timeout")


def result(obs, source, answer, ms=0):
    action = obs.resolve(answer,obs.revision) if answer else None
    return dict(source=source, code=answer["choose"] if answer else None,
                action=action.action if action else "abstain", target=action.target if action else None,
                observation=fingerprint(obs.public()), revision=obs.revision, ms=ms)


def replay_choice(o, r, policy):
    if set(r) != {"source","code","action","target","observation","revision","ms"}:
        raise ValueError("Unrecognized evidence")
    if r["source"] not in (("utility",) if policy=="utility" else ("live",*FAILURES)):
        raise ValueError("Unapproved decision source")
    answer={"choose":r["code"]} if r["code"] is not None else None
    if (r["source"] in FAILURES) != (answer is None) or r["revision"]!=o.revision:
        raise ValueError("Invalid abstention")
    if result(o,r["source"],answer,r["ms"])!=r or (policy=="utility" and answer!=utility(o)):
        raise ValueError("Decision mismatch")
    return o.resolve(answer,o.revision) if answer else None


def update(world, observations, decisions, policy):
    if observations.keys()!=decisions.keys():
        raise ValueError("Missing opportunity")
    valid = {a:replay_choice(observations[a],r,policy) for a,r in decisions.items()}
    choices = {a:o for a,o in valid.items() if o}
    frame=world.step(choices)
    actions={a:dict(kind="decide", proposal=fingerprint(decisions[a])) for a in choices}
    event=dict(n=world.t,frame=frame,decisions=decisions,actions=actions)
    if any(row[0]=="settle" for row in frame["notes"]):
        crew=world.light["owners"]
        effect=dict(id="jetty-assembly",crew=crew,site=world.lit,
                    candidate=world.rig["lamp"]["mesh"], tick=world.t)
        event["effect"]=effect
        for a in crew:
            actions[a]=dict(kind="work",effect=fingerprint(effect))
    return event


def run_world(path, anchors, spec, rig, binary, provider, stop=lambda: False, hook=lambda _:None):
    w=World(spec["layout"],rig,spec["shock"])
    t=Trial.create(path,anchors,ACTORS,spec)
    sessions={a:t.session(a) for a in ACTORS}
    keys=[fingerprint([t.world,a])[:32] for a in ACTORS]
    policy=spec["policy"]
    started=time.time()
    try:
        with Cell(binary,t.world,keys) as native:
            for n in range(1,121):
                if stop():
                    raise InterruptedError
                obs=w.begin(n)
                decisions={}
                for a in w.order():
                    if a not in obs:
                        continue
                    if stop():
                        raise InterruptedError
                    start=time.monotonic()
                    if policy=="utility":
                        source,answer="utility",utility(obs[a])
                    else:
                        # Start record survives interruption, even before an answer is received.
                        exclusive(path/f"attempt-{n}-{a}",encode([obs[a].revision,time.time_ns()]))
                        source,answer=provider.choose(obs[a]) if provider else ("unavailable",None)
                    decisions[a]=result(obs[a],source,answer,round((time.monotonic()-start)*1000,2))
                if stop():
                    raise InterruptedError
                event=update(w,obs,decisions,policy)
                if n%60==0:
                    rows=[(not p["arrived"],*p["pos"]) for p in w.people.values()]
                    event["native"]=native.project(n//60,rows)
                if event.get("effect"):
                    hook("after_install")
                if any(k[0]=="reserve" for k in event["frame"]["notes"]):
                    hook("before_reservation")
                approvals={a:t.permit(sessions[a],item["kind"],item,n) for a,item in event["actions"].items()}
                private={a:dict(form=w.people[a]["body"], observation=o.public(), choice=decisions[a]["code"])
                         for a,o in obs.items()}
                t.append(event,approvals,private,deepcopy([w.people,w.light]) if n%20==0 else None,hook)
                if any(k[0]=="reserve" for k in event["frame"]["notes"]):
                    hook("after_reservation")
                if w.light["status"]=="carry":
                    hook("during_carry")
                if event.get("effect"):
                    hook("settled_unacknowledged")
        evidence=dict(start=started,finish=time.time(),scope=t.world,head=t.head,revision=t.n,
                      pins=t.spec["keys"],design=spec["design"])
        exclusive(path/"manifest.json",encode(evidence))
    finally:
        t.close()


def verify(path, anchors, spec, rig, *, complete=True):
    """No provider, renderer, native process, signer or live authority in this path."""
    t=Trial(path,anchors,readonly=True)
    try:
        if spec!=t.spec["initial"] or list(ACTORS)!=t.actors:
            raise ValueError("Trial substitution")
        w=World(spec["layout"],rig,spec["shock"])
        arrivals=study.by_actor(None)
        attempts, accepted = study.by_actor(0),study.by_actor(0)
        for event in t.events():
            tick=event["n"]
            obs=w.begin(tick)
            before=deepcopy(w.people)
            expected=update(w,obs,event["decisions"],spec["policy"])
            if tick%60==0:
                active=sum(not p["arrived"] for p in w.people.values())
                expected["native"]=[tick//60,8,active,832,0,0]
            if expected!=event or any(e>HAND_LIMIT for e in event["frame"]["contact"]):
                raise ValueError("Non-reproducible effect")
            if tick%20==0:
                snap=t.db.execute("SELECT snapshot FROM checkpoints WHERE n=?",(tick,)).fetchone()
                if not snap or snap[0]!=encode([w.people,w.light]):
                    raise ValueError("Checkpoint disagrees with replay")
            for a,r in event["decisions"].items():
                attempts[a]+=int(r["source"] in ("live","rejected","timeout"))
                accepted[a]+=int(r["source"]=="live")
            for a,p in w.people.items():
                if math.dist(before[a]["pos"],p["pos"]) > spec["layout"]["trips"][a]["speed"]+.00001:
                    raise ValueError("Motion discontinuity")
                if 74<=tick<=120 and math.dist(p["pos"],BOARD)<=spec["layout"]["threshold"]:
                    arrivals[a]=arrivals[a] or tick
                if p["arrived"]!=arrivals[a]:
                    raise ValueError("Boarding mismatch")
        if not complete:
            return t.n,w
        proof=json.loads((path/"manifest.json").read_bytes())
        if t.n!=120 or proof["head"]!=t.head or proof["scope"]!=t.world or proof["design"]!=spec["design"]:
            raise ValueError("Missing or invalid evidence")
        return dict(status="complete",end_tick=t.n,integrity="checked",arrivals=arrivals,
                    attempts=attempts,accepted=accepted,evidence_sha256=fingerprint(proof))
    finally:
        t.close()


def files():
    folder=Path(__file__).parent
    return {name:sha256((folder/name).read_bytes()).hexdigest() for name in
            ("cell.py","ledger.py","intent.py","planner.py","world.py","rig.py","run.py","study.py")}


def prepare(rig, root, native):
    protocol=study.plan()
    layouts={}
    for b in protocol["blocks"]:
        layout=scenario(b["seed"],rig)
        layouts[str(b["seed"])]=layout
        b.update(initial_sha256=fingerprint(layout),deadlines={a:p["deadline"] for a,p in layout["trips"].items()})
    design=dict(schema="kinetiq.ferry.design/1", files=files(), layouts=layouts, rig=rig,
                native=sha256(Path(native).read_bytes()).hexdigest(), policy=["utility/1","fabric/1",MODEL,PIN])
    protocol["design_sha256"]=fingerprint(design)
    exclusive(root/"design.json",encode(design))
    exclusive(root/"protocol.json",encode(protocol))
    exclusive(root/"blank.json",encode(study.freeze(protocol)))


def load(root):
    p=study.read(root/"protocol.json")
    d=study.read(root/"design.json")
    if (sha256((root/"design.json").read_bytes()).hexdigest()!=p["design_sha256"] or files()!=d["files"]
            or study.read(root/"blank.json")!=study.freeze(p)):
        raise ValueError("Frozen code or cohort mismatch")
    return p,d


def specification(row,p,d):
    layout=d["layouts"][str(row["seed"])]
    b=next(b for b in p["blocks"] if b["seed"]==row["seed"])
    if (fingerprint(layout)!=row["initial_sha256"] or
            b["deadlines"]!={a:t["deadline"] for a,t in layout["trips"].items()}):
        raise ValueError("Trip substitution")
    return dict(layout=layout,policy=row["policy"],shock=b["closure_side"] if row["condition"]=="closure" else None,
                design=p["design_sha256"],seq=row["seq"])


def campaign(freeze, out, anchors, binary, gateway):
    p,d=load(freeze)
    if sha256(Path(binary).read_bytes()).hexdigest()!=d["native"]:
        raise ValueError("Native build mismatch")
    out.mkdir(mode=0o700)
    provider=Fabric(gateway)
    ledger=study.freeze(p)
    try:
        for row in ledger["runs"]:
            path=out/str(row["seq"])
            spec=specification(row,p,d)
            try:
                run_world(path,anchors,spec,d["rig"],binary,provider,lambda:(out/"STOP").exists())
                row.update(verify(path,anchors,spec,d["rig"]))
            except InterruptedError:
                break
            except Exception as e:
                # Preserve the occupied slot and attempt markers. Never reroll.
                n=0
                try:
                    n,_=verify(path,anchors,spec,d["rig"],complete=False)
                except Exception:
                    pass
                failure=dict(seq=row["seq"],reason=type(e).__name__,tick=n,
                             started=len(list(path.glob("attempt-*"))))
                exclusive(out/f"failure-{row['seq']}.json",encode(failure))
                row.update(status="interrupted",end_tick=n,integrity="failed",evidence_sha256=fingerprint(failure))
            exclusive(out/f"slot-{row['seq']}.json",encode(row))
            print(row["seq"],row["status"],sum(row["accepted"].values()),flush=True)
    finally:
        provider.close()
        exclusive(out/"results.json",encode(ledger))
        exclusive(out/"summary.json",encode(study.score(p,ledger)))
