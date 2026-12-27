"""Single-owner synthetic runtime. Persist data, never process authority or code."""
from collections import deque
from copy import deepcopy
from functools import cached_property
import json
import os
from pathlib import Path
from uuid import uuid4

import numpy as np

from . import motion
from .checkpoints import PINS
from .performer import Sample, array_hash
from .shape import Mesh
from .state import PROFILE, STATE, HASH, digest, identity_key, interval, profile, record, validate

ID = {"type": "string", "pattern": "^[a-f0-9]{32}$"}
PROJECT = record(schema={"const": "kinetiq.runtime/1"}, entity=ID, revision=interval(0, 2**31-1, "integer"),
                 profile=PROFILE, identity=HASH, manifest=HASH, garment={"enum": ["race", "studio"]},
                 cues=motion.SEQUENCE, audio={"anyOf": [motion.ENVELOPE, {"type": "null"}]},
                 cursor=interval(0, 24000, "integer"), loop={"type": "boolean"})


def checked(doc):
    validate(PROJECT, doc)
    doc = deepcopy(doc)
    doc["profile"] = profile(**doc["profile"])
    end = motion.length(doc["cues"])
    audio = doc["audio"]
    if (end > 24000 or doc["cursor"] > end or doc["manifest"] != digest(PINS)
            or doc["identity"] != identity_key(doc["profile"])
            or (audio and (audio["start"]+40*(len(audio["levels"])-1) > end
                           or audio["levels"][0] or audio["levels"][-1]))):
        raise ValueError("Inconsistent runtime project")
    return doc


def project(p=None, *, entity=None, garment="studio"):
    p = profile() if p is None else p
    validate(PROFILE, p)
    return checked(dict(schema="kinetiq.runtime/1", entity=entity or uuid4().hex, revision=0,
                        profile=p, identity=identity_key(p), manifest=digest(PINS), garment=garment,
                        cues=motion.score(p), audio=None, cursor=0, loop=False))


