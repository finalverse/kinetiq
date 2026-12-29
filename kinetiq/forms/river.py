"""Private trajectories rehearsed against the real reducer. No future shock or future votes."""

from copy import deepcopy
from dataclasses import asdict, replace
from math import dist
from kinetiq.ferry.intent import fingerprint
from kinetiq.crossing.engine import Crossing, swept, walk
from kinetiq.social.engine import Pier
from kinetiq.social.policy import candidates
from .planner import vacate


class Unsafe(ValueError):
    pass


def poses(w):
    return fingerprint(
        [
            w.light,
            w.closed,
            w.people,
            w.forms,
            {a: asdict(v) for a, v in w.deals.items()},
            w.layout["ordering"],
        ]
    )


def separation(w, old, prev, x):
    """Check all parties including released person and both endpoints, in relative motion."""
    crew = x["next"]
    out = x["proposer"]
    now = {a: p["pos"] for a, p in w.people.items()}
    radius = {a: max(0.25, w.rig["bodies"][p["body"]]["span"] / 2 + 0.05) for a, p in w.people.items()}
    margin = 10.0
    for a in sorted(set(crew + [out])):
        for b in now:
            if a != b:
                margin = min(
                    margin, swept(old[a], now[a], old[b], now[b]) - max(0.62, radius[a] + radius[b] + 0.02)
                )
    for a in now:
        margin = min(
            margin, swept(old[a], now[a], prev, w.light["pos"]) - max(0.87, 0.52 + radius[a] + 0.01)
        )
    if margin < 0:
        raise Unsafe("sweep")
    return round(margin, 6)


