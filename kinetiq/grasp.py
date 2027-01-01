"""Hands on a pole, measured on a skinned mesh.

The surface is linear blend skinning over every joint of the file, the same
weights and matrices a renderer uses. Nothing is snapped: when the arm cannot
reach, the palm leaves the pole and the numbers say so. Metres. The file is
Y up and the body looks along +Z.
"""

import json
import math
import struct
from pathlib import Path

import numpy as np
from scipy.optimize import least_squares

SIDES = ("left", "right")
FINGERS = ("index", "middle", "ring", "pinky")
RADIUS = 0.02
LIMIT = 0.005
KIND = {5121: np.uint8, 5123: np.uint16, 5125: np.uint32, 5126: np.float32}
WIDTH = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}


def turn(axis, angle):
    x, y, z = np.asarray(axis, float) / np.linalg.norm(axis)
    c, s = math.cos(angle), math.sin(angle)
    k = np.array([[0, -z, y], [z, 0, -x], [-y, x, 0]])
    return np.eye(3) + s * k + (1 - c) * k @ k


def unit(v):
    return v / np.linalg.norm(v)


def frame(a, b):
    """Right-handed frame with its first axis along a and its second near b."""
    a = unit(a)
    b = unit(b - a * (a @ b))
    return np.stack([a, b, np.cross(a, b)], 1)


