"""Single-operator edition. Policy and approval live outside all persisted state."""
import base64
from contextlib import closing
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3
import time

from .being import RESIDENCY, founder, new_id, resolve
from .embodied import Controller, choreography, proposal
from .native import consult
from .motion import score
from .runtime import Runtime
from .state import digest, validate

WORLDS = ("Pier", "Inlet")
RULES = {"registered": ["initialize"], "ready": ["activate"], "active": ["enter"],
         "resident": ["meet", "design", "advise", "place", "decline", "inspect",
                      "remove", "switch", "switch-ren", "suspend", "leave"],
         "suspended": ["restore", "leave"], "departed": ["enter", "transfer", "retire"],
         "retired": []}
ACTIONS = frozenset(op for ops in RULES.values() for op in ops) | {"read", "export", "register"}


class Policy:
    """Host-issued, short-lived scope. One principal jointly controls this synthetic pair."""
    def __init__(self, worlds, actions, ttl=3600):
        self.worlds = frozenset(worlds)
        self.actions = frozenset(actions)
        if not self.worlds <= set(WORLDS) or not self.actions <= ACTIONS or not 0 < ttl <= 3600:
            raise ValueError("Invalid grant")
        self.expires = time.monotonic() + ttl
        self.id = new_id()

    def allows(self, op, world):
        return time.monotonic() < self.expires and world in self.worlds and op in self.actions

    def require(self, op, world):
        if not self.allows(op, world):
            raise PermissionError("Missing or expired grant")

    def revoke(self):
        self.expires = 0


def edition():
    return dict(id=new_id(), tick=0, visits=0, contacts=0, blobs={}, records=[],
                design=None, status="empty", votes=[], units=1, contributors=[], inspections=0)


def animate(engine, person, op):
    i, p = resolve(person)
    actor = Runtime(p).initialize(engine)
    try:
        if op in ("meet", "design"):
            cue = "nod" if op == "meet" else "present"
            plan = proposal(p, choreography(cue))
            Controller(actor, grants=["motion"]).apply(plan, approval=digest(plan))
        actor.transition("activate")
        actor.advance(900 if op in ("meet", "design") else 40)
        sample = actor.sample()
        if actor.status == "active":
            actor.transition("pause")
        person["projects"][i] = actor.document
        return sample.state["pose"]["action"]
    finally:
        actor.transition("destroy")


def write(db, data, op, policy):
    site = data["sites"][data["world"]]
    events = data["events"]
    entry = dict(sequence=len(events)+1, op=op, at=time.time_ns(), world=data["world"],
                 authority=digest(policy.id), tick=site["tick"], session=site.get("session"),
                 status=data["state"], previous=events[-1]["hash"] if events else None,
                 evidence=digest({k: v for k, v in data.items() if k != "events"}))
    events.append(entry | dict(hash=digest(entry)))
    raw = json.dumps(data, allow_nan=False, separators=(",", ":")).encode()
    if len(raw) > 4000000 or len(events) > 10000:
        raise ValueError("Private edition capacity reached")
    db.execute("INSERT OR REPLACE INTO vault VALUES (1,?,?)", (raw, sha256(raw).digest()))


def read(db):
    raw, checksum = db.execute("SELECT data,checksum FROM vault WHERE slot=1").fetchone()
    if sha256(raw).digest() != checksum:
        raise ValueError("Damaged checkpoint")
    data = json.loads(raw)
    if data["schema"] != "kinetiq.edition/1":
        raise ValueError("Incompatible checkpoint")
    previous = None
    for index, event in enumerate(data["events"], 1):
        if (event["sequence"] != index or event["previous"] != previous or
                event["hash"] != digest({k: v for k, v in event.items() if k != "hash"})):
            raise ValueError("Damaged event history")
        previous = event["hash"]
    if data["events"][-1]["evidence"] != digest({k: v for k, v in data.items() if k != "events"}):
        raise ValueError("Inconsistent history")
    return data


