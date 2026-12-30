"""Independent support and reach audit for assigned transfers.

Input geometry is the trusted synthetic Connect calibration set. The pose is
a separate proxy computed after scoring. This never changes rig weights,
grants a physical permission, or creates events in a world.
"""

import json
import math
import sqlite3
import struct
from hashlib import sha256
from pathlib import Path

import numpy as np


def rest(raw):
    magic, version, length, size, kind = struct.unpack_from("<4sIII4s", raw)
    if (magic, version, length, kind) != (b"glTF", 2, len(raw), b"JSON") or size > 8_388_608:
        raise ValueError("Connect container")
    data = json.loads(raw[20 : 20 + size])
    if data["asset"]["extras"]["source"] != "synthetic" or len(data["skins"][0]["joints"]) != 88:
        raise ValueError("Expected a synthetic 88-joint calibration")
    nodes = data["nodes"]
    out = {}

    def visit(i, parent):
        n = nodes[i]
        if n["name"] in out or set(n) - {"name", "translation", "children"}:
            raise ValueError("Unexpected rest hierarchy")
        a, b, c = n["translation"]
        pos = parent + np.array([a, -c, b])
        if not np.isfinite(pos).all():
            raise ValueError("Non-finite position")
        out[n["name"]] = pos
        for k in n.get("children", []):
            visit(k, pos)

    visit(data["skins"][0]["joints"][0], np.zeros(3))
    if len(out) != 88:
        raise ValueError("Incomplete hierarchy")
    return out


def joint(a, c, u, v, pole):
    """Closed-form elbow/knee with a specified bend plane."""
    d = math.dist(a, c)
    if not 0 < d or not abs(u - v) < d < u + v:
        raise ValueError("Infeasible reach")
    r = (c - a) / d
    t = pole - r * np.dot(r, pole)
    if np.linalg.norm(t) < 1e-9:
        raise ValueError("Bend singularity")
    x = (u * u - v * v + d * d) / (2 * d)
    return a + x * r + math.sqrt(max(0, u * u - x * x)) * t / np.linalg.norm(t)


def pose(rig, seat, center, axis, s, step, span, first):
    """Motion proxy in ENU. Reconstruct alternating fixed plants from path length."""
    side = "right_" if seat == 0 else "left_"
    sign = 2 * seat - 1
    hand = center + np.array([sign * 0.52, 0, 1.06])
    base = center + np.array([sign * 0.86, -0.24, 0])
    # Slight crouch under load. Keep the gaze across the pier.
    body = base + np.array([0, 0, -0.078 + 0.007 * math.cos(2 * math.pi * s / step)])
    arm = body + rig[side + "arm"]
    u = math.dist(rig[side + "arm"], rig[side + "elbow"])
    v = math.dist(rig[side + "elbow"], rig[side + "hand"]) + math.dist(
        rig[side + "hand"], rig[side + "hand_middle_1"]
    )
    elbow = joint(arm, hand, u, v, np.array([0.0, -1.0, 0.0]))
    # Reconstruct distal endpoints from bone lengths, not a snapped target.
    wrist = elbow + v * (hand - elbow) / math.dist(hand, elbow)
    grip_error = math.dist(wrist, hand)
    limbs = []
    planted = {}
    for i, leg in enumerate(("right_", "left_")):
        hip = body + rig[leg + "leg"]
        length = math.dist(rig[leg + "leg"], rig[leg + "knee"])
        calf = math.dist(rig[leg + "knee"], rig[leg + "foot"])
        phase = s / step + i
        stride = math.floor(phase / 2)
        elapsed = phase - 2 * stride
        foot = (2 * stride + 0.5 - i) * step
        ankle = first + np.array([sign * 0.86 + rig[leg + "leg"][0], -0.24, 0.078])
        if elapsed > 1:
            u = elapsed - 1
            foot += 2 * step * u * u * (3 - 2 * u)
            ankle[2] += 0.057 * math.sin(math.pi * u)
        ankle = ankle + axis * min(span, max(0.0, foot))
        if elapsed <= 1:
            planted[(i, stride)] = ankle
        knee = joint(hip, ankle, length, calf, np.array([0.0, 1.0, 0.0]))
        limbs.append([hip, knee, ankle])
    com = 0.62 * (body + rig["hips"]) + 0.28 * arm + 0.10 * wrist
    return [arm, elbow, wrist], limbs, planted, com, grip_error