class River(Pier):
    def __init__(self, layout, rig, shock=None):
        super().__init__(layout, rig, shock)
        self.forms = {a: "carrier" for a in self.people}
        self.way = []
        self.reviewed = False
        self.steps = 0

    def ground(self, x):
        crew = x["next"]
        a = x["proposer"]
        seat = x["old"].index(a)
        b = crew[seat]
        if self.light["crew"] != x["old"] or self.closed == x["site"] or self.forms[b] != "carrier":
            raise Unsafe("revision")
        self.shift = x
        self.deals = {
            q: replace(
                self.deals[p],
                work="relief",
                start_by=self.t + 1,
                release=x["until"],
                revision=fingerprint(x),
                expires=self.t,
            )
            for p, q in zip(x["old"], crew)
        }
        self.dispatch(a, x["exit"])
        lamp = self.light["pos"]
        pos = self.people[a]["pos"]
        step = vacate(pos, lamp, seat, self.layout["trips"][a]["speed"])
        self.people[a]["path"][:0] = [step, [step[0], lamp[1] + 2.1]]
        self.people[b].update(path=[], goal=None, helped=True)
        self.light.update(crew=crew[:], age=0, status="approach")
        side = 2 * seat - 1
        self.way = [self.people[b]["pos"]]
        if x["detour"]:
            self.way.extend(
                [[lamp[0] + side * 1.65, lamp[1] + 1.9], [lamp[0] + side * 1.65, lamp[1] - 0.24]]
            )

    def carry(self, notes):
        if (
            self.shift
            and self.light["status"] == "approach"
            and self.way
            and self.light["crew"] == self.shift["next"]
        ):
            a = self.shift["incoming"]
            p = self.people[a]
            p["pos"] = walk(p["pos"], self.way[0], self.layout["trips"][a]["speed"])
            if p["pos"] == self.way[0]:
                self.way.pop(0)
            return []
        return super().carry(notes)

    def step(self, obs, codes):
        before = self.light["pos"]
        old = {a: p["pos"] for a, p in self.people.items()}
        checking = (
            self.shift
            and self.light["crew"] == self.shift["next"]
            and all(d.work == "relief" or self.t >= 36 for d in self.deals.values())
        )
        f = Crossing.apply(self, obs, codes)
        if checking:
            f["margin"] = separation(self, old, before, self.shift)
            if f["contact"] and before != self.light["pos"]:
                self.steps += 1
                if self.steps == 1:
                    f["notes"].append(["resume", *self.shift["next"]])
            if any(r[0] == "grip" for r in f["notes"]):
                f["notes"].append(["regrip", *self.shift["next"]])
        return f

    def predict(self, a):
        failures = []
        for _, b in candidates(self, a):
            if self.forms[b] != "carrier":
                continue
            for detour in (False, True):
                try:
                    return self.trace(a, b, detour), failures
                except Unsafe as exc:
                    failures.append(str(exc))
        return None, failures

    def trace(self, a, b, detour):
        sim = deepcopy(self)
        sim.shock = None
        sim.hold = True
        stamps = []
        for i in range(2):
            if i:
                sim.t += 1
            sim.step({}, {})
            if not sim.deals:
                raise Unsafe("hold")
            stamps.append(poses(sim))
        sim.hold = False
        l = self.light
        crew = l["crew"].copy()
        crew[crew.index(a)] = b
        x = dict(
            kind="relief",
            proposer=a,
            incoming=b,
            old=l["crew"].copy(),
            next=crew,
            site=l["side"],
            exit=l["side"],
            by=self.t + 1,
            start=self.t + 2,
            until=37,
            detour=detour,
            origin=poses(self),
            stamps=stamps,
            geometry="pier/1",
            load="pier-unit",
            bodies=[self.rig["bodies"][self.people[q]["body"]]["form"] for q in crew],
        )
        sim.ground(x)
        minimum = 10.0
        while sim.t < 62 and sim.deals:
            sim.t += 1
            f = sim.step({}, {})
            minimum = min(minimum, f["margin"])
        if not sim.light["paid"] or not sim.steps:
            raise Unsafe("continuation")
        end = sim.t
        # Simulate advertised routes and the real FIFO gate. Renewals and closure are unknown.
        while sim.t < 120 and any(not sim.people[q]["arrived"] for q in crew + [a]):
            sim.t += 1
            sim.step({}, {})
        eta = {q: sim.people[q]["arrived"] or 121 for q in crew + [a]}
        return dict(
            x,
            margin=minimum,
            done=end,
            eta=eta,
            steps=end - self.t,
            later=any(p["uses"] for q, p in sim.people.items() if q not in crew + [a]),
            conditional="unchanged traffic, votes and routes",
        )

    def replies(self):
        x = self.pending
        if not x or self.t != x["by"]:
            return {}
        return {
            a: dict(
                terms=fingerprint(x),
                accept=self.layout["trips"][a]["care"] >= 0.42
                and x["eta"][a] <= self.layout["trips"][a]["deadline"],
            )
            for a in sorted(x["eta"])
        }

    def advance(self, obs, picks, proposal, answers):
        notes = []
        if proposal:
            if (
                self.exchanged
                or proposal["origin"] != poses(self)
                or self.trace(proposal["proposer"], proposal["incoming"], proposal["detour"]) != proposal
            ):
                raise Unsafe("foreign terms")
            self.pending = proposal
            self.exchanged = True
            notes.append(["propose", "relief", proposal["proposer"]])
        if (
            self.pending
            and not proposal
            and (self.t != self.pending["by"] or poses(self) != self.pending["stamps"][0])
        ):
            self.pending = None
            notes.append(["cancel"])
        if not obs and any(p["key"] in ("leave", "down") for p in picks.values()):
            self.pending = None
            self.drop(self.notices, "withdraw")
            for a, r in picks.items():
                if r["key"] == "down":
                    self.people[a].update(goal=None, path=[])
        self.hold = bool(self.pending)
        if self.shift and self.deals:
            # Execute on an isolated state first so even a late crossing cannot leak one unsafe frame.
            try:
                deepcopy(self).step(obs, {a: picks[a]["key"] for a in obs})
            except Unsafe:
                self.drop(self.notices, "sweep")
        f = self.step(obs, {a: picks[a]["key"] for a in obs})
        if self.pending and not proposal:
            x = self.pending
            if (
                poses(self) == x["stamps"][1]
                and answers == self.replies()
                and answers
                and set(answers) == set(x["eta"])
                and all(v["terms"] == fingerprint(x) and v["accept"] for v in answers.values())
            ):
                self.ground(x)
                notes.extend([["ground", x["proposer"]], ["amended", "relief", *x["next"]]])
            else:
                notes.append(["rejected"])
            self.pending = None
        self.builders.update(self.light["crew"])
        f["notes"] = notes + [r for r in f["notes"] if r[0] != "use" or r[1] not in self.builders]
        f.update(
            after=self.light["crew"][:],
            after_status=self.light["status"],
            forms=self.forms.copy(),
            contracts={a: asdict(v) for a, v in self.deals.items()},
            state=fingerprint([f["state"], self.light, self.pending, self.shift, self.people, self.forms]),
        )
        return f
