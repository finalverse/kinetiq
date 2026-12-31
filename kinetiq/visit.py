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
        self._people, self._left = {}, {}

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

    def record(self, person, row):
        p = self._people[person]
        if row["outcome"] != "refused":
            p["trials"] += 1
            p["seated"] += row["outcome"] == "seated"

    def leave(self, person):
        """The record closes here. The claim repeats only what this dock saw."""
        p = self._left[person] = self._people.pop(person)
        return dict(schema="kinetiq.visit/1", body=digest(p["lengths"]), lengths=dict(p["lengths"]), method=p["method"], trials=p["trials"], seated=p["seated"])

    def people(self):
        return sorted(self._people)
