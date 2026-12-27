"""Explicitly granted single-owner interface between intent and a runtime."""
from collections import deque
from copy import deepcopy
from pathlib import Path
from uuid import uuid4

from .motion import SEQUENCE, cue
from .runtime import checked
from .state import digest, validate

ACTIONS = {
    "wave": cue("wave", 3000, smile=.85, yaw=12, amount=.95),
    "present": cue("present", 2700, smile=.3, yaw=-16),
    "nod": cue("nod", 1800, smile=.5),
    "listen": cue("listen", 1900, smile=.2, yaw=10),
}


def choreography(text, *, ollama=False):
    """Language adapters can only select ordered movement presets."""
    if not isinstance(text, str) or not 1 <= len(text.strip()) <= 280:
        raise ValueError("Use a short direction")
    schema = {"type": "array", "minItems": 1, "maxItems": 6, "items": {"enum": list(ACTIONS)}}
    if ollama:
        from .direct import local_language
        words = local_language(text, schema, "", vocabulary=tuple(ACTIONS))
    else:
        words = [part.strip().lower() for part in text.split(",")]
    validate(schema, words)
    return [deepcopy(ACTIONS[name]) for name in words]


def proposal(doc, cues, audio=None):
    doc = checked(doc)
    validate(SEQUENCE, cues)
    change = checked(dict(doc, cues=cues, audio=audio, cursor=0))
    return dict(schema="kinetiq.plan/1", target=doc["entity"], base=digest(doc),
                operation="replace-score", requires=["motion"]+(["speech"] if audio else []),
                identity=doc["identity"], cues=change["cues"], audio=change["audio"])


class Controller:
    """Host capability object. Keep approval tokens and directory selection host-side."""
    def __init__(self, runtime, *, grants=(), directory=None):
        self.runtime = runtime
        self._grants = frozenset(grants)
        if not self._grants <= {"inspect", "motion", "speech", "save", "export"}:
            raise ValueError("Unknown capability")
        self.directory = Path(directory) if directory else None
        if directory:
            self.directory.mkdir(mode=0o700, exist_ok=False)
        self.audit = deque(maxlen=128)
        self.artifacts = 0

    def _allow(self, action):
        if action not in self._grants:
            self.audit.append(dict(event="denied", action=action))
            raise PermissionError(action)

    def discover(self):
        """Describe only this host-delegated entity. No global directory scan."""
        self._allow("inspect")
        doc = self.runtime.document
        return dict(entity=doc["entity"], revision=doc["revision"], status=self.runtime.status,
                    capabilities=sorted(self._grants), actions=sorted(ACTIONS),
                    cursor=doc["cursor"], duration=self.runtime.duration)

    def inspect(self):
        self._allow("inspect")
        return dict(entity=self.runtime.document["entity"], status=self.runtime.status,
                    state=self.runtime.sample().state, events=deepcopy(list(self.runtime.events)),
                    capabilities=sorted(self._grants))

    def apply(self, plan, *, approval=None, cancelled=lambda: False):
        self._allow("motion")
        expected = proposal(self.runtime.document, plan["cues"], plan["audio"])
        if plan["audio"]:
            self._allow("speech")
        if digest(expected) != digest(plan) or approval != digest(expected):
            self.audit.append(dict(event="stale_or_unapproved"))
            raise PermissionError("Inspect and approve the current plan")
        if cancelled():
            self.audit.append(dict(event="cancelled"))
            raise InterruptedError
        self.runtime.replace_score(expected["cues"], expected["audio"])
        self.audit.append(dict(event="applied", plan=approval))

    def deliver(self, kind, *, approval, cancelled=lambda: False):
        self._allow(kind)
        if (not self.directory or self.artifacts >= 8 or kind not in ("save", "export")
                or approval != digest([kind, self.runtime.document])):
            raise PermissionError("Review the operation and current project")
        if cancelled():
            raise InterruptedError
        target = self.directory / (uuid4().hex+(".json" if kind == "save" else ".glb"))
        if kind == "save":
            self.runtime.save(target)
        else:
            self.runtime.export(target, cancelled=cancelled)
        self.artifacts += 1
        self.audit.append(dict(event=kind, approval=approval, file=target.name))
        return target