def trace(path):
    # Independent read-only projection, alongside the separate signed-ledger verifier.
    db = sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)
    try:
        rows = []
        for (packet,) in db.execute("SELECT packet FROM events ORDER BY n"):
            event = json.loads(packet)["body"]["event"]
            if event["phase"] == "steps":
                rows.extend(event["data"])
        if len(rows) != 120 or [e["n"] for e in rows] != list(range(1, 121)):
            raise ValueError("Missing frame")
        return rows
    finally:
        db.close()


def verify(case, assets, indices):
    frames = trace(case / "world")
    grant = next(f for f in frames if f["terms"])
    t = grant["terms"]
    receipt = frames[grant["n"]]
    if set(receipt["answers"]) != set(t["old"] + t["next"]) or not all(
        a["accept"] for a in receipt["answers"].values()
    ):
        raise ValueError("Incomplete consent")
    pairs = []
    last = [0, 1]
    for row in frames:
        f = row["frame"]
        lamp = f["light"]
        pos = lamp["pos"]
        if pos != last:
            if len(f["contact"]) != 18 or len(lamp["crew"]) != 2:
                raise ValueError("Unsupported movement")
            if row["n"] > receipt["n"] and lamp["crew"] == t["next"]:
                if math.dist(last, pos) > 0.650002:
                    raise ValueError("Carrying speed")
                pairs.append((np.array([*last, 0.0]), np.array([*pos, 0.0]), f))
        last = pos
    if len(pairs) < 3 or not any(e["frame"]["light"]["owners"] == t["next"] for e in frames):
        raise ValueError("Missing continuity or installation")
    first, end = pairs[0][0], pairs[-1][1]
    span = math.dist(first, end)
    axis = (end - first) / span
    slide = 0.0
    residual = 0.0
    raw_gap = 0.0
    balance = 0.0
    poses = []
    bodies = {}
    for i, key in enumerate(t["next"]):
        body = pairs[0][2]["people"][key][1]
        rig = assets[body]
        stride = indices[body] * 0.5
        stance = {}
        for j, (a, b, f) in enumerate(pairs):
            x, y = f["people"][key][0]
            physical = [x + (1 - 2 * i) * 0.34, y + 0.24, 1.06]
            if math.dist(physical, [b[0] + (2 * i - 1) * 0.52, b[1], 1.06]) > 0.000005:
                raise ValueError("Misaligned grip")
            raw_gap = max(raw_gap, max(f["contact"]))
            for k in range(12):
                center = a + (b - a) * k / 12
                arms, legs, feet, com, error = pose(
                    rig, i, center, axis, math.dist(first, center), stride, span, first
                )
                if not feet:
                    raise ValueError("No stance")
                for stamp, p in feet.items():
                    slide = max(slide, math.dist(stance.setdefault(stamp, p), p))
                residual = max(residual, error)
                balance = max(balance, min(math.dist(p[:2], com[:2]) for p in feet.values()))
                if i == 0:
                    poses.append([])
                poses[j * 12 + k].append(
                    np.round(1000 * (np.array([*arms, *legs[0], *legs[1], com]) - center), 0)
                    .astype(int)
                    .tolist()
                )
        bodies[key] = body
    if raw_gap > 0.05 or slide > 0.0001 or residual > 0.00001:
        raise ValueError("Contact failed")
    return dict(
        holders=bodies,
        steps=len(pairs),
        distance_m=round(span, 4),
        fitted_max_mm=round(raw_gap * 1000, 5),
        pose_error_mm=round(residual * 1000, 6),
        planted_drift_mm=round(slide * 1000, 6),
        max_com_offset_mm=round(balance * 1000, 1),
        samples=len(poses),
    ), poses


def audit(directory, assets):
    raw = [(assets / f"{i}.glb").read_bytes() for i in range(8)]
    source = [sha256(data).hexdigest() for data in raw]
    joints = list(map(rest, raw))
    step = (0.61, 0.62, 0.70, 0.73, 0.56, 0.65, 0.66, 0.70)
    reports = {}
    films = []
    for row in json.loads((directory / "receipts.json").read_bytes()):
        if row["outcome"]["accepted"]:
            label = f"{row['seed']}-{row['station']}-predictive"
            if row["arm"] != "B":
                raise ValueError("Check additional model transfer independently")
            study, poses = verify(directory / "cases" / label, joints, step)
            if row["outcome"]["steps"] != study["steps"]:
                raise ValueError("Conflicting reports")
            reports[label] = study
            films.append(poses)
    return dict(glbs=source, reports=reports), films


if __name__ == "__main__":
    import sys

    measurements, motion = audit(Path(sys.argv[1]), Path(sys.argv[2]))
    if len(sys.argv) == 4:
        Path(sys.argv[3]).write_text(json.dumps(motion, separators=(",", ":")))
    print(json.dumps(measurements, sort_keys=True))
