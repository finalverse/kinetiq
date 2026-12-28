"""Discrete ENU crossing. Decisions see one versioned byte string, never a World."""

from dataclasses import dataclass, asdict
from math import ceil, dist
import json
from kinetiq.ferry.intent import encode, fingerprint
from kinetiq.ferry.world import World, GATE, BOARD, ROUTES, SOCKET, WINDOWS, walk, speed, route, rehearsal
from .history import bound


def swept(p, q, x, y):
    # Minimum separation of two linearly moving points over the same substep.
    a, b = p[0] - x[0], p[1] - x[1]
    u, v = q[0] - y[0] - a, q[1] - y[1] - b
    k = max(0, min(1, -(a * u + b * v) / max(1e-18, u * u + v * v)))
    return dist([a + k * u, b + k * v], [0, 0])


def travel(trip, pos, side, old, lit):
    steps = 0
    for end in route(pos, side, old):
        while pos != end:
            steps += 1
            pos = walk(pos, end, speed(trip, side, pos, lit))
            if steps > 320:
                raise ValueError("Route bound")
    return steps


def timing(now, steps, deadline, queue):
    first = max(74, now + steps)
    expected = max(first, 74 + queue)
    return dict(
        steps=steps,
        board=first,
        queue=expected - first,
        eta=expected,
        slack=deadline - expected,
        last=deadline - steps,
    )


def stance(i, pos):
    return [round(pos[0] + (2 * i - 1) * 0.86, 6), round(pos[1] - 0.24, 6)]


@dataclass(frozen=True)
class Promise:
    site: str
    work: str
    start_by: int
    release: int
    exit: str
    revision: str
    expires: int


