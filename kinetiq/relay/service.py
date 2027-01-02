"""A relay between two complete dry kernel calls, with an explicit resting sled.

All intervals are seconds on one clock. A work result concerns the fixture only.
No world writes or overlapping drive inputs. Replay never starts a live machine.
"""

import json
import math
from dataclasses import asdict, dataclass
from hashlib import sha256


def digest(value):
    return sha256(
        json.dumps(
            value, sort_keys=True, allow_nan=False, separators=(",", ":")
        ).encode()
    ).hexdigest()


def integer(v, lo, hi):
    return type(v) is int and lo <= v <= hi


@dataclass(frozen=True)
class Resident:
    name: str
    body: str
    agrees: bool = True
    reserve: float = 1.0
    appointment_s: int = 90
    return_s: int = 5

    def __post_init__(self):
        if (
            not all(isinstance(s, str) and s.strip() for s in (self.name, self.body))
            or type(self.agrees) is not bool
            or type(self.reserve) not in (float, int)
            or not 0 <= self.reserve <= 1
            or not integer(self.appointment_s, 0, 86400)
            or not integer(self.return_s, 0, 86400)
        ):
            raise ValueError("invalid resident or commitment")


@dataclass(frozen=True)
class Assignment:
    key: str
    lead: Resident
    partner: Resident | None
    mass_g: int = 24000
    haul_mm: int = 1800
    lift_mm: int = 400
    due_s: int = 45
    rehearsal_s: int = 0
    support: bool | None = None
    withdraw_at_rest: bool = False
    solo: bool = False

    def __post_init__(self):
        if (
            not isinstance(self.key, str)
            or not self.key
            or not isinstance(self.lead, Resident)
            or (
                self.partner is not None
                and (
                    not isinstance(self.partner, Resident)
                    or self.partner.name == self.lead.name
                    or self.solo
                )
            )
            or type(self.solo) is not bool
            or type(self.withdraw_at_rest) is not bool
            or (self.support is not None and type(self.support) is not bool)
            or not integer(self.mass_g, 1000, 100000)
            or not integer(self.haul_mm, 1, 100000)
            or not integer(self.lift_mm, 1, 1000)
            or not integer(self.due_s, 1, 86400)
            or not integer(self.rehearsal_s, 0, 600)
        ):
            raise ValueError("invalid assignment, dimensions or duplicate role")

    @property
    def crew(self):
        return (self.lead,) if self.partner is None else (self.lead, self.partner)


def decision(actor, estimate):
    if not actor.agrees:
        return "decline"
    if actor.reserve < 0.15:
        return "depleted"
    return "accept" if estimate + actor.return_s <= actor.appointment_s else "return"


def estimate(job):
    # Explicit conservative reference speed for an invitation, not a kernel result.
    return (
        2
        + job.rehearsal_s
        + 3
        + math.ceil(job.haul_mm / 250)
        + 2
        + math.ceil(job.lift_mm / 250)
    )


def eligible(fit, actor, stage, drawing):
    if (fit.get("actor"), fit.get("body"), fit.get("stage"), fit.get("drawing")) != (
        actor.name,
        actor.body,
        stage,
        drawing,
    ):
        raise ValueError("stale or misbound station")
    contact = fit["contact"]
    if contact["source"] not in ("fixture", "cpu", "metal"):
        raise ValueError("missing evidence source")
    if not (
        contact["passed"] is True
        and contact.get("clearance")
        and contact["clearance"]["minimum_mm"] > 0
        and contact["clearance"]["incursion"] is False
        and contact["steps"] >= 36
        and contact["short_mm"] <= 0.001
        and contact["axial_slip_mm"] <= 1
        and contact["wrist_deg"] <= 90
        and contact["elbow_deg"] < 165
        and contact["elbow_peak_m_s_at_half_hz"] <= 3
        and all(
            contact[m]["samples"] > 0
            and contact[m]["worst_frame_p95"] <= 5
            and contact[m]["deepest"] <= 8
            for m in ("pad", "palm")
        )
    ):
        return False
    if contact["source"] == "metal" and not (
        contact.get("gpu_delta_mm") is not None and 0 <= contact["gpu_delta_mm"] <= 0.01
    ):
        return False
    op = fit["operator"]
    if (
        op["at"] != contact["at"]
        or len(op["at"]) != 3
        or not all(integer(v, -5000, 5000) for v in op["at"])
        or op["at"][1] != 0
        or not all(
            integer(op[k], 1, limit)
            for k, limit in (
                ("force", 2000),
                ("grip", 3000),
                ("reach", 1500),
                ("shoulder", 2500),
                ("stamina", 86400),
                ("cadence_mhz", 500),
            )
        )
    ):
        raise ValueError("wrong operator units or standing point")
    return True