class Body:
    """Rest geometry of one synthetic adult."""

    def __init__(self, vertices, faces, joints, weights, names, parents, rest):
        self.vertices, self.faces = np.asarray(vertices, float), np.asarray(faces)
        self.names, self.parents, self.rest = list(names), dict(parents), {k: np.asarray(v, float) for k, v in rest.items()}
        dense = np.zeros((len(self.vertices), len(self.names)))
        np.add.at(dense, (np.arange(len(dense))[:, None], np.asarray(joints)), np.asarray(weights, float))
        if not np.allclose(dense.sum(1), 1, atol=1e-4):
            raise ValueError("Skin weights must sum to one")
        self.weights = dense / dense.sum(1, keepdims=True)
        n = np.zeros_like(self.vertices)
        p, q, r = self.vertices[self.faces].transpose(1, 0, 2)
        for k in range(3):
            np.add.at(n, self.faces[:, k], np.cross(q - p, r - p))
        self.normals = n / np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-12)

    @classmethod
    def read(cls, path):
        raw = Path(path).read_bytes()
        magic, version, length, size, kind = struct.unpack_from("<4sIII4s", raw)
        if (magic, version, length, kind) != (b"glTF", 2, len(raw), b"JSON"):
            raise ValueError("Expected a binary glTF 2 file")
        data, buffer = json.loads(raw[20 : 20 + size]), raw[28 + size :]

        def values(i):
            a = data["accessors"][i]
            v = data["bufferViews"][a["bufferView"]]
            kind, n = KIND[a["componentType"]], WIDTH[a["type"]]
            if v.get("byteStride", kind().itemsize * n) != kind().itemsize * n or a.get("normalized"):
                raise ValueError("Unsupported layout")
            return np.frombuffer(buffer, kind, a["count"] * n, v.get("byteOffset", 0) + a.get("byteOffset", 0)).reshape(-1, n)

        skin, mesh = data["skins"][0], data["meshes"][0]["primitives"][0]
        sets = range(sum(k.startswith("JOINTS_") for k in mesh["attributes"]))
        names = [data["nodes"][i]["name"] for i in skin["joints"]]
        at = np.linalg.inv(values(skin["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1).astype(float))
        if np.abs(at[:, :3, :3] - np.eye(3)).max() > 1e-4:
            raise ValueError("Expected joints aligned with the model at rest")
        parents = {}
        for i in skin["joints"]:
            for c in data["nodes"][i].get("children", []):
                parents[data["nodes"][c]["name"]] = data["nodes"][i]["name"]
        body = cls(
            values(mesh["attributes"]["POSITION"]),
            values(mesh["indices"]).reshape(-1, 3),
            np.hstack([values(mesh["attributes"][f"JOINTS_{i}"]) for i in sets]),
            np.hstack([values(mesh["attributes"][f"WEIGHTS_{i}"]) for i in sets]),
            names,
            {k: v for k, v in parents.items() if v in names},
            dict(zip(names, at[:, :3, 3])),
        )
        body.check()
        return body

    def check(self):
        """Metres, y up, left on the left and the skin the right way out, or no measurement at all."""
        for side in SIDES:
            if f"{side}_arm" not in self.rest:
                raise ValueError(f"No {side} arm")
            arm = np.linalg.norm(self.rest[f"{side}_hand"] - self.rest[f"{side}_arm"])
            if not 0.35 < arm < 0.85:
                raise ValueError(f"An arm of {arm:.3g} is not in metres")
        if self.rest["left_arm"][0] <= self.rest["right_arm"][0]:
            raise ValueError("The body is mirrored")
        p, q, r = self.vertices[self.faces].transpose(1, 0, 2)
        if np.einsum("ij,ij->", p, np.cross(q, r)) <= 0:
            raise ValueError("The skin is inside out")

    def reshaped(self, stretch, girth=1.0):
        """Another adult from the same topology. Bones change length, not only size.

        `stretch` maps a joint to the factor for the bone that ends there. Each
        vertex follows its own bones, so a long shin is a long shin in the skin.
        """
        order = [n for n in self.names if n not in self.parents]
        for n in order:
            order += [c for c in self.names if self.parents.get(c) == n]
        moved = {}
        for n in order:
            p = self.parents.get(n)
            moved[n] = self.rest[n] if p is None else moved[p] + (self.rest[n] - self.rest[p]) * stretch.get(n, 1.0)
        shift = np.zeros_like(self.vertices)
        for i, n in enumerate(self.names):
            ends = [c for c in self.names if self.parents.get(c) == n and stretch.get(c, 1.0) != 1.0]
            local = self.vertices - self.rest[n]
            scaled = local.copy()
            if ends:
                axis = self.rest[ends[0]] - self.rest[n]
                length = np.linalg.norm(axis)
                along = np.clip(local @ axis / length, 0, length)[:, None]
                scaled += along * (stretch[ends[0]] - 1) * axis / length
            shift += self.weights[:, [i]] * (scaled + moved[n] - self.vertices)
        v = self.vertices + shift
        core = self.rest["spine_1"] if "spine_1" in self.rest else np.zeros(3)
        torso = sum((self.weights[:, i] for i, n in enumerate(self.names) if n.startswith(("spine", "hips")) and "twist" not in n), np.zeros(len(v)))
        v[:, 2] += torso * (girth - 1) * (v[:, 2] - core[2])
        floor = v[:, 1].min()
        v[:, 1] -= floor
        out = object.__new__(Body)
        out.__dict__ = dict(self.__dict__, vertices=v, rest={k: p - [0, floor, 0] for k, p in moved.items()})
        return out

    def span(self, a, b):
        return float(np.linalg.norm(self.rest[a] - self.rest[b]))

    def measures(self):
        leg = self.span("left_leg", "left_knee") + self.span("left_knee", "left_foot")
        # Mass and its height come from the enclosed volume at 985 kg per cubic metre.
        p, q, w = self.vertices[self.faces].transpose(1, 0, 2)
        cone = np.einsum("ij,ij->i", p, np.cross(q, w)) / 6
        middle = (cone[:, None] * (p + q + w) / 4).sum(0) / cone.sum()
        return dict(
            height=round(float(np.ptp(self.vertices[:, 1])), 4),
            mass=round(float(abs(cone.sum())) * 985, 1),
            centre=round(float(middle[1] - self.vertices[:, 1].min()), 4),
            forefoot=round(float(self.vertices[self.vertices[:, 1] < 0.04, 2].max() - self.rest["left_foot"][2]), 4),
            shoulder=round(float(self.rest["left_arm"][1]), 4),
            across=round(self.span("left_arm", "right_arm"), 4),
            leg=round(leg, 4),
            arm=round(self.span("left_arm", "left_elbow") + self.span("left_elbow", "left_hand"), 4),
        )


class Hand:
    """One hand and the pole it was fitted to."""

    def __init__(self, body, side, radius=RADIUS):
        self.body, self.side, self.radius = body, side, radius
        r = body.rest
        j = lambda n: r[f"{side}_hand" + (f"_{n}" if n else "")]
        self.wrist = j("")
        reach = unit(j("middle_1") - self.wrist)
        across = j("pinky_1") - j("index_1")
        palm = np.cross(reach, across)
        # The thumb rests on the palm side of the hand.
        if palm @ (j("thumb_3") - self.wrist) < 0:
            palm = -palm
        self.axes = frame(reach, palm)
        self.knuckles = np.mean([j(f"{f}_1") for f in FINGERS], 0)
        self.bend = unit(np.cross(self.axes[:, 0], self.axes[:, 1]))
        self.joints = [n for n in body.names if n == f"{side}_hand" or n.startswith(f"{side}_hand_")]
        own = sum(body.weights[:, body.names.index(n)] for n in self.joints)
        self.skin = np.flatnonzero(own > 0.5)
        # The bearing strip is chosen at rest, before any pole exists: the palm side
        # of the hand from 12 mm behind the knuckle line to the middle of the first
        # finger bones, without the thumb.
        thumb = sum(body.weights[:, body.names.index(n)] for n in self.joints if "_thumb_" in n)
        local = (body.vertices - self.knuckles) @ self.axes
        first = np.mean([body.span(f"{side}_hand_{f}_1", f"{side}_hand_{f}_2") for f in FINGERS])
        half = 0.55 * np.linalg.norm(across)
        ok = (own > 0.99) & (thumb < 0.01) & (body.normals @ self.axes[:, 1] > 0.6)
        ok &= (local[:, 0] > -0.012) & (local[:, 0] < 0.6 * first) & (np.abs(local[:, 2]) < half)
        self.strip = np.flatnonzero(ok)
        if len(self.strip) < 20:
            raise ValueError("No bearing surface found")
        self.fit()

    def curled(self, curl, vertices):
        """Bend the fingers. Returns vertices in the rest frame of the body."""
        body, side = self.body, self.side
        out = np.zeros((len(vertices), 3))
        used = np.zeros(len(vertices))
        at = {f"{side}_hand": (np.eye(3), self.wrist)}
        for n in self.joints[1:]:
            finger, k = n.rsplit("_", 2)[1:]
            k = int(k)
            up = body.parents[n]
            rot, pos = at[up]
            p = pos + rot @ (body.rest[n] - body.rest[up])
            # The fourth joint of a finger is its tip. It has no hinge.
            bend = curl[finger][k - 1] if k < 4 else 0.0
            at[n] = (rot @ turn(self.hinge[finger], bend) if bend else rot, p)
        for n, (rot, p) in at.items():
            w = body.weights[vertices, body.names.index(n)]
            out += w[:, None] * ((body.vertices[vertices] - body.rest[n]) @ rot.T + p)
            used += w
        return out / used[:, None]

    def owned(self, finger, joints, least=0.6):
        names = [f"{self.side}_hand_{finger}_{k}" for k in joints]
        return np.flatnonzero(sum(self.body.weights[:, self.body.names.index(n)] for n in names) > least)

    def fit(self):
        """Place the pole by the strip alone, then close each finger until it touches."""
        r, s = self.body.rest, self.side
        thumb = unit(r[f"{s}_hand_thumb_3"] - r[f"{s}_hand_thumb_2"])
        self.hinge = {f: self.bend for f in FINGERS}
        self.hinge["thumb"] = unit(np.cross(thumb, self.axes[:, 1]))
        flat = {f: [0.0, 0.0, 0.0] for f in (*FINGERS, "thumb")}

        def place(x):
            line = self.axes[:, 2] + self.axes[:, 0] * x[2] + self.axes[:, 1] * x[3]
            return self.knuckles + self.axes @ np.array([x[0], x[1], 0]), unit(line)

        def closed(x):
            return dict(flat, **{f: [x[4 + i], 0.0, 0.0] for i, f in enumerate(FINGERS)})

        def gap(x):
            c, a = place(x)
            return distance(self.curled(closed(x), self.strip), c, a, self.radius)

        low, high = [-0.02, 0.01, -0.6, -0.4], [0.035, 0.07, 0.6, 0.4]
        best = least_squares(gap, [0.005, 0.035, 0, 0, 0.5, 0.5, 0.5, 0.5], bounds=(low + [0.0] * 4, high + [1.4] * 4), loss="soft_l1", f_scale=0.003)
        self.centre, self.line = place(best.x)
        curl = closed(best.x)
        # KINETIQ 14: each finger wraps the pole with all three hinges at once. The
        # pads of every finger bone are asked to touch, penetration costs four times
        # a gap, and the sides of the finger may not enter the pole either. KINETIQ 13
        # closed one hinge at a time, which left the far pads 9 to 14 mm off a 40 mm pole.
        for f in FINGERS:
            mine = self.owned(f, (1, 2, 3, 4))
            pad = self.body.normals[mine] @ self.axes[:, 1] > 0.5
            far = self.owned(f, (3, 4))
            tip = np.isin(mine, far) & pad

            def wrap(x, f=f, mine=mine, pad=pad, tip=tip):
                d = self.off(dict(curl, **{f: [x[0], x[1], x[2]]}), mine)
                return np.where(d < 0, 4 * d, np.where(tip, 1.0 * d, np.where(pad, 0.6 * d, 0)))

            start = [max(curl[f][0], 0.3), 1.0, 0.8]
            curl[f] = [float(v) for v in least_squares(wrap, start, bounds=([0.0, 0.0, 0.0], [1.7, 1.9, 1.4]), loss="soft_l1", f_scale=0.002).x]
        # Then the pole and all twelve hinges settle together: the bearing strip and
        # the pads of every finger bone share one pole. A rigid palm cannot put the
        # first finger bones on a 40 mm pole while the strip alone places it; moving
        # the pole a few millimetres toward the fingers puts both within 5 mm.
        pad_all = np.concatenate([self.owned(f, (2, 3, 4)) for f in FINGERS])
        pad_all = pad_all[self.body.normals[pad_all] @ self.axes[:, 1] > 0.5]
        shared = np.union1d(self.strip, pad_all)
        counts = np.isin(shared, self.strip) | np.isin(shared, pad_all)

        def settle(x):
            c, a = place(x[:4])
            bent = dict(curl, **{f: [x[4 + 3 * i], x[5 + 3 * i], x[6 + 3 * i]] for i, f in enumerate(FINGERS)})
            d = distance(self.curled(bent, shared), c, a, self.radius)
            return np.where(d < 0, 2 * d, np.where(counts, d, 0))

        x0 = np.clip(list(best.x[:4]) + [v for f in FINGERS for v in curl[f]], low + [0.0] * 12, high + [1.7, 1.9, 1.5] * 4)
        joint = least_squares(settle, x0, bounds=(low + [0.0] * 12, high + [1.7, 1.9, 1.5] * 4))
        self.centre, self.line = place(joint.x[:4])
        for i, f in enumerate(FINGERS):
            curl[f] = [float(v) for v in joint.x[4 + 3 * i: 7 + 3 * i]]
        mine = self.owned("thumb", (2, 3, 4))

        def over(x):
            d = self.off(dict(curl, thumb=[x[0], x[1], x[2]]), mine)
            return np.append(np.where(d < 0, 2 * d, 0), 0.02 * (np.sort(d)[: len(d) // 6]))

        curl["thumb"] = [float(v) for v in least_squares(over, [0.1, 0.1, 0.1], bounds=([-0.6] * 3, [0.9] * 3)).x]
        self.curl = curl
        self.held = self.curled(curl, self.strip)
        self.residual = distance(self.held, self.centre, self.line, self.radius)

    def off(self, curl, vertices):
        return distance(self.curled(curl, vertices), self.centre, self.line, self.radius)


class Arm:
    """Two bones, a wrist, and a pole that is where the load puts it."""

    def __init__(self, body, side):
        self.body, self.side, self.hand = body, side, Hand(body, side)
        r = body.rest
        self.upper = r[f"{side}_elbow"] - r[f"{side}_arm"]
        self.lower = r[f"{side}_hand"] - r[f"{side}_elbow"]
        sign = 1 if side == "left" else -1
        # The pole runs along the walk with the thumb forward.
        h = self.hand
        thumbward = r[f"{side}_hand_index_1"] - r[f"{side}_hand_pinky_1"]
        self.along = h.line if h.line @ thumbward > 0 else -h.line
        self.sign = sign

    def hang(self, outward):
        """Straight-arm distance from the shoulder down to the pole, that far to the side."""
        low, high = 0.3, 1.0
        side = self.sign * outward
        for _ in range(24):
            mid = (low + high) / 2
            ok = self.solve(np.zeros(3), np.array([side, -mid, 0.02]), [0, 0, 1])["short"] <= 0
            low, high = (mid, high) if ok else (low, mid)
        return low

    def solve(self, shoulder, pole, direction, slack=0.999):
        """World frame of the hand for a pole through `pole` along `direction`.

        The hand may roll about the pole and lines up with the forearm. If the
        arm is too short it stops at full stretch and the palm comes away.
        """
        h, d = self.hand, unit(np.asarray(direction, float))
        shoulder, pole = np.asarray(shoulder, float), np.asarray(pole, float)
        a, b = np.linalg.norm(self.upper), np.linalg.norm(self.lower)
        down = unit(pole - shoulder)
        for _ in range(4):
            rot = frame(d, down) @ frame(self.along, h.axes[:, 0]).T
            wrist = pole + rot @ (h.wrist - h.centre)
            gap = wrist - shoulder
            far = np.linalg.norm(gap)
            reach = max(min(far, slack * (a + b)), abs(a - b) + 1e-3)
            e = gap / far
            x = (a * a - b * b + reach * reach) / (2 * reach)
            back = np.array([0.0, 0.0, -1.0])
            back = unit(back - e * (e @ back))
            elbow = shoulder + e * x + back * math.sqrt(max(0.0, a * a - x * x))
            got = shoulder + e * reach
            down = unit(got - elbow)
        fore = unit(got - elbow)

        def between(u, v):
            return math.degrees(math.acos(np.clip(u @ v, -1, 1)))

        return dict(rot=rot, wrist=got, elbow=elbow, short=far - reach, wrist_bend=between(fore, rot @ h.axes[:, 0]), elbow_bend=between(unit(elbow - shoulder), fore))

    def surface(self, pose, vertices=None):
        """Skinned vertices in the world. The strip has no weight above the wrist."""
        v = self.hand.held if vertices is None else self.hand.curled(self.hand.curl, vertices)
        return (v - self.hand.wrist) @ pose["rot"].T + pose["wrist"]


def distance(points, pole, direction, radius=RADIUS):
    d = points - pole
    a = unit(np.asarray(direction, float))
    return np.linalg.norm(d - np.outer(d @ a, a), axis=1) - radius


# Six more adults for the second community. Bone by bone, not one size factor.
# Grip strength is authored by a draw that sees neither height nor shape.
SECOND = (
    dict(leg=1.06, shin=1.02, upper=1.05, fore=1.04, trunk=1.02, girth=0.94),
    dict(leg=0.93, shin=0.95, upper=0.96, fore=0.97, trunk=0.97, girth=1.12),
    dict(leg=1.02, shin=1.07, upper=1.01, fore=1.06, trunk=0.98, girth=1.0),
    dict(leg=0.96, shin=0.92, upper=1.03, fore=0.95, trunk=1.04, girth=1.08),
    dict(leg=1.09, shin=1.08, upper=1.08, fore=1.07, trunk=1.03, girth=1.03),
    dict(leg=0.9, shin=0.93, upper=0.94, fore=0.93, trunk=0.95, girth=0.92),
)


def people(directory):
    """Twelve bodies from six private files. The files themselves stay where they are."""
    first = [Body.read(Path(directory) / f"{i}-runtime.glb") for i in range(6)]
    second = []
    for body, s in zip(first, SECOND):
        stretch = {}
        for side in SIDES:
            stretch |= {f"{side}_knee": s["leg"], f"{side}_foot": s["shin"], f"{side}_elbow": s["upper"], f"{side}_hand": s["fore"]}
            stretch |= {f"{side}_leg_twist_{k}": s["leg"] for k in (1, 2, 3)} | {f"{side}_knee_twist_{k}": s["shin"] for k in (1, 2, 3)}
            stretch |= {f"{side}_arm_twist_{k}": s["upper"] for k in (1, 2, 3)} | {f"{side}_elbow_twist_{k}": s["fore"] for k in (1, 2, 3)}
        stretch |= {f"spine_{k}": s["trunk"] for k in (1, 2, 3)}
        second.append(body.reshaped(stretch, s["girth"]))
    return first + second


def calibrate(directory):
    import random

    dice = random.Random("grip strength/13")
    rows = []
    for i, body in enumerate(people(directory)):
        arms = [Arm(body, s) for s in SIDES]
        gap = np.concatenate([np.abs(a.hand.residual) for a in arms])
        sunk = min(float(a.hand.off(a.hand.curl, a.hand.skin).min()) for a in arms)
        rows.append(
            dict(body=i, home="landing" if i < 6 else "northlight")
            | body.measures()
            | dict(
                palm_p95_mm=round(float(np.percentile(gap, 95)) * 1000, 2),
                palm_max_mm=round(float(gap.max()) * 1000, 2),
                deepest_finger_mm=round(-sunk * 1000, 2),
                strip=int(sum(len(a.hand.strip) for a in arms)),
                grip_n=round(dice.uniform(300, 520)),
            )
        )
    return dict(note="Synthetic adults. Lengths in metres, measured on the skin and joints of each file. Grip strength is authored and does not depend on any length.", bodies=rows)


if __name__ == "__main__":
    import sys

    print(json.dumps(calibrate(sys.argv[1]), indent=1))
