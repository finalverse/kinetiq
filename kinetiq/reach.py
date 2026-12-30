"""A different reach. Synthetic, bounded calibration and optional comparison stations.

Existing issuer, continuation, grip solver, movement and decision contracts remain
authoritative. The two controlled branches can only suppress an invitation.
"""

from math import dist, hypot, isfinite
from .forms.contract import recipe, check_action
from .forms.river import River, Unsafe
from .forms.session import evening
from .social.campaign import layout
from .ferry.world import stream
from .ferry.intent import fingerprint
from .crossing.verify import require

POLICIES = {"original": "A", "predictive": "B", "model": "C"}
STATIONS = {"near": 9, "bend": 12}
CONTROLS = ("silent", "delay")
# Independent scenario-issued work limits in metres, kg, metres per step.
# Calibrated palm error and span come from the actual rig, never visual style.
LIMITS = (
    (0.423, 6, 0.61),
    (0.426, 7, 0.62),
    (0.438, 8, 0.70),
    (0.440, 7, 0.73),
    (0.417, 6, 0.56),
    (0.433, 7, 0.65),
    (0.426, 6, 0.66),
    (0.437, 8, 0.70),
)


def capability(rig, index, hand, *, free=True, kind="carrier", per_hand=5.0, target=(0.34, 1.06, 0.24)):
    """Measure one load point against a fitted palm and the independent host envelope."""
    if (
        type(index) is not int
        or index not in range(8)
        or type(hand) is not int
        or hand not in (0, 1)
        or type(free) is not bool
        or type(per_hand) not in (int, float)
        or per_hand < 0
        or not isfinite(per_hand)
        or len(target) != 3
        or not all(type(x) in (int, float) and isfinite(x) for x in target)
    ):
        raise ValueError("Invalid grip request")
    body = rig["bodies"][index]
    reach, capacity, step = LIMITS[index]
    palm = body["grips"][hand]["palm"]
    x, y, z = target
    gap = dist([(-1 if hand else 1) * x, y, z], palm)
    distance = hypot(x, z)
    checks = check_action(recipe(kind), "carry", per_hand, distance)
    reason = checks["reason"] or (
        "hand"
        if not free
        else "reach"
        if distance > reach
        else "mass"
        if per_hand > capacity
        else "contact"
        if gap > 0.05
        else None
    )
    return dict(
        body=body["form"],
        margin=round(reach - distance, 6),
        gap=round(gap, 7),
        kg_left=capacity - per_hand,
        step=step,
        ok=not reason,
        reason=reason,
    )


def scenario(seed, station, policy, rig):
    if (
        type(seed) is not int
        or not 1 <= seed < 2**50
        or station not in STATIONS
        or policy not in POLICIES
    ):
        raise ValueError("Unknown assignment")
    target = layout(seed, 7, rig)
    for t in target["trips"].values():
        t["deadline"] = min(120, t["deadline"] + 6)
    # One resident has a separate job and cannot take a new grip. Existing
    # commitments retain priority. A reach-limited rig is available to travel.
    occupied = stream(seed, "unavailable").choice(list("ABCDEFGH"))
    for a, t in target["trips"].items():
        t["new_grip"] = a != occupied
    return dict(scope=seed, day=7, arm=POLICIES[policy], layout=target, shock=None, station=station)


class Station(River):
    def __init__(self, spec, rig, control=None):
        if control not in (None, *CONTROLS):
            raise ValueError("Invalid comparison")
        super().__init__(spec["layout"], rig, spec["shock"])
        self.earliest = STATIONS[spec["station"]]
        self.control = control
        self.pause_until = 0

    def review_now(self):
        return (
            not self.reviewed
            and bool(self.deals)
            and (self.t == 17 or self.earliest <= self.t < 17 and self.light["status"] == "carry")
        )

    def trace(self, a, b, detour):
        trip = self.layout["trips"][b]
        # This only narrows offers to people who may accept a NEW commitment.
        seat = self.light["crew"].index(a)
        grip = capability(
            self.rig,
            trip["body"],
            1 - seat,
            free=trip["new_grip"],
            kind=self.forms[b],
            target=(0.346, 1.06, 0.24),
        )
        if not grip["ok"]:
            raise Unsafe(grip["reason"])
        proposal = super().trace(a, b, detour)
        return dict(proposal, grip=grip)

    def intervention(self, proposal):
        if not self.control:
            return proposal
        if self.control == "delay":
            self.pause_until = self.t + 1
        return None

    def carry(self, notes):
        if self.pause_until >= self.t:
            self.hold = True
        return super().carry(notes)


def execute(spec, rig, books, choose=None, save=None, *, control=None):
    policy = next(name for name, arm in POLICIES.items() if arm == spec["arm"])
    expected = scenario(spec["scope"], spec["station"], policy, rig)
    require(fingerprint(spec) == fingerprint(expected), "Changed experiment")
    return evening(spec, rig, books, choose, save, station=Station(spec, rig, control))