class Harbor:
    def __init__(self, path, policy, bridge, engine, gateway=None):
        self.path = Path(path)
        self.policy, self.bridge, self.engine, self.gateway = policy, bridge, engine, gateway

    @classmethod
    def create(cls, path, policy, bridge, engine, gateway=None, *, profiles=(None, None)):
        policy.require("register", "Pier")
        instance = cls(path, policy, bridge, engine, gateway)
        people = [founder(i, profiles[i]) for i in range(2)]
        for person in people:
            resolve(person)
        data = dict(schema="kinetiq.edition/1", people=people, state="registered", events=[],
                    world="Pier", sites={w: edition() for w in WORLDS})
        os.close(os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600))
        with closing(instance.connect()) as db, db:
            db.execute("CREATE TABLE vault(slot INTEGER PRIMARY KEY,data BLOB,checksum BLOB)")
            write(db, data, "register", policy)
        return instance

    def connect(self):
        if self.path.is_symlink() or (os.name == "posix" and self.path.stat().st_mode & 0o077):
            raise PermissionError("Expected owner-private vault")
        db = sqlite3.connect(self.path.resolve().as_uri()+"?mode=rw", uri=True, timeout=2)
        db.execute("PRAGMA trusted_schema=OFF")
        db.execute("PRAGMA secure_delete=ON")
        return db

    def choices(self, data):
        world = data["world"]
        site = data["sites"][world]
        status = site["status"]
        actions = []
        for op in RULES[data["state"]]:
            if not self.policy.allows(op, world):
                continue
            if op == "transfer" and not all(self.policy.allows(a, w) for a in ("read", "enter", "transfer") for w in WORLDS):
                continue
            if op == "meet" and site["contacts"]:
                continue
            if op == "design" and (status != "empty" or not site["contacts"]):
                continue
            if op in ("place", "decline", "advise") and status != "review":
                continue
            if op == "advise" and (self.gateway is None or any(
                    v["choice"] != "unavailable" for v in site["votes"])):
                continue
            if op in ("inspect", "remove") and status != "placed":
                continue
            actions.append(op)
        return actions

    def plan(self, data, op):
        return digest(["kinetiq.review/1", self.policy.id, data["events"][-1]["hash"], op])

    def view(self, data):
        world = data["world"]
        self.policy.require("read", world)
        site = data["sites"][world]
        people = []
        for person in data["people"]:
            i, p = resolve(person)
            b = person["being"]
            people.append(dict(id=b["id"], selected=b["selected"], slot=i, pose=person.get("pose"),
                               cognition=b["cognition"], project=deepcopy(p)))
        projection = deepcopy({k: v for k, v in site.items() if k not in ("blobs", "contributors")})
        if site["status"] in ("review", "placed"):
            mesh = base64.b64decode(site["blobs"]["lamps.obj"], validate=True)
            if sha256(mesh).hexdigest() != site["design"]["mesh"]:
                raise ValueError("Asset mismatch")
            projection["mesh"] = mesh.decode("ascii")
        return dict(state=data["state"], world=world, people=people, site=projection,
                    revision=len(data["events"]), available=sorted(self.policy.worlds),
                    plans={op: self.plan(data, op) for op in self.choices(data)},
                    history=[e["op"] for e in data["events"] if e["world"] == world][-16:])

    def metrics(self):
        """Anonymous operational counts for the current authorized world."""
        with closing(self.connect()) as db:
            data = read(db)
        name = data["world"]
        self.policy.require("read", name)
        site = data["sites"][name]
        present = data["state"] == "resident"
        return dict(schema="kinetiq.counts/1", registered=len(data["people"]),
                    active=2 if data["state"] in ("active", "resident") else 0,
                    occupancy=2 if present else 0, forms=2 if present else 0,
                    transitions=sum(e["world"] == name for e in data["events"]),
                    contacts=site["contacts"], proposals=int(site["design"] is not None),
                    trials=1-site["units"], contributions=len(site["contributors"]),
                    inspections=site["inspections"], visits=site["visits"], ticks=site["tick"])

    def snapshot(self):
        with closing(self.connect()) as db:
            return self.view(read(db))

    def apply(self, op, approval, *, cancelled=lambda: False):
        with closing(self.connect()) as db, db:
            db.execute("BEGIN IMMEDIATE")
            data = read(db)
            world = data["world"]
            self.policy.require("read", world)
            if op not in self.choices(data) or approval != self.plan(data, op):
                raise PermissionError("Unauthorized, stale or unreviewed action")
            if cancelled():
                raise InterruptedError
            self.advance(data, op)
            if cancelled():
                raise InterruptedError
            self.policy.require(op, world)
            write(db, data, op, self.policy)
            return self.view(data)

    def advance(self, data, op):
        people = data["people"]
        keys = [p["being"]["id"] for p in people]
        if keys[0] == keys[1]:
            raise ValueError("Duplicate identity")
        for person in people:
            resolve(person)
        state = data["state"]
        if op == "transfer":
            data["world"] = next(w for w in WORLDS if w != data["world"])
            self.policy.require("transfer", data["world"])
            self.policy.require("enter", data["world"])
            # Only form selection crosses the border. No acquired behaviour or cursor.
            for person in people:
                for p in person["projects"]:
                    p.update(cursor=0, cues=score(p["profile"]), audio=None, revision=p["revision"]+1)
        site = data["sites"][data["world"]]
        if op in ("switch", "switch-ren"):
            person = people[int(op == "switch-ren")]
            i, _ = resolve(person)
            person["being"]["selected"] = person["forms"][1-i]["id"]
        destination = dict(initialize="ready", activate="active", enter="resident",
                           transfer="resident", leave="departed", suspend="suspended",
                           restore="resident", retire="retired").get(op, state)
        if op in ("enter", "transfer"):
            site.update(session=new_id(), visits=site["visits"]+1, entered=len(data["events"])+1)
        if state in ("resident", "suspended") or op in ("enter", "transfer"):
            reply = self.bridge.step(site, keys, op, destination == "resident")
            site.update(tick=reply["tick"], contacts=reply["contacts"])
            if op == "design":
                site.update(design=reply["design"], status="review")
            if op == "advise":
                site["votes"] = [consult(self.gateway, role, site["design"]["triangles"])
                                 for role in ("Surveyor", "Maker")]
            if op == "place":
                if site["units"] != 1:
                    raise PermissionError("No simulation allowance")
                site.update(units=0, status="placed", contributors=keys)
            if op == "inspect":
                site["inspections"] += 1
            if op in ("decline", "remove"):
                site.update(status="declined" if op == "decline" else "removed")
                del site["blobs"]["lamps.obj"]
            site["records"] = []
            checkpoint = digest(site["blobs"])
            for p, key, pos in zip(people, keys, reply["positions"], strict=True):
                row = dict(schema="kinetiq.residency/1", being=key, world=site["id"],
                           entity=f"{int(key,16) ^ (1 << 127):032x}", position=pos, frame="ENU.m",
                           embodiment=p["being"]["selected"], permission="host/1", snapshot=checkpoint,
                           session=site["session"], entered=site["entered"], state=destination,
                           departed=len(data["events"])+1 if op == "leave" else 0)
                validate(RESIDENCY, row)
                site["records"].append(row)
        for i, person in enumerate(people):
            member = destination in ("resident", "suspended")
            scope = site["id"] + "/" + str(i+1)
            person["being"].update(lifecycle=destination,
                                   memory=[scope] if member else [],
                                   residency=[site["id"]] if member else [],
                                   cognition="souls/"+scope if member else "offline",
                                   relationships=[site["id"]+"/1-2"] if member and site["contacts"] else [])
            if op in ("initialize", "activate", "enter", "transfer", "meet", "design", "switch", "switch-ren", "restore"):
                person["pose"] = animate(self.engine, person, op)
            elif not member:
                person["pose"] = None
        data["state"] = destination
