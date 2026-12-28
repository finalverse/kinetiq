"""A single witnessed owner cursor. Local edition logs never independently grant control."""

from uuid import uuid4, UUID
from .trial import Trial, TRUST, sign, fingerprint
from kinetiq.ferry.ledger import check
from .verify import require


def measurement(t, recipient, now, expiry, width=2180):
    claim = dict(
        source=t.world,
        audience=recipient,
        unit="mm",
        value=width,
        geometry="west/1",
        kind="work-lane-width",
        at=now,
        until=expiry,
        scope="public-measurement",
        evidence=t.head,
    )
    return sign(t.signers["access"], claim)


def read_lesson(blob, key, origin, audience, now, geometry, evidence):
    if not blob:
        return "none"
    lesson = check(key, blob)
    require(
        set(lesson) == set("source audience unit value geometry kind at until scope evidence".split())
        and lesson["kind"] == "work-lane-width"
        and lesson["scope"] == "public-measurement"
        and lesson["audience"] == audience
        and lesson["source"] == origin
        and lesson["unit"] == "mm"
        and lesson["value"] == 2180
        and lesson["evidence"] == evidence,
        "Invalid public observation",
    )
    if not lesson["at"] <= now < lesson["until"]:
        return "expired"
    if lesson["geometry"] != geometry:
        return "changed"
    return "valid"


def commit(t, actor, kind, data, private=None, hook=lambda s: None):
    n = t.n + 1
    item = dict(kind="decide", operation=kind, plan=fingerprint(data))
    session = t.session(actor, ("decide",))
    t.append(
        dict(n=n, actions={actor: item}, operation=kind, data=data),
        {actor: t.permit(session, "decide", item, n)},
        {} if private is None else {actor: private},
        failure=hook,
    )
    t.revoke(session)


class Journey:
    @staticmethod
    def create(root, trust=TRUST, scenario=None):
        root.mkdir(mode=0o700, parents=True)
        ids = {}
        for place, body in [("Pier", 1), ("Inlet", 0)]:
            local = uuid4().hex
            inlet = place == "Inlet" and scenario is not None
            t = Trial.create(
                root / place,
                trust,
                [local, *("BCDEFGH" if inlet else ["neighbor"])],
                dict(place=place, body=body, experiment=scenario if inlet else None),
                work=int(inlet),
            )
            ids[place] = [t.world, local]
            t.close()
        desk = Trial.create(root / "registry", trust, [uuid4().hex], dict(editions=ids), work=0)
        desk.close()
        return Journey(root, trust)

    def __init__(self, root, trust=TRUST, readonly=False):
        self.desk = Trial(root / "registry", trust, readonly=readonly)
        self.identity = self.desk.actors[0]
        self.editions = {}
        self.used = set()
        self.state = dict(owner="Pier", pending=None, ack=None)
        try:
            for place, (edition, local) in self.desk.spec["initial"]["editions"].items():
                t = Trial(root / place, trust, readonly=readonly)
                self.editions[place] = t
                require((t.world, t.actors[0]) == (edition, local), "Bad identity mapping")
            for e in self.desk.events():
                self.apply(e["operation"], e["data"])
        except BaseException:
            self.close()
            raise

    def close(self):
        self.desk.close()
        for t in self.editions.values():
            t.close()

    def apply(self, op, data):
        s = self.state
        if op == "depart":
            require(
                type(data) is dict
                and set(data) == {"to", "from", "nonce"}
                and data["to"] in self.editions
                and data["from"] in self.editions
                and type(data["nonce"]) is str
                and UUID(data["nonce"]).hex == data["nonce"]
                and data["nonce"] not in self.used,
                "Invalid or reused ticket",
            )
            require(s["owner"] == data["from"] and s["ack"] is None and data["to"] != s["owner"], "Inactive")
            self.used.add(data["nonce"])
            s.update(owner=None, pending=data.copy())
        elif op in ("accept", "revoke"):
            require(s["pending"] is not None and data == s["pending"], "Stale or consumed ticket")
            s.update(
                owner=data["to" if op == "accept" else "from"],
                pending=None,
                ack=data["nonce"] if op == "accept" else None,
            )
        elif op == "ack":
            require(s["ack"] is not None and data == s["ack"], "No pending acknowledgment")
            s["ack"] = None
        else:
            raise ValueError("Unknown operation")

    def move(self, op, data, hook=lambda s: None):
        previous = self.state.copy()
        self.apply(op, data)
        try:
            commit(self.desk, self.identity, op, data, hook=hook)
        except BaseException:
            if op == "depart":
                self.used.discard(data["nonce"])
            self.state = previous
            raise

    def depart(self, dest, hook=lambda s: None):
        origin = self.state["owner"]
        require(origin is not None and dest in self.editions, "No active source")
        ticket = {"from": origin, "to": dest, "nonce": uuid4().hex}
        self.move("depart", ticket, hook)
        return ticket

    def remember(self, place, data):
        # The host serializes control through one registry transaction. Both logs
        # must be current. No destination session is revived on restore.
        with self.desk.locked():
            require(self.state["owner"] == place, "Suspended controller")
            t = self.editions[place]
            commit(t, t.actors[0], "local", data)
