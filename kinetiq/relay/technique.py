"""An advisory lesson can move a dry rehearsal. It cannot accept a role."""

import http.client
import json
import math
import time

from .service import digest, integer

LIMITS = {
    "tangent_mm": (-120, 120),
    "normal_mm": (-140, 140),
    "roll_deg": (-35, 35),
    "rest_s": (0, 10),
    "confidence_pct": (0, 100),
}
CHOICES = {
    "role": ["try", "ask", "decline"],
    "predict": ["shorter_reach_error", "less_wrist_bend", "no_fit"],
    "stop": ["contact_loss", "reserve_low", "no_clearance"],
}
PROPERTIES = {
    **{
        k: {"type": "integer", "minimum": a, "maximum": b}
        for k, (a, b) in LIMITS.items()
    },
    **{k: {"type": "string", "enum": v} for k, v in CHOICES.items()},
}
SCHEMA = {
    "type": "object",
    "properties": PROPERTIES,
    "required": list(PROPERTIES),
    "additionalProperties": False,
}
SYSTEM = """You are a movement coach. There is no load in this practice exercise.
A learner requested advice for their own reach. Return a bounded JSON proposal.
Choose try to test a dry movement, ask if information is missing, decline
if there is no viable practice. The learner separately controls participation.
The initial sideways alignment was measured. Keep it unless evidence says
otherwise. Moving forward usually helps when short_mm is positive.
Acceptable grip residual is 5mm and full reach requires short_mm=0.
Try to keep a little clearance even when the hand is far from the grip.
Forward is negative normal_mm. Minimum normal_mm is minus the observed clearance
plus 1 mm. Tangent moves sideways. Roll is in degrees. All values are offsets
from the initial stance, never cumulative. Prefer small corrections that
reduce the observed error. Use previous measurements to revise a proposal.
A resident can ask or decline. No statement authorizes work."""
OBS = ("short_mm", "wrist_deg", "far_phase", "clearance_mm", "pad_p95_mm")


def observation(reading):
    fields = {
        "short_mm": reading["short_mm"],
        "wrist_deg": reading["wrist_deg"],
        "far_phase": reading["far_phase"],
        "clearance_mm": reading["clearance"]["minimum_mm"],
        "pad_p95_mm": reading["pad"]["p95"],
    }
    if not all(math.isfinite(v) for v in fields.values()):
        raise ValueError("unmeasured")
    return {k: round(float(v), 3) for k, v in fields.items()}


def validate(action):
    if (
        type(action) is not dict
        or action.keys() != PROPERTIES.keys()
        or any(not integer(action[k], a, b) for k, (a, b) in LIMITS.items())
        or any(action[k] not in choices for k, choices in CHOICES.items())
    ):
        raise ValueError("invalid dry technique")
    return dict(action)


def deterministic(obs):
    return {
        "tangent_mm": 0,
        "normal_mm": max(-140, min(0, 10 - round(obs["clearance_mm"]))),
        "roll_deg": 0,
        "rest_s": 0,
        "confidence_pct": 70,
        "role": "try",
        "predict": "shorter_reach_error",
        "stop": "contact_loss",
    }


def local(model, obs, history, *, timeout=15):
    """Use only a resident loopback model. No pulls, file access or tool calls."""
    if (
        set(obs) != set(OBS)
        or len(history) > 1
        or not all(type(v) in (float, int) and math.isfinite(v) for v in obs.values())
    ):
        raise ValueError("unscoped observation")
    scoped = {"initial": obs}
    if history:
        prev = history[0]
        if set(prev["observed"]) != set(OBS) or not all(
            type(v) in (float, int) and math.isfinite(v)
            for v in prev["observed"].values()
        ):
            raise ValueError("unscoped feedback")
        scoped.update(previous=validate(prev["proposal"]), measured=prev["observed"])
    conn = http.client.HTTPConnection("127.0.0.1", 11434, timeout=timeout)
    try:
        conn.request("GET", "/api/ps")
        loaded = json.loads(conn.getresponse().read())["models"]
        entry = next((m for m in loaded if m["name"] == model), None)
        if not entry or "cloud" in model.lower():
            raise ValueError("local model unavailable")
        options = {
            "temperature": 0,
            "seed": 15,
            "num_predict": 160,
            "num_ctx": entry["context_length"],
        }
        data = {
            "model": model,
            "stream": False,
            "think": False,
            "options": options,
            "format": SCHEMA,
            "messages": [
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": json.dumps(scoped, allow_nan=False)},
            ],
        }
        conn.request(
            "POST", "/api/chat", json.dumps(data), {"Content-Type": "application/json"}
        )
        response = conn.getresponse()
        if response.status != 200:
            raise ValueError("local model rejected request")
        result = json.loads(response.read(65536))
        if not result.get("done") or result.get("done_reason") == "length":
            raise ValueError("incomplete reply")
        return validate(json.loads(result["message"]["content"])), {
            "source": "ollama",
            "model": model,
            "digest": entry["digest"],
            "quantization": entry["details"]["quantization_level"],
            "options": options,
            "request": digest(data),
            "tokens": result.get("eval_count"),
        }
    finally:
        conn.close()


