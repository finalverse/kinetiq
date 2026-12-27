from copy import deepcopy
import math

import pytest

from kinetiq.ferry.intent import fingerprint, utility
from kinetiq.ferry.world import World, scenario, eta, rehearsal, BOARD
from kinetiq.ferry.run import result, update


@pytest.fixture
def rig():
    grips = [{"palm":[.34,1.06,.24],"error":0},{"palm":[-.34,1.06,.24],"error":0}]
    return {"bodies":[dict(span=.32,grips=deepcopy(grips)) for _ in range(8)],"lamp":{"mesh":"fixture"}}


def advance(w):
    obs=w.begin(w.t+1)
    return update(w,obs,{a:result(o,"utility",utility(o)) for a,o in obs.items()},"utility")


def test_counterfactual(rig):
    a,b=[World(scenario(11,rig),rig,shock) for shock in (None,"east")]
    for _ in range(35):
        assert advance(a)==advance(b)
    assert a.closed is None
    for _ in range(85):
        advance(a)
        advance(b)
    assert b.closed=="east" and a.closed is None
    assert all(p["pos"]==BOARD for p in a.people.values() if p["arrived"])


def test_forecast_and_failure_are_read_only(rig):
    w=World(scenario(11,rig),rig)
    body=rig["bodies"][0]
    old=fingerprint(w.people)
    assert rehearsal(body,"west",0,[0,1],1)["ok"]
    assert not rehearsal(dict(body,span=.39),"west",0,[0,1],1)["ok"]
    assert fingerprint(w.people)==old
    while w.t<25 and w.light["status"]!="carry":
        advance(w)
    assert len(w.light["crew"])==2
    position=w.light["pos"]
    w.begin(w.t+1)
    frame=w.step({},revoked=w.light["crew"][:1])
    assert frame["light"]["status"]=="stock" and frame["light"]["pos"]==position
    assert not frame["contact"] and not w.light["paid"]


def test_missing_actor_and_no_answer(rig):
    w=World(scenario(15,rig),rig)
    obs=w.begin(1)
    with pytest.raises(ValueError):
        update(w,obs,{},"local_ai")
    pos=deepcopy(w.people)
    update(w,obs,{a:result(o,"timeout",None) for a,o in obs.items()},"local_ai")
    assert pos==w.people


def test_no_shock_or_private_field_in_request(rig):
    from kinetiq.ferry.planner import request
    w=World(scenario(14,rig),rig,"east")
    w.people["A"]["mail"].append("test-canary")
    obs=w.begin(1)
    assert "test-canary" in request(obs["A"])["text"]
    for actor in "BCDEFGH":
        text=request(obs[actor])["text"]
        assert all(term not in text for term in ("test-canary","closure","seed","deadline_tick"))


def test_development_cases(rig):
    results={k:[] for k in ("silent","fast","west","east","loop")}
    for seed in range(11,16):
        for policy in results:
            w=World(scenario(seed,rig),rig,"west" if seed%2 else "east")
            for tick in range(1,121):
                obs=w.begin(tick)
                selected={}
                for a,o in obs.items():
                    if policy=="silent":
                        continue
                    best=min((c for c in o.options if c.action in ("go","withdraw","keep")),key=lambda c:c.seconds)
                    if policy in ("west","east","loop"):
                        best=next((c for c in o.options if c.action in ("offer","keep","go" if policy=="loop" else "offer")
                                   and c.target==policy),best)
                    selected[a]=best
                w.step(selected)
            results[policy].append(sum(0<(p["arrived"] or 121)<=w.layout["trips"][a]["deadline"]
                                       for a,p in w.people.items()))
            for side in ("east","west"):
                trip=w.layout["trips"]["A"]
                assert eta(trip,[0,0],side,None,side)<eta(trip,[0,0],side,None,None)
                assert math.dist(BOARD,trip["origin"])>70
    assert sum(results["loop"])>0 and sum(results["silent"])==0
    assert all(min(rows)<8 for rows in results.values())
