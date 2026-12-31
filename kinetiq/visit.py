"""A body arrives at another authority.

Each dock keeps its own people and measures for itself. What a carrier brings is
a claim: it can be read and it opens nothing. Moving the person, exactly once,
is the hosts' protocol and not this module's business.
"""

from .shared import METHODS, capacity, stride
from .state import digest

LENGTHS = ("height", "shoulder", "across", "leg", "arm", "forefoot")
CLAIM = {"schema", "body", "lengths", "method", "trials", "seated"}


class Dock:
    def __init__(self, name, method):
        if method not in METHODS:
            raise ValueError("Unknown method")
        self.name, self.method = name, method
        self._people, self._left, self._agreed = {}, {}, {}

    def admit(self, person, measured, claim=None):
        """`measured` is this dock's own measurement. A claim that contradicts it is refused."""
        if person in self._people:
            raise ValueError("Already here")
        lengths = {k: float(measured[k]) for k in LENGTHS}
        if claim is not None:
            if set(claim) != CLAIM or claim["schema"] != "kinetiq.visit/1" or claim["method"] not in METHODS:
                raise ValueError("Unreadable claim")
            if claim["body"] != digest(claim["lengths"]) or set(claim["lengths"]) != set(LENGTHS):
                raise ValueError("Damaged claim")
            if any(abs(claim["lengths"][k] - lengths[k]) > 0.01 for k in LENGTHS):
                raise ValueError("Another body")
        self._people[person] = dict(
            lengths=lengths,
            grip_n=float(measured["grip_n"]),
            method=claim["method"] if claim else self.method,
            trials=0,
            seated=0,
            heard=dict(trials=claim["trials"], seated=claim["seated"]) if claim else None,
        )
        return self.limits(person)

    def limits(self, person):
        """From this dock's measurement alone. `cleared` needs a load seated here."""
        p = self._people[person]
        body = p["lengths"] | {"grip_n": p["grip_n"]}
        return dict(step=round(stride(body), 4), kilograms=round(capacity(body), 2), cleared=p["seated"] > 0, method=p["method"])

    def measure(self, person, measured):
        """A new measurement: another hand, a displaced grip. What was seated with the old one is history."""
        p = self._people[person]
        p.update(lengths={k: float(measured[k]) for k in LENGTHS}, grip_n=float(measured["grip_n"]), trials=0, seated=0)
        self._forget(person)
        return self.limits(person)

    def _forget(self, person):
        self._agreed = {k: v for k, v in self._agreed.items() if person not in v["pair"]}

    def propose(self, first, second, kilograms):
        """Terms for these two bodies and this load. Any other pair, body or load is another proposal."""
        if first == second or not 0 < kilograms <= sum(self.limits(p)["kilograms"] for p in (first, second)):
            raise ValueError("Not a load for these two")
        limits = {p: self.limits(p) for p in (first, second)}
        measured = {p: self._people[p]["lengths"] | {"grip_n": self._people[p]["grip_n"]} for p in (first, second)}
        terms = dict(pair=[first, second], kilograms=float(kilograms), step=min(v["step"] for v in limits.values()), bodies={p: digest(m) for p, m in measured.items()})
        self._agreed.setdefault(digest(terms), dict(terms, yes=set()))
        return digest(terms), terms

    def accept(self, person, key):
        """Each carrier answers alone. An answer to terms that no longer stand is refused."""
        if key not in self._agreed or person not in self._agreed[key]["pair"]:
            raise ValueError("No such agreement")
        self._agreed[key]["yes"].add(person)

    def lift(self, key):
        """The terms, once, when both have said yes to exactly these."""
        a = self._agreed.get(key)
        if a is None or a["yes"] != set(a["pair"]):
            raise ValueError("Both must agree first")
        del self._agreed[key]
        return {k: a[k] for k in ("pair", "kilograms", "step")}

    def record(self, person, row):
        p = self._people[person]
        if row["outcome"] != "refused":
            p["trials"] += 1
            p["seated"] += row["outcome"] == "seated"

    def leave(self, person):
        """The record closes here. The claim repeats only what this dock saw."""
        p = self._left[person] = self._people.pop(person)
        self._forget(person)
        return dict(schema="kinetiq.visit/1", body=digest(p["lengths"]), lengths=dict(p["lengths"]), method=p["method"], trials=p["trials"], seated=p["seated"])

    def people(self):
        return sorted(self._people)
