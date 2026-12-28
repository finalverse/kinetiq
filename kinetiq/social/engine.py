"""Reference reducer. A two-second exchange holds a stationary payload, then reapproaches from the ground."""

from dataclasses import replace, asdict
from kinetiq.crossing.engine import Crossing
from kinetiq.ferry.intent import fingerprint
from .policy import candidates, reply


class Pier(Crossing):
    def __init__(self, layout, rig, shock=None):
        super().__init__(layout, rig, shock)
        self.pending = None
        self.hold = False
        self.shift = None
        self.exchanged = False
        self.builders = set()

    def begin(self, n, revoked=()):
        obs = super().begin(n, revoked)
        if self.pending and not self.deals:
            self.pending = None
            self.notices.append(["cancel"])
        if n == 17:
            return {a: self.observe(a) for a in self.light["crew"]}
        return obs

    def carry(self, notes):
        if self.hold and self.deals:
            # Validate the original grip at zero velocity. Only the payload clock pauses.
            state = self.light.copy()
            self.light.update(status="grip", age=0)
            contact = super().carry(notes)
            if contact:
                self.light.update(state)
            return contact
        return super().carry(notes)

    def proposal(self, picks):
        if self.t != 17 or self.exchanged or self.light["status"] != "carry":
            return None
        if any(r["key"] in ("leave", "down", None) for r in picks.values()):
            return None
        for a in self.order():
            if a not in picks:
                continue
            key = picks[a]["key"]
            if key not in ("relief", "shorten"):
                continue
            crew = list(self.light["crew"])
            seats = crew.copy()
            steps = 0
            if key == "relief":
                steps, b = candidates(self, a)[0]
                seats[crew.index(a)] = b
            side = self.light["side"]
            return dict(
                kind=key,
                geometry="pier/1",
                site=side,
                old=crew,
                next=seats,
                proposer=a,
                steps=steps,
                exit=side,
                exit_eta=picks[a]["view"]["exit"] + 2,
                by=18,
                start=19,
                until=25 if key == "shorten" else 37,
                revision=fingerprint([self.t, self.light, [asdict(self.deals[b]) for b in crew]]),
            )
        return None

    def replies(self):
        x = self.pending
        if not x or self.t != x["by"]:
            return {}
        return {a: dict(**reply(self, x, a), terms=fingerprint(x)) for a in sorted(set(x["old"] + x["next"]))}

    def advance(self, obs, picks, proposed=None, answers=None):
        self.hold = False
        notes = []
        if self.t == 17:
            if proposed:
                if self.proposal(picks) != proposed:
                    raise ValueError("Foreign amendment")
                self.pending = proposed
                self.exchanged = True
                notes.append(["propose", proposed["kind"], proposed["proposer"]])
            quitting = [a for a, r in picks.items() if r["key"] in ("leave", "down", None)]
            if quitting:
                self.drop(notes, "withdraw")
                for a in quitting:
                    if picks[a]["key"] in ("down", None):
                        self.people[a].update(path=[], goal=None)
            obs = {}
        elif answers and (not self.pending or self.t != self.pending["by"]):
            raise ValueError("Stale response")
        self.hold = bool(self.pending)
        # Unavailable deliberation never creates travel or work.
        f = super().apply(obs, {a: picks[a]["key"] for a in obs})
        if self.pending and not self.deals:
            notes.append(["cancel"])
            self.pending = None
        if self.t == 18 and self.pending:
            x = self.pending
            expected = self.replies()
            if (
                answers == expected
                and all(v["accept"] for v in answers.values())
                and self.light["crew"] == x["old"]
            ):
                self.shift = x
                new = {}
                for a, b in zip(x["old"], x["next"]):
                    new[b] = replace(
                        self.deals[a],
                        work=x["kind"],
                        start_by=19,
                        release=x["until"],
                        revision=fingerprint(x),
                        expires=18,
                    )
                    if b != a:
                        self.dispatch(a, x["exit"])
                        self.people[b].update(path=[], goal=None, helped=True)
                self.deals = new
                if x["kind"] == "relief":
                    self.light.update(crew=x["next"][:], age=0, status="approach")
                    notes.append(["ground", x["proposer"]])
                notes.append(["amended", x["kind"], *x["next"]])
            else:
                notes.append(["rejected"])
            self.pending = None
        # Record a postdecision view without mutating earlier contact samples.
        self.builders.update(self.light["crew"])
        f["notes"] = notes + f["notes"]
        if self.shift and self.shift["kind"] == "relief" and any(r[0] == "grip" for r in f["notes"]):
            if self.light["crew"] == self.shift["next"]:
                f["notes"].append(["regrip", *self.light["crew"]])
        # Phase 07 counted non-owners. Exclude every earlier builder here.
        f["notes"] = [r for r in f["notes"] if r[0] != "use" or r[1] not in self.builders]
        f.update(
            after=list(self.light["crew"]),
            after_status=self.light["status"],
            contracts={a: asdict(v) for a, v in self.deals.items()},
            state=fingerprint([f["state"], self.light, self.pending, self.shift, self.people]),
        )
        return f