def write_new(path, data):
    """Stage privately, publish a hard link exclusively, remove partial staging."""
    target = Path(path)
    staging = target.with_name("."+uuid4().hex)
    with os.fdopen(os.open(staging, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as f:
        try:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
            f.close()
            os.link(staging, target)
        finally:
            if not f.closed:
                f.close()
            staging.unlink(missing_ok=True)


class Runtime:
    def __init__(self, doc):
        self._doc = checked(doc)
        self.events = deque(maxlen=128)
        self._clip = None
        self.status = "loaded"
        self._emit("load")

    @classmethod
    def create(cls, p=None):
        instance = cls(project(p))
        instance._emit("create")
        return instance

    @classmethod
    def restore(cls, path):
        path = Path(path)
        if path.is_symlink() or not path.is_file() or path.stat().st_size > 16384:
            raise ValueError("Expected a bounded regular project")
        instance = cls(json.loads(path.read_bytes()))
        instance._emit("restore")
        return instance

    def _emit(self, event, **details):
        self.events.append(dict(event=event, status=self.status, at=self._doc["cursor"],
                                revision=self._doc["revision"], **details))

    def _require(self, *states):
        if self.status not in states:
            raise RuntimeError(f"Cannot perform operation while {self.status}")

    @property
    def document(self):
        self._require("loaded", "ready", "active", "paused", "unloaded")
        return deepcopy(self._doc)

    @property
    def duration(self):
        return motion.length(self._doc["cues"])

    def initialize(self, engine):
        self._require("loaded", "unloaded")
        clip = engine.bind(self._doc["profile"])
        m = clip.metrics
        if (m["heldout_mm"] > m["baseline_mm"] or not 1.3 < m["height_m"] < 2.15
                or not .20 < m["shoulder_span_m"] < .58):
            raise ValueError("Body outside the preview budget")
        self._clip = clip
        self.status = "ready"
        self._emit("initialize")
        return self

    def transition(self, action):
        allowed = {"activate": (("ready",), "active"), "pause": (("active",), "paused"),
                   "resume": (("paused",), "active"), "unload": (("paused", "ready"), "unloaded"),
                   "destroy": (("loaded", "ready", "paused", "unloaded", "active"), "destroyed")}
        origins, destination = allowed[action]
        self._require(*origins)
        if destination == "active" and self._doc["cursor"] == self.duration:
            self._doc["cursor"] = 0
        self.status = destination
        if action in ("destroy", "unload"):
            self._clip = None
            self.__dict__.pop("basis", None)
            self.__dict__.pop("_state", None)
        self._emit(action)
        if action == "destroy":
            self._doc.clear()

    def seek(self, ms):
        self._require("ready", "paused", "active")
        validate(interval(0, self.duration, "integer"), ms)
        self._doc["cursor"] = int(ms)
        self._emit("seek")

    def advance(self, elapsed_ms):
        self._require("active", "paused")
        validate(interval(0, 60000, "integer"), elapsed_ms)
        if self.status == "paused":
            return
        end = self.duration
        start = self._doc["cursor"]
        dest = start + int(elapsed_ms)
        stop = dest if self._doc["loop"] else min(dest, end)
        for cycle in range(start//end, stop//end+1):
            edge = cycle*end
            for i, cue in enumerate(self._doc["cues"]):
                edge += cue["ms"]
                if start < edge <= stop:
                    self._doc["cursor"] = edge-cycle*end
                    self._emit("cue_end", index=i)
                    if edge == (cycle+1)*end and self._doc["loop"]:
                        self._emit("loop")
        self._doc["cursor"] = stop % end if self._doc["loop"] else stop
        if not self._doc["loop"] and stop == end:
            self.status = "paused"
            self._emit("complete")

    def replace_score(self, cues, audio=None):
        self._require("ready", "paused")
        self._doc = checked(dict(self._doc, revision=self._doc["revision"]+1,
                                 cues=cues, audio=audio, cursor=0))
        self._emit("replace")

    @property
    def clip(self):
        self._require("ready", "paused", "active")
        return self._clip

    @cached_property
    def basis(self):
        return motion.coefficients(self.clip.engine)

    def pose(self, ms):
        validate(interval(0, self.duration), ms)
        return motion.direct(self.clip.engine.body.joint_names, self._doc["cues"], ms, self._doc["audio"])

    def sample(self, ms=None):
        clip = self.clip
        doc = self._doc
        t = doc["cursor"] if ms is None else ms
        pose = self.pose(t)
        b = clip.engine.body
        rot = b.world_aligned_to_bone_aligned_rotations(pose.angles)
        vertices = b(identity=clip.identity, expression=pose.face @ self.basis, rotations=rot)
        joints = b.joint_transforms_world(clip.joints, rot, np.zeros(3, "f4"))[:, :3, 3]
        state = self._template()
        state["geometry"]["positions"] = array_hash(vertices, "<f4")
        state["expression"] = dict(zip(motion.MORPHS, pose.face.tolist(), strict=True))
        state["pose"] = dict(action=doc["cues"][pose.index]["action"], gaze_rad=pose.gaze,
                             head_rad=float(pose.angles[5, 1]))
        state["motion"] = dict(clip="score/1", seconds=self.duration/1000, phase=t/self.duration)
        state["appearance"]["garment"] = doc["garment"]
        state["provenance"]["recipe"] = digest(dict(doc, cursor=0, loop=False))
        validate(STATE, state)
        return Sample(Mesh(vertices, b.triangles), joints, state)

    def _template(self):
        if "_state" not in self.__dict__:
            self._state = self.clip.at().state
        return deepcopy(self._state)

    def save(self, path):
        write_new(path, json.dumps(self.document, allow_nan=False).encode())
        self._emit("save")

    def export(self, path, *, cancelled=lambda: False):
        from .connect import glb
        data = glb(self, cancelled=cancelled)
        if cancelled():
            raise InterruptedError
        write_new(path, data)
        self._emit("export", size=len(data))


class Scheduler:
    """Advance every clock, shed only geometry evaluations under CPU pressure."""
    def __init__(self, *, fps=30, workers=None):
        validate(interval(1, 120, "integer"), fps)
        self.budget_ms = 1000/fps
        self.capacity = max(1, min(8, (workers or os.cpu_count() or 1)//2))
        self.cost_ms = 6.
        self.next = 0

    def tick(self, entities, elapsed_ms):
        from time import perf_counter
        if not 1 <= len(entities) <= self.capacity or len(set(entities)) != len(entities):
            raise ValueError("Check unique instances and CPU budget")
        for entity in entities:
            entity._require("active", "paused")
        for entity in entities:
            entity.advance(elapsed_ms)
        count = min(len(entities), max(1, int(self.budget_ms/self.cost_ms)))
        start = perf_counter()
        frames = {}
        for i in range(count):
            entity = entities[(self.next+i) % len(entities)]
            frames[entity] = entity.sample()
        self.next = (self.next+count) % len(entities)
        self.cost_ms = .8*self.cost_ms + .2*max(.01, (perf_counter()-start)*1000/count)
        return frames
