"""Disposable local issuers. The reference host, OS account and external witness are trusted."""
from contextlib import contextmanager
from dataclasses import dataclass
import json
import os
from pathlib import Path
import sqlite3
import time
from uuid import uuid4

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey
from cryptography.exceptions import InvalidSignature

from .intent import encode, fingerprint


def sign(key, body):
    return {"body": body, "signature": key.sign(encode(body)).hex()}


def check(public, envelope):
    try:
        if set(envelope) != {"body", "signature"}:
            raise ValueError
        public.verify(bytes.fromhex(envelope["signature"]), encode(envelope["body"]))
        return envelope["body"]
    except (KeyError, TypeError, ValueError, InvalidSignature) as e:
        raise PermissionError("Receipt authentication failed") from e


def exclusive(path, content):
    with os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "wb") as f:
        f.write(content)
        f.flush()
        os.fsync(f.fileno())


@dataclass(frozen=True)
class Session:
    actor: str
    id: str
    scope: frozenset


class Trial:
    """One new lease set per cold start. No model invocation inside a transaction."""

    @classmethod
    def create(cls, path, anchors, actors, initial, *, work=1):
        path, anchors = Path(path).resolve(), Path(anchors).resolve()
        if not 1 <= len(actors) <= 128 or len(set(actors)) != len(actors) or work not in (0, 1):
            raise ValueError("Invalid bounded trial")
        if path.is_relative_to(anchors) or anchors.is_relative_to(path):
            raise ValueError("Separate the witness")
        path.mkdir(parents=True, mode=0o700)
        world = uuid4().hex
        root = anchors/world
        root.mkdir(parents=True, mode=0o700)
        exclusive(path/"edition", world.encode())
        pins = {}
        for name in ("access", "stock"):
            key = Ed25519PrivateKey.generate()
            exclusive(root/name, key.private_bytes_raw())
            pins[name] = key.public_key().public_bytes_raw().hex()
        spec = dict(schema="kinetiq.ferry/2", world=world, actors=list(actors), initial=initial,
                    work=work, keys=pins)
        exclusive(path/"spec.json", encode(spec))
        exclusive(root/"pin", fingerprint(spec).encode())
        with sqlite3.connect(root/"witness") as witness:
            witness.executescript("CREATE TABLE progress(n INTEGER, head TEXT);"
                                  "CREATE TABLE revoked(session TEXT PRIMARY KEY);")
            witness.execute("INSERT INTO progress VALUES(0,?)", (fingerprint(spec),))
        with sqlite3.connect(path/"world") as db:
            db.executescript("""
                CREATE TABLE events(n INTEGER PRIMARY KEY, packet BLOB);
                CREATE TABLE permits(nonce TEXT PRIMARY KEY, n INTEGER);
                CREATE TABLE journal(actor TEXT, n INTEGER, item BLOB, PRIMARY KEY(actor,n));
                CREATE INDEX by_tick ON journal(n);
                CREATE TABLE effects(id TEXT PRIMARY KEY, n INTEGER UNIQUE, receipt BLOB);
                CREATE TABLE checkpoints(n INTEGER PRIMARY KEY, snapshot BLOB);
            """)
        return cls(path, anchors)

    def __init__(self, path, anchors, *, readonly=False, ttl=1800):
        self.path = Path(path)
        self.spec = json.loads((self.path/"spec.json").read_bytes())
        self.world = self.spec["world"]
        if (self.spec["schema"] != "kinetiq.ferry/2" or uuid_hex(self.world) != self.world
                or (self.path/"edition").read_text() != self.world or not 0 < ttl <= 3600):
            raise ValueError("Unsupported or swapped edition")
        root = Path(anchors)/self.world
        self.readonly = readonly
        self.keys = {k: Ed25519PublicKey.from_public_bytes(bytes.fromhex(v))
                     for k, v in self.spec["keys"].items()}
        self.signers = {}
        self.sessions = {}
        self.deadline = int(time.time()) + ttl
        self.actors = self.spec["actors"]
        self.db = sqlite3.connect((self.path/"world").resolve().as_uri()+
                                  ("?mode=ro" if readonly else "?mode=rw"), uri=True, timeout=3)
        try:
            self.db.execute("PRAGMA trusted_schema=OFF")
            self.db.execute("PRAGMA synchronous=FULL")
            if (root/"pin").read_text() != fingerprint(self.spec):
                raise PermissionError("Untrusted manifest")
            self.db.execute("ATTACH DATABASE ? AS witness", ((root/"witness").resolve().as_uri()+"?mode=ro"
                            if readonly else (root/"witness").resolve().as_uri()+"?mode=rw",))
            if not readonly:
                for k in self.keys:
                    self.signers[k] = Ed25519PrivateKey.from_private_bytes((root/k).read_bytes())
                    check(self.keys[k], sign(self.signers[k], self.world))
            self.verify()
        except BaseException:
            self.close()
            raise

    def close(self):
        self.db.close()
        self.sessions.clear()
        self.signers.clear()

    def session(self, actor, scope=("decide", "work")):
        if self.readonly or actor not in self.actors or not set(scope) <= {"decide", "work"}:
            raise PermissionError("Unknown session")
        s = Session(actor, uuid4().hex, frozenset(scope))
        self.sessions[s.id] = s
        return s

    def revoke(self, session):
        with self.db:
            self.db.execute("INSERT OR IGNORE INTO witness.revoked VALUES(?)", (session.id,))

    def permit(self, session, action, target, revision, seconds=180):
        if self.sessions.get(session.id) != session or action not in session.scope or not 0 < seconds <= 240:
            raise PermissionError("Out of scope")
        now = int(time.time())
        body = dict(issuer="access", audience="ferry/2", world=self.world, actor=session.actor,
                    session=session.id, action=action, plan=fingerprint(target), revision=revision,
                    issued=now, expiry=min(self.deadline, now+seconds), nonce=uuid4().hex)
        return sign(self.signers["access"], body)

    def authorize(self, permit, actor, action, target, revision, at, live):
        b = check(self.keys["access"], permit)
        if (b["issuer"] != "access" or b["audience"] != "ferry/2" or b["world"] != self.world
                or b["actor"] != actor or b["action"] != action or b["plan"] != fingerprint(target)
                or b["revision"] != revision or actor not in self.actors
                or not b["issued"] <= at < b["expiry"] <= b["issued"]+240):
            raise PermissionError("Invalid authorization")
        if live:
            s = self.sessions.get(b["session"])
            if (not s or s.actor != actor or action not in s.scope or at >= self.deadline or
                    self.db.execute("SELECT 1 FROM witness.revoked WHERE session=?", (s.id,)).fetchone()):
                raise PermissionError("Expired or revoked session")
        return b["nonce"]

    @contextmanager
    def locked(self):
        if self.readonly:
            raise PermissionError("Inspection only")
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            actual = self.db.execute("SELECT n,head FROM witness.progress").fetchone()
            if actual != (self.n, self.head):
                raise PermissionError("Reconcile before writing")
            yield

    def append(self, event, approvals, private, snapshot=None, failure=lambda _: None):
        """Only called by the trusted reducer. A stock effect needs two distinct live work permits."""
        n = self.n + 1
        if event["n"] != n or len(encode(event)) > 262144 or set(private)-set(self.actors):
            raise ValueError("Sequence, size or audience")
        with self.locked():
            at = int(time.time())
            if at >= self.deadline:
                raise PermissionError("Trial expired")
            if set(approvals) != set(event["actions"]):
                raise PermissionError("Incomplete consent")
            for actor, item in event["actions"].items():
                nonce = self.authorize(approvals[actor], actor, item["kind"], item, n, at, True)
                self.db.execute("INSERT INTO permits VALUES(?,?)", (nonce, n))
            journals = {}
            for actor, value in private.items():
                if len(encode(value)) > 4096:
                    raise ValueError("Journal entry too large")
                self.db.execute("INSERT INTO journal VALUES(?,?,?)", (actor, n, encode(value)))
                journals[actor] = fingerprint([self.world, actor, n, value])
            receipt = None
            if event.get("effect"):
                effect = event["effect"]
                self.check_effect(event)
                if self.db.execute("SELECT count(*) FROM effects").fetchone()[0] >= self.spec["work"]:
                    raise PermissionError("Exhausted")
                receipt = sign(self.signers["stock"], self.settlement(effect, n, at))
                self.db.execute("INSERT INTO effects VALUES(?,?,?)", (effect["id"], n, encode(receipt)))
                failure("before_ack")
            if snapshot is not None:
                self.db.execute("INSERT INTO checkpoints VALUES(?,?)", (n, encode(snapshot)))
            payload = dict(world=self.world, n=n, previous=self.head, event=event, approvals=approvals,
                           journals=journals, receipt=receipt, at=at, checkpoint=fingerprint(snapshot))
            packet = sign(self.signers["access"], payload)
            head = fingerprint(packet)
            self.db.execute("INSERT INTO events VALUES(?,?)", (n, encode(packet)))
            self.db.execute("UPDATE witness.progress SET n=?,head=?", (n, head))
            failure("before_commit")
        self.head, self.n = head, n
        failure("after_commit")

    def check_effect(self, event):
        e = event["effect"]
        if (len(e["crew"]) != 2 or len(set(e["crew"])) != 2 or
                any(event["actions"].get(i) != {"kind": "work", "effect": fingerprint(e)} for i in e["crew"])):
            raise PermissionError("Two independent workers required")

    def settlement(self, effect, n, at):
        return dict(issuer="stock", audience="ferry/2", world=self.world, revision=n, at=at,
                    cost=1, ceiling=self.spec["work"], id=effect["id"], digest=fingerprint(effect))

    def verify(self):
        head, n = fingerprint(self.spec), 0
        nonces, effects, journal_count, checkpoints = set(), 0, 0, 0
        for seq, raw in self.db.execute("SELECT n,packet FROM events ORDER BY n"):
            packet = json.loads(raw)
            b = check(self.keys["access"], packet)
            e, at = b["event"], b["at"]
            n += 1
            if (seq != n or b["n"] != n or e["n"] != n or b["previous"] != head
                    or self.world != b["world"] or set(b["approvals"]) != set(e["actions"])):
                raise ValueError("Broken history")
            for actor, item in e["actions"].items():
                nonce = self.authorize(b["approvals"][actor], actor, item["kind"], item, n, at, False)
                if nonce in nonces:
                    raise PermissionError("Duplicate permit")
                nonces.add(nonce)
            for actor, expected in b["journals"].items():
                row = self.db.execute("SELECT item FROM journal WHERE actor=? AND n=?", (actor, n)).fetchone()
                if not row or fingerprint([self.world,actor,n,json.loads(row[0])]) != expected:
                    raise ValueError("Wrong journal")
                journal_count += 1
            if e.get("effect"):
                self.check_effect(e)
                receipt = check(self.keys["stock"], b["receipt"])
                if receipt != self.settlement(e["effect"], n, at):
                    raise ValueError("Settlement mismatch")
                row = self.db.execute("SELECT receipt FROM effects WHERE id=? AND n=?", (receipt["id"],n)).fetchone()
                if not row or row[0] != encode(b["receipt"]):
                    raise ValueError("Missing settlement")
                effects += 1
            elif b["receipt"] is not None:
                raise ValueError("Unexpected receipt")
            if b["checkpoint"] != fingerprint(None):
                row = self.db.execute("SELECT snapshot FROM checkpoints WHERE n=?", (n,)).fetchone()
                if not row or fingerprint(json.loads(row[0])) != b["checkpoint"]:
                    raise ValueError("Bad checkpoint")
                checkpoints += 1
            head = fingerprint(packet)
        if ((n,head) != self.db.execute("SELECT n,head FROM witness.progress").fetchone()
                or effects > self.spec["work"]):
            raise PermissionError("Rewind or missing progress")
        for table, count in (("journal", journal_count), ("effects", effects), ("checkpoints", checkpoints)):
            if count != self.db.execute(f"SELECT count(*) FROM {table}").fetchone()[0]:
                raise ValueError("Extra records")
        if nonces != {r[0] for r in self.db.execute("SELECT nonce FROM permits")}:
            raise ValueError("Permit index mismatch")
        self.n, self.head = n, head

    def events(self):
        for (raw,) in self.db.execute("SELECT packet FROM events ORDER BY n"):
            yield json.loads(raw)["body"]["event"]


def uuid_hex(key):
    from uuid import UUID
    return UUID(key).hex
