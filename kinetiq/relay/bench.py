"""Stateless trial providers. No simulation here can authorize a world change."""

import json
from copy import deepcopy
from pathlib import Path

from .service import digest

NAMES = {"haul": "haul_winch", "lift": "windlass"}


class Bench:
    """Adapt a pair of existing ADR 0013 drawings with matching crank frames.

    Fixture placement aligns the hook with the stationary sled at the
    changeover. This is a bench with a positive lift, never a deck lowering.
    """

    name = "mechanism/1"

    def __init__(self, binding, library, calibration):
        self.m = binding
        root = Path(library)
        manifest = json.loads((root / "Library.json").read_text("utf8"))
        known = {row["name"]: row["digest"] for row in manifest["drawings"]}
        self.drawings, self.parts = {}, {}
        for stage, name in NAMES.items():
            text = (root / (name + ".txt")).read_text("utf8")
            drawing = binding.parse(text)
            code = binding.digest(drawing)
            if (
                code != known[name]
                or "part 6 interface crank 400 30 30 0 1100 520 " not in text
            ):
                raise ValueError("unrecognised crank coordinate frame")
            self.parts[stage], self.drawings[stage] = drawing, code
        self.fits = deepcopy(calibration)
        self.calibration = digest(self.fits)

    def fit(self, stage, actor):
        if digest(self.fits) != self.calibration:
            raise ValueError("calibration changed")
        rec = self.fits.get(actor.body, {}).get(stage)
        if rec is None:
            return None
        if rec["contact"]["source"] == "fixture":
            raise ValueError("fixture evidence at a physical station")
        return dict(**deepcopy(rec), actor=actor.name, body=actor.body, stage=stage)

    def trial(self, stage, task, fit, reserve):
        from ..wheel import operator_for

        m, d = self.m, self.parts[stage]
        op = operator_for(m, fit["operator"], None, reserve)
        haul = stage == "haul"
        load = m.load(
            task.mass_g, 0 if haul else task.lift_mm, task.haul_mm if haul else 0
        )
        result = m.as_dict(m.trial(d, op, load, 7200))
        result["input"] = {
            "at": list(op.at_mm),
            "shoulder": op.shoulder_mm,
            "reach": op.reach_mm,
            "grip": op.grip_n,
            "force": op.force_n,
            "cadence_mhz": op.cadence_milli_hz,
            "stamina": op.stamina_s,
        }
        if result["done"]:

            def point(ms):
                return next(p["at"] for p in m.poses(d, op, load, ms) if p["part"] == 8)

            start, end = point(0), point(result["seconds"] * 1000)
            result["travel_mm"] = [v - u for u, v in zip(start, end)]
            result["grounded"] = haul and result["travel_mm"] == [task.haul_mm, 0, 0]
        return result


class Fixture:
    """Explicit, reproducible test double. No force, skin or world claims."""

    name = "fixture/1"

    @property
    def drawings(self):
        return {"haul": "demo/sled", "lift": "demo/hook"}

    calibration = "v1"

    def fit(self, stage, actor):
        if actor.body == "no-fit":
            return None
        op = {
            "at": [-150, 0, 730],
            "reach": 610,
            "shoulder": 1350,
            "force": 180,
            "grip": 270,
            "cadence_mhz": 500 if stage == "haul" else 400,
            "stamina": 600,
        }
        band = {"samples": 72, "worst_frame_p95": 4.0, "deepest": 2.0}
        local = {"incursion": False, "minimum_mm": 30, "near": 0}
        measured = {
            "passed": True,
            "at": op["at"],
            "source": "fixture",
            "steps": 72,
            "short_mm": 0,
            "clearance": local,
            "axial_slip_mm": 0,
            "wrist_deg": 50,
            "elbow_deg": 90,
            "elbow_peak_m_s_at_half_hz": 1,
            "palm": band,
            "pad": band,
        }
        return {
            "actor": actor.name,
            "stage": stage,
            "body": actor.body,
            "drawing": self.drawings[stage],
            "operator": op,
            "contact": measured,
        }

    def trial(self, stage, task, fit, reserve):
        from math import ceil

        op = dict(fit["operator"])
        op.update(
            force=round(op["force"] * (0.5 + 0.5 * reserve)),
            cadence_mhz=round(op["cadence_mhz"] * (0.6 + 0.4 * reserve)),
            stamina=round(op["stamina"] * reserve),
        )
        haul = stage == "haul"
        travel = [task.haul_mm, 0, 0] if haul else [0, task.lift_mm, 0]
        return {
            "done": True,
            "failure": "ok",
            "seconds": ceil(sum(travel) / op["cadence_mhz"] * 2),
            "grounded": haul,
            "travel_mm": travel,
            "input": op,
        }
