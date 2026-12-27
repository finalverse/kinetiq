"""No world references in a decision. Translate a finite local menu, never arbitrary commands."""
from dataclasses import dataclass
from hashlib import sha256
import json
import math


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def fingerprint(value):
    return sha256(encode(value)).hexdigest()


@dataclass(frozen=True)
class Option:
    action: str
    target: str
    seconds: float
    effort: float = 0
    benefit: float = 0

    def public(self):
        return dict(action=self.action, target=self.target, estimated_seconds=round(self.seconds, 1),
                    work=self.effort, possible_benefit=self.benefit)


@dataclass(frozen=True)
class Observation:
    revision: str
    remaining: int
    concern: float
    options: tuple[Option, ...]
    notices: tuple[str, ...] = ()

    def menu(self):
        if not 0 < len(self.options) <= 24 or len(self.notices) > 8:
            raise ValueError("Observation bounds")
        return {f"m{i}": o for i, o in enumerate(self.options)}

    def public(self):
        return dict(seconds_left=self.remaining, service_preference=self.concern,
                    local_signs=list(self.notices), choices={k: v.public() for k, v in self.menu().items()})

    def resolve(self, answer, revision):
        if (revision != self.revision or type(answer) is not dict or set(answer) != {"choose"}
                or not isinstance(answer["choose"], str) or answer["choose"] not in self.menu()):
            raise ValueError("Stale or invalid choice")
        return self.menu()[answer["choose"]]


def utility(obs):
    def value(item):
        o = item[1]
        if not math.isfinite(o.seconds + o.effort + o.benefit):
            raise ValueError("Invalid estimate")
        late = max(0, o.seconds - obs.remaining)
        return 45 * (late == 0) - o.seconds - 1.6 * late - o.effort + obs.concern * o.benefit
    return {"choose": max(obs.menu().items(), key=value)[0]}


def rotation(count, tick):
    if not 1 <= count <= 128 or tick < 1:
        raise ValueError("Scheduler bounds")
    return [(i + tick - 1) % count for i in range(count)]