def rehearse(initial, propose, fit, *, budget_s=15):
    """Two bounded rounds. A rejected model answer is attributed to fallback."""
    first = observation(initial)
    attempts = []
    for _ in range(2):
        start = time.monotonic()
        try:
            action, origin = propose(dict(first), list(attempts))
            action = validate(action)
            if time.monotonic() - start > budget_s:
                raise TimeoutError
        except (
            ValueError,
            OSError,
            KeyError,
            TypeError,
            http.client.HTTPException,
        ) as ex:
            action = deterministic(first)
            origin = {"source": "fallback", "error": type(ex).__name__}
        latency = time.monotonic() - start
        if action["role"] != "try":
            attempts.append(
                {
                    "proposal": action,
                    "origin": origin,
                    "latency_s": latency,
                    "accepted": False,
                    "seconds": 1,
                    "observed": first,
                    "prediction_met": None,
                }
            )
            break
        candidate = fit(action)
        after = observation(candidate)
        correct = {
            "shorter_reach_error": after["short_mm"] < first["short_mm"],
            "less_wrist_bend": after["wrist_deg"] < first["wrist_deg"],
            "no_fit": not candidate["passed"],
        }[action["predict"]]
        attempts.append(
            {
                "proposal": action,
                "origin": origin,
                "latency_s": latency,
                "observed": after,
                "accepted": candidate["passed"],
                "seconds": 2 + action["rest_s"],
                "prediction_met": correct,
            }
        )
    return attempts


def remember(initial, attempts, revision=1):
    """Store an offset rule, bounded domain and provenance, never a resolved pose."""
    first = observation(initial)
    if (
        not attempts
        or not attempts[-1]["accepted"]
        or not integer(revision, 1, 1000000)
        or first["clearance_mm"] <= 0
    ):
        raise ValueError("no usable lesson")
    action = validate(attempts[-1]["proposal"])
    if action["role"] != "try":
        raise ValueError("no proposal")
    return {
        "schema": "kinetiq.technique/1",
        "frame": "crank/right/mm",
        "revision": revision,
        "evidence": digest(attempts),
        "origin": attempts[-1]["origin"]["source"],
        "prior_clearance_mm": first["clearance_mm"],
        "proposal": action,
        "failures": sum(not t["accepted"] for t in attempts),
    }


def adapt(lesson, initial):
    keys = {
        "schema",
        "frame",
        "revision",
        "evidence",
        "origin",
        "prior_clearance_mm",
        "proposal",
        "failures",
    }
    if (
        lesson.keys() != keys
        or lesson["schema"] != "kinetiq.technique/1"
        or lesson["frame"] != "crank/right/mm"
        or initial["side"] != "right"
        or not integer(lesson["revision"], 1, 1000000)
        or not 1 <= lesson["prior_clearance_mm"] <= 500
    ):
        raise ValueError("lesson outside its domain")
    action = validate(lesson["proposal"])
    clearance = observation(initial)["clearance_mm"]
    if not 1 <= clearance <= 500:
        raise ValueError("no room to refit")
    # Preserve intended margin from the keep-out boundary, not teacher coordinates.
    margin = lesson["prior_clearance_mm"] + action["normal_mm"]
    action["normal_mm"] = round(max(1, margin) - clearance)
    return validate(action)