class Crossing(World):
    def __init__(self, layout, rig, shock=None):
        super().__init__(layout, rig, shock)
        self.deals = {}
        self.inbox = {a: [] for a in self.people}
        self.notices = []
        self.lane = 0

    def drop(self, notes, reason):
        for a, plan in self.deals.items():
            if plan.exit != self.closed and plan.exit in ROUTES:
                self.dispatch(a, plan.exit)
            else:
                self.people[a].update(path=[], goal=None)
        self.deals = {}
        if self.light["crew"]:
            self.release(notes, reason)

    def begin(self, tick, revoked=()):
        if tick != self.t + 1 or tick > 120:
            raise ValueError("Nonsequential clock")
        self.t = tick
        self.notices = []
        if tick == 36:
            self.closed = self.shock
        for a, p in self.people.items():
            self.inbox[a] = [m for m in self.inbox[a] if tick <= m[2]]
            if self.closed and p["goal"] == self.closed and p["pos"][1] < 52:
                p.update(path=[], goal=None)
                self.notices.append(["blocked", a])
        if self.deals:
            why = (
                "revoked"
                if set(revoked) & self.deals.keys()
                else "closure"
                if self.closed == self.light["side"]
                else "expired"
                if any(d.release <= tick for d in self.deals.values())
                else None
            )
            if why:
                self.drop(self.notices, why)
        for a in revoked:
            self.people[a].update(path=[], goal=None)
        return {
            a: self.observe(a)
            for a, p in self.people.items()
            if tick in WINDOWS and not p["arrived"] and p["queue"] is None and a not in revoked
        }

    def observe(self, a):
        p, l = self.people[a], self.light
        trip = self.layout["trips"][a]
        pos = p["pos"]
        deadline = trip["deadline"]
        now = self.t
        nxt = next((i for i in WINDOWS if i > now), 121)
        active = a in self.deals
        queue = sum(
            q["queue"] is not None and q["arrived"] is None and dist(pos, q["pos"]) <= 15
            for q in self.people.values()
        )
        nearby = sum(dist(pos, q["pos"]) <= 15 and not q["arrived"] for q in self.people.values()) - 1
        menu = {}
        grips = {}
        for side in ROUTES:
            if pos[1] >= 52 and side != "loop" or pos[1] < 52 and side == self.closed:
                continue
            name = "finish" if pos[1] >= 52 else side
            steps = travel(trip, pos, side, p["goal"], self.lit)
            plan = timing(now, steps, deadline, queue)
            menu["go_" + name] = dict(kind="withdraw" if active else "go", site=side, effort=0, **plan)
            if (
                side not in SOCKET
                or l["paid"]
                or dist(pos, l["pos"]) > 16
                or (l["crew"] and (not active or l["side"] != side))
            ):
                continue
            b = self.rig["bodies"][p["body"]]
            tests = [rehearsal(b, side, j, l["pos"], now) for j in (0, 1)]
            grips[side] = [v["limit"] for v in tests]
            if not all(v["ok"] for v in tests):
                continue
            # Approach duration includes the matching tick. No partner deadline is visible.
            approach = [max(1, ceil(dist(pos, stance(i, l["pos"])) / trip["speed"])) for i in (0, 1)]
            remaining = ceil(dist(l["pos"], SOCKET[side]) / 0.65)
            work = {
                "stock": max(approach) + remaining + 6,
                "approach": max(approach) + remaining + 6,
                "grip": remaining + 6 - l["age"],
                "carry": remaining + 4,
                "align": 4 - l["age"],
                "install": 2 - l["age"],
            }.get(l["status"], 0)
            home = max(travel(trip, stance(i, SOCKET[side]), side, None, side) for i in (0, 1))
            finish = now + work - 1
            kind = "keep" if active else "offer"
            projected = timing(now, work - 1 + home, deadline, queue)
            menu[kind + "_" + side] = dict(
                kind=kind,
                site=side,
                effort=work,
                unmatched=plan["eta"],
                exit=side,
                start_by=now,
                release=min(121, finish + 1 + (0 if active else 9)),
                expires=now,
                **projected,
            )
            if not active and now + max(approach) + 2 < plan["last"] < finish:
                menu["short_" + side] = {
                    **menu[kind + "_" + side],
                    "kind": "short",
                    "release": plan["last"],
                    "effort": plan["last"] - now,
                    "eta": None,
                    "slack": None,
                    "board": None,
                    "steps": None,
                    "last": None,
                    "queue": None,
                }
        route_options = {k: o for k, o in menu.items() if o["kind"] in ("go", "withdraw")}
        fast = min(route_options, key=lambda k: (route_options[k]["eta"], k))
        if not active:
            waiting = dict(
                site=None,
                effort=0,
                pause=nxt - now,
                optimistic=bound(pos, trip, nxt),
                **timing(nxt, route_options[fast]["steps"], deadline, queue),
            )
            menu["wait"] = dict(kind="wait", **waiting)
            if nearby and nxt <= 120:
                menu["ask"] = dict(kind="invite", **waiting)
        menu["stop"] = dict(kind="decline", site=None, effort=0, eta=None)
        # A resident's standing preference can authorize a narrow exit, never a job.
        exit_id = fast if trip["care"] <= 1.1 and route_options[fast]["slack"] >= 0 else None
        return encode(
            dict(
                version=2,
                now=now,
                next=nxt if nxt <= 120 else None,
                deadline=deadline,
                earliest=bound(pos, trip, now),
                nearby=nearby,
                care=trip["care"],
                grips=grips,
                guard_exit=exit_id,
                posted=self.closed,
                lit=self.lit,
                mail=self.inbox[a],
                promise=asdict(self.deals[a]) if active else None,
                notices=[r[0] for r in self.notices if a in r[1:]],
                options=menu,
            )
        )

    def apply(self, obs, codes, revoked=()):
        n, l = self.t, self.light
        notes = list(self.notices)
        outgoing = []
        bids = {side: [] for side in SOCKET}
        choices = {a: json.loads(obs[a])["options"][k] for a, k in codes.items() if k and a not in revoked}
        if self.deals and any(
            a in revoked or a in obs and choices.get(a, {}).get("kind") != "keep" for a in self.deals
        ):
            self.drop(notes, "withdraw")
        for a in self.order():
            if a in obs:
                self.inbox[a] = []
            if a in revoked:
                self.people[a].update(path=[], goal=None)
            if a not in choices:
                continue
            o = choices[a]
            p = self.people[a]
            k, s = o["kind"], o["site"]
            if k in ("go", "withdraw"):
                self.dispatch(a, s)
            elif k == "keep":
                if a in self.deals:
                    self.deals[a] = self.contract(o, obs[a])
            else:
                p.update(goal=None, path=[])
                if k in ("offer", "short"):
                    bids[s].append(a)
                if k == "invite":
                    for b, q in self.people.items():
                        if b != a and dist(q["pos"], p["pos"]) <= 15 and not q["arrived"]:
                            outgoing.append((b, [a, n, next(i for i in WINDOWS if i > n)]))
        for b, m in sorted(outgoing):
            self.inbox[b].append(m)
        if not l["paid"] and not l["crew"]:
            winner = next(
                (
                    choices[a]["site"]
                    for a in self.order()
                    if a in choices
                    and choices[a]["kind"] in ("offer", "short")
                    and len(bids[choices[a]["site"]]) >= 2
                ),
                None,
            )
            if winner:
                crew = sorted(bids[winner][:2], key=lambda a: self.people[a]["pos"][0])
                self.deals = {a: self.contract(choices[a], obs[a]) for a in crew}
                for actor in crew:
                    self.people[actor]["helped"] = True
                l.update(status="approach", side=winner, crew=crew, age=0)
                notes.append(["reserve", winner, *crew])
        for s, bidders in bids.items():
            for a in bidders:
                if a not in self.deals:
                    notes.append(["unmatched", a])
                    self.dispatch(a, s)
        crew = list(l["crew"])
        start = l["pos"]
        old = {a: p["pos"] for a, p in self.people.items()}
        if l["status"] == "carry":
            dest = walk(start, SOCKET[l["side"]], 0.65)
            if any(
                swept(pos, pos, start, dest) < 0.86
                or any(swept(pos, pos, stance(i, start), stance(i, dest)) < 0.61 for i in (0, 1))
                for a, pos in old.items()
                if a not in crew
            ):
                self.drop(notes, "occupied")
        samples = self.carry(notes)
        if crew and not l["crew"]:
            if l["paid"]:
                self.deals = {}
            else:
                self.drop(notes, "aborted")
        for a, p in self.people.items():
            if a in crew or a in revoked or not p["path"] or p["arrived"]:
                continue
            trip = self.layout["trips"][a]
            pos, side = p["pos"], p["goal"]
            v = speed(trip, side, pos, self.lit)
            end = walk(pos, p["path"][0], v)
            if crew and (
                swept(pos, end, start, l["pos"]) < 0.87
                or any(swept(pos, end, old[b], self.people[b]["pos"]) < 0.62 for b in crew)
            ):
                continue
            p["pos"] = end
            if (
                a not in l["owners"]
                and side == self.lit
                and self.lit
                and not p["uses"]
                and not crew
                and 18 <= pos[1] < 51
                and end[1] > pos[1]
                and dist(pos, end) > trip["speed"] * 0.47
            ):
                gain = travel(trip, pos, side, side, None) - travel(trip, pos, side, side, self.lit)
                if gain > 0:
                    p["uses"] = [n, gain]
                    notes.append(["use", a, gain])
            if end == p["path"][0]:
                p["path"].pop(0)
            if end == GATE:
                p.update(queue=n, path=[])
        queue = [
            a
            for a in self.order()
            if self.people[a]["queue"]
            and self.people[a]["queue"] < n
            and not self.people[a]["arrived"]
            and a not in revoked
        ]
        if queue and n >= 74:
            a = min(queue, key=lambda b: self.people[b]["queue"])
            self.people[a].update(pos=list(BOARD), arrived=n)
            notes.append(["board", a])
        deals = {a: asdict(d) for a, d in self.deals.items()}
        return dict(
            notes=notes,
            contact=samples,
            light={k: v for k, v in l.items() if k != "age"},
            people={a: [p["pos"], p["body"], p["goal"], p["arrived"]] for a, p in self.people.items()},
            closed=self.closed,
            deals=deals,
            state=fingerprint([n, self.people, l, self.inbox, deals, self.closed]),
        )

    @staticmethod
    def contract(o, raw):
        return Promise(
            o["site"],
            o["kind"],
            o["start_by"],
            o["release"],
            o["exit"],
            fingerprint(json.loads(raw)),
            o["expires"],
        )