def product_rate(records):
    records = tuple(records)
    seconds = sum(r["labor_s"] for r in records)
    return 60 * sum(r["success"] for r in records) / seconds if seconds else None


def run(job, bench, *, checkpoint=None, until=None):
    """Resume immutable, hash-linked prefixes. The backend must be a pure trial adapter."""
    from .verify import verify

    if until not in (None, "rest", "accept"):
        raise ValueError("unknown checkpoint")
    header = {
        "schema": "kinetiq.relay/1",
        "task": asdict(job),
        "backend": bench.name,
        "drawings": dict(bench.drawings),
        "calibration": bench.calibration,
    }
    events = []
    if checkpoint is not None:
        verify(checkpoint)
        if checkpoint["header"] != header:
            raise ValueError("changed task or equipment")
        if checkpoint["state"] == "finished":
            return checkpoint
        events = list(checkpoint["events"])
    parent = events[-1]["id"] if events else digest(header)
    now = events[-1]["end"] if events else 0
    names = [a.name for a in job.crew]

    def emit(kind, seconds, active, **data):
        nonlocal parent, now
        row = {
            "kind": kind,
            "parent": parent,
            "start": now,
            "end": now + seconds,
            "active": active,
            "data": data,
        }
        now += seconds
        row["id"] = parent = digest(row)
        events.append(row)

    def report(state, reason):
        busy = {n: 0 for n in names}
        last = dict(busy)
        for item in events:
            for n in item["active"]:
                busy[n] += item["end"] - item["start"]
                last[n] = item["end"]
        late = {p.name: max(0, last[p.name] - p.appointment_s) for p in job.crew}
        return {
            "header": header,
            "events": events,
            "state": state,
            "reason": reason,
            "seconds": now,
            "labor_s": sum(busy.values()),
            "busy": busy,
            "late": late,
            "success": reason == "lifted"
            and now <= job.due_s
            and not any(late.values()),
        }

    def finish(reason):
        # Returns overlap, only elapsed off-station time is charged to each returning actor.
        start = now
        emit("stop", 0, [], reason=reason)
        away = reason not in {"absent", "declined"}
        for end in sorted({a.return_s for a in job.crew if a.return_s and away}):
            emit(
                "return",
                end - (now - start),
                [a.name for a in job.crew if a.return_s >= end],
            )
        return report("finished", reason)

    def operate(stage, actor, reserve, active):
        fit = bench.fit(stage, actor)
        if fit is None or not eligible(fit, actor, stage, header["drawings"][stage]):
            if fit is not None and fit["contact"]["passed"] is True:
                raise ValueError("contradictory evidence")
            emit("unfit", 0, [], stage=stage, actor=actor.name, fit=fit)
            return False
        result = bench.trial(stage, job, fit, reserve)
        seconds = result["seconds"]
        if not integer(seconds, 0, 7200):
            raise ValueError("invalid kernel duration")
        emit(
            stage,
            seconds,
            active,
            actor=actor.name,
            fit=fit,
            reserve=reserve,
            result=result,
        )
        return result["done"] and result["failure"] == "ok"

    if not events:
        budget = estimate(job)
        answers = {a.name: decision(a, budget) for a in job.crew}
        emit("invite", 2, names, estimate_s=budget, answers=answers)
        if not job.solo and job.partner is None:
            return finish("absent")
        if any(v != "accept" for v in answers.values()):
            return finish("declined")
        emit("rehearse", job.rehearsal_s, names)
        emit("approach", 3, names)
        reserve = max(0.0, job.lead.reserve - job.rehearsal_s / 600)
        if reserve < 0.15:
            return finish("spent")
        if not operate("haul", job.lead, reserve, names):
            return finish("haul_failed")
        result = events[-1]["data"]["result"]
        if job.support is not True or result.get("grounded") is not True:
            return finish("no_transfer")
        emit("rest", 1, names, mass_g=job.mass_g, offset_mm=job.haul_mm)
    if events[-1]["kind"] == "rest" and until == "rest":
        return report("rest", "grounded")
    learner = job.lead if job.solo else job.partner
    reserve = learner.reserve - job.rehearsal_s / 600
    if job.solo:
        haul = next(e for e in events if e["kind"] == "haul")
        reserve -= (haul["end"] - haul["start"]) / haul["data"]["fit"]["operator"][
            "stamina"
        ]
    if events[-1]["kind"] == "rest":
        if job.withdraw_at_rest:
            return finish("withdrawn")
        if (
            reserve < 0.15
            or decision(learner, now + 1 + math.ceil(job.lift_mm / 250)) != "accept"
        ):
            return finish("unavailable")
        emit("accept", 1, names, actor=learner.name)
    if until == "accept":
        return report("accept", "assigned")
    # A remains as a committed spotter through the lift, without supplying drive.
    if not operate("lift", learner, reserve, names):
        return finish("lift_failed")
    return finish("lifted")
