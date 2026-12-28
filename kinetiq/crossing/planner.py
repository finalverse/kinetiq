"""One shared menu and a pinned local delegate. No implicit retries."""

from dataclasses import dataclass
import json
import subprocess
import sys
import textwrap
import time
from kinetiq.ferry.intent import fingerprint
from kinetiq.ferry.planner import Fabric, MODEL, PIN, WORKER as V1

PROMPT = """Choose one plan as a passenger. Reach the boat ON OR BEFORE deadline (seconds).
Prefer nonnegative slack. Help others if time allows. Avoid losing a crossing by waiting.
eta assumes current signs, no new queue or interference, and a partner ready with you.
board is first boarding on that plan. last is latest departure under those assumptions.
offer moves the light with a match or walks its exit alone. unmatched is solo boarding.
short sets down early. keep continues work. If interrupted, take your agreed exit if open, else stop.
release is first second off duty. wait or ask forfeits pause seconds. stop deliberately declines travel.
care weights community benefit. guard_exit is an optional standing rescue for impossible pauses.
Times are integer seconds. null is unknown. Respond with one option ID.
"""
WORKER = V1.replace("ferry/1", "crossing/2").replace(
    "assert res['digest']==task['pin'] and res['model']==task['model']",
    "if res['digest']!=task['pin'] or res['model']!=task['model']: raise LookupError",
)


@dataclass(frozen=True)
class Packet:
    data: bytes

    def resolve(self, answer, _):
        if (
            not isinstance(answer, dict)
            or set(answer) != {"choose"}
            or answer["choose"] not in json.loads(self.data)["options"]
        ):
            raise ValueError("Invalid response")
        return answer["choose"]

    revision = None

    def public(self):
        return json.loads(self.data)

    def menu(self):
        return self.public()["options"]


class Delegate(Fabric):
    def __init__(self, directory):
        self.budget = 480
        header, dispatch = WORKER.split("task = json.loads(input())")
        code = (
            header
            + "\nfor line in sys.stdin:\n    task=json.loads(line)\n"
            + """    if task.get("survey"):
        try:
            busy=any(m["name"]!=task["model"] for m in fabric.api("/api/ps")["models"])
        except Exception:
            busy=False
        print(int(busy))
        continue
"""
            + textwrap.indent(dispatch, "    ")
        )
        self.p = subprocess.Popen(
            [sys.executable, "-u", "-B", "-c", code],
            cwd=directory,
            stdin=subprocess.PIPE,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        )

    def yield_capacity(self, stop):
        """Bounded inter-world queue. No strategic request has begun."""
        import select

        while self.budget > 0 and self.p.poll() is None and not stop():
            self.p.stdin.write(json.dumps(dict(survey=True, model=MODEL)).encode() + b"\n")
            self.p.stdin.flush()
            if not select.select([self.p.stdout], [], [], 5)[0]:
                self.close()
                break
            if self.p.stdout.readline().strip() != b"1":
                break
            time.sleep(2)
            self.budget -= 2

    def choose(self, raw, description=PROMPT):
        import select

        if self.p.poll() is not None:
            return "unavailable", None
        data = Packet(raw)
        text = description + raw.decode()
        if len(text.encode()) > 3900:
            raise ValueError("Prompt capacity")
        task = dict(
            model=MODEL,
            pin=PIN,
            text=text,
            schema=dict(
                type="object",
                required=["choose"],
                additionalProperties=False,
                properties={"choose": dict(type="string", enum=list(data.menu()))},
            ),
        )
        try:
            self.p.stdin.write(json.dumps(task).encode() + b"\n")
            self.p.stdin.flush()
            if not select.select([self.p.stdout], [], [], 16)[0]:
                self.close()
                return "timeout", None
            status, answer = json.loads(self.p.stdout.readline(512))
            if status == "live":
                return status, data.resolve(answer, None)
            return status, None
        except (OSError, TypeError, ValueError):
            return "rejected", None


def twin(raw):
    data = json.loads(raw)

    def cost(key):
        o = data["options"][key]
        arrival = o.get("eta")
        if arrival is None:
            return (500, key)

        def penalty(when):
            late = max(0, when - data["deadline"])
            return when + 2 * late + 45 * (late > 0)

        utility = penalty(arrival) + 0.24 * o["effort"]
        if o["kind"] in ("keep", "offer"):
            chance = 1 if o["kind"] == "keep" else min(0.9, 0.22 * data["nearby"] + 0.1 * len(data["mail"]))
            utility = chance * (utility - 5 * data["care"] * min(6, data["nearby"])) + (1 - chance) * penalty(
                o["unmatched"]
            )
        return utility, key

    return min(data["options"], key=cost)


def delegate(raw):
    return any(o["kind"] in ("offer", "keep") for o in json.loads(raw)["options"].values())


def guarded(raw, key, enabled, consent):
    d = json.loads(raw)
    if key is None:
        return None
    o = d["options"][key]
    if (
        enabled
        and consent
        and consent == d["guard_exit"]
        and o["kind"] in ("wait", "invite")
        and o["optimistic"] > d["deadline"]
        and d["options"][consent]["slack"] >= 0
    ):
        return consent
    return key


def decision(raw, arm, source, key, ms, authorized):
    d = json.loads(raw)
    baseline = twin(raw)
    asked = arm.startswith("H") and delegate(raw)
    if asked:
        if source == "live":
            if key not in d["options"]:
                raise ValueError("Outside menu")
        elif source not in {"rejected", "deferred", "timeout", "unavailable"} or key is not None:
            raise ValueError("Invalid abstention")
    elif source != "rules" or key != baseline:
        raise ValueError("Controller mismatch")
    consent = d["guard_exit"] if authorized else None
    act = guarded(raw, key, arm.endswith("1"), consent)
    other = guarded(raw, baseline, arm.endswith("1"), consent)
    return dict(
        observation=fingerprint(d),
        source=source,
        proposal=key,
        twin=baseline,
        executed=act,
        guarded=act != key,
        changed=source == "live" and act != other,
        alternative=other,
        bound=d["options"].get(key, {}).get("optimistic"),
        consent=consent,
        ms=ms,
    )
