"""Unscored disjoint fixtures. No changes to the locked Last Ferry control."""

import json
from statistics import mean
from kinetiq.ferry.world import World, scenario
from kinetiq.ferry.intent import utility, encode
from kinetiq.crossing.engine import Crossing
from kinetiq.crossing.planner import twin, Delegate, PROMPT
from kinetiq.crossing.trial import HOME, study


def simulation(layout, rig, policy, closure=None):
    w = (World if policy == "old" else Crossing)(layout, rig, closure)
    for n in range(1, 121):
        obs = w.begin(n)
        if policy == "old":
            w.step({a: o.resolve(utility(o), o.revision) for a, o in obs.items()})
        else:

            def choose(raw):
                options = json.loads(raw)["options"]
                return (
                    twin(raw)
                    if policy == "twin"
                    else min((k for k in options if k.startswith("go_")), key=lambda k: options[k]["eta"])
                )

            w.apply(obs, {a: choose(raw) for a, raw in obs.items()})
    return sum((p["arrived"] or 121) <= layout["trips"][a]["deadline"] for a, p in w.people.items())


def fixture(layout, rig, kind):
    w = Crossing(layout, rig)
    trial = None
    for n in range(1, 121):
        obs = w.begin(n)
        keys = {}
        if n == 1:
            key = {"detour": "go_loop", "wait": "wait", "withdraw": "offer_east"}.get(kind, "offer_east")
            if kind == "withdraw":
                key = "offer_east"
            keys["A"] = key
            if kind in ("match", "withdraw"):
                keys["H"] = "offer_east"
            o = json.loads(obs["A"])["options"][key]
            trial = o["unmatched"] if kind == "solo" else o["eta"]
        if n == 36 and kind == "match" and w.deals:
            keys = dict(A="keep_east", H="keep_east")
        if n == 36 and kind == "wait":
            choices = json.loads(obs["A"])["options"]
            keys["A"] = min((k for k in choices if k.startswith("go_")), key=lambda k: choices[k]["eta"])
        if n == 36 and kind == "withdraw" and w.deals:
            keys = {"A": "go_east", "H": "keep_east"}
            trial = json.loads(obs["A"])["options"]["go_east"]["eta"]
        w.apply(obs, keys)
    step = w.people["A"]["queue"]
    return max(74, step + 1) - trial if step else None


def main():
    rig = study.read(HOME / "rig.json")
    layouts = [scenario(i, rig) for i in range(701, 713)]
    for policy in ("old", "earliest", "twin"):
        print(
            policy,
            [sum(simulation(x, rig, policy, side) for x in layouts) for side in (None, "east", "west")],
        )
    for kind in ("solo", "detour", "match", "wait", "withdraw"):
        errors = [fixture(x, rig, kind) for x in layouts]
        valid = [v for v in errors if v is not None]
        print(kind, errors, round(mean(valid), 2), round(mean(map(abs, valid)), 2))
    provider = Delegate("../ai-gateway")
    try:
        for x in layouts[:5]:
            obs = Crossing(x, rig).begin(1)["A"]
            facts = json.loads(obs)
            rev = {**facts, "options": dict(reversed(list(facts["options"].items())))}
            hidden = {k: v for k, v in facts.items() if k not in ("deadline", "guard_exit")}
            hidden["options"] = {
                k: {a: b for a, b in v.items() if a not in ("last", "slack")}
                for k, v in facts["options"].items()
            }
            old = "Choose a route before your deadline. Invite or wait to stay here. Choose one option ID.\n"
            print(
                "probe",
                len(obs) + len(PROMPT),
                [
                    provider.choose(raw, prompt)
                    for raw, prompt in [
                        (obs, PROMPT),
                        (obs, old),
                        (json.dumps(rev, separators=(",", ":")).encode(), PROMPT),
                        (encode(hidden), PROMPT),
                    ]
                ],
                flush=True,
            )
    finally:
        provider.close()


if __name__ == "__main__":
    main()
