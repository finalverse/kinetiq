"""Hands on poles and handles, skinned on the GPU and read back. KINETIQ 14.

    python -m kinetiq.gpu MESHES OUT.json [--tool gpu_skin] [--seeds 401 448] [--every 5]

The CPU path in `shared.contact` poses the arm, bends the fingers and blends the
skin in numpy. This module derives one 3x4 matrix per hand joint from exactly that
pose, hands the rest vertices, joint indices, weights and matrices to a Metal
compute kernel (`tools/gpu_skin/skin.swift`), reads the skinned vertices back and
measures the palm strip and the finger pads against the pole on what came back.
The CPU surface is computed for the same frame and the two are compared, so a
difference between the rendered skin and the measured skin cannot hide.

Finger pads are the vertices of the second, third and fourth bones of the four
fingers whose rest normal faces the palm side. The gate of KINETIQ 14 is 5 mm at
the 95th percentile of the unsigned distance from pad skin to the pole surface,
on the GPU surface, with no visible slip and no unsupported frame.
"""
import json, os, shutil, struct, subprocess, sys, tempfile
from pathlib import Path

import numpy as np

from .grasp import FINGERS, SIDES, Arm, distance, people, turn
from .shared import DT, METHODS, RULES, SEEDS, SPAN, task, trial

TOOL = os.environ.get("KINETIQ_GPU_SKIN", shutil.which("gpu_skin") or "")


def chain(hand, curl):
    """The rotation and position of every hand joint in the rest frame of the body, as `Hand.curled` places them."""
    body, side = hand.body, hand.side
    at = {f"{side}_hand": (np.eye(3), hand.wrist)}
    for n in hand.joints[1:]:
        finger, k = n.rsplit("_", 2)[1:]
        k = int(k)
        up = body.parents[n]
        rot, pos = at[up]
        p = pos + rot @ (body.rest[n] - body.rest[up])
        bend = curl[finger][k - 1] if k < 4 else 0.0
        at[n] = (rot @ turn(hand.hinge[finger], bend) if bend else rot, p)
    return at


def matrices(arm, pose, curl=None):
    """One 3x4 world matrix per hand joint: rest vertex -> skinned world position."""
    hand = arm.hand
    at = chain(hand, hand.curl if curl is None else curl)
    rot, wrist = pose["rot"], pose["wrist"]
    out = []
    for n in hand.joints:
        r, p = at[n]
        a = rot @ r
        b = rot @ (p - r @ hand.body.rest[n] - hand.wrist) + wrist
        out.append(np.hstack([a, b[:, None]]))
    return np.array(out)


def pack(body, vertices, palette, mats):
    """The kernel's input: positions, per-influence joint index into `palette` (or none) and weight, matrices."""
    names = [body.names.index(n) for n in palette]
    w = body.weights[vertices][:, names]
    k = 8
    order = np.argsort(-w, axis=1)[:, :k]
    rows = np.arange(len(vertices))[:, None]
    joint = np.where(w[rows, order] > 0, order, 0xFFFFFFFF).astype(np.uint32)
    weight = w[rows, order].astype(np.float32)
    head = struct.pack("<III", len(vertices), len(palette), k)
    return head + body.vertices[vertices].astype(np.float32).tobytes() + joint.tobytes() + weight.tobytes() + mats.astype(np.float32).tobytes()


def skin_on_gpu(body, vertices, palette, mats, tool=None):
    tool = tool or TOOL
    if not tool:
        raise RuntimeError("gpu_skin was not found; build tools/gpu_skin/skin.swift and set KINETIQ_GPU_SKIN")
    with tempfile.TemporaryDirectory(prefix="gpu-skin-") as d:
        src, dst = Path(d) / "in.bin", Path(d) / "out.bin"
        src.write_bytes(pack(body, vertices, palette, mats))
        r = subprocess.run([tool, str(src), str(dst)], capture_output=True, text=True)
        if r.returncode:
            raise RuntimeError(r.stderr.strip() or f"gpu_skin exit {r.returncode}")
        raw = dst.read_bytes()
    n = len(vertices)
    out = np.frombuffer(raw, np.float32, n * 3).reshape(-1, 3).astype(float)
    used = np.frombuffer(raw, np.float32, n, n * 12).astype(float)
    return out, used, r.stdout.strip()


def pads(hand):
    """Finger pad vertices: second to fourth bones of the four fingers, rest normal toward the palm side."""
    body, side = hand.body, hand.side
    out = []
    for f in FINGERS:
        names = [f"{side}_hand_{f}_{k}" for k in (2, 3, 4)]
        own = sum(body.weights[:, body.names.index(n)] for n in names)
        out.append(np.flatnonzero((own > 0.6) & (body.normals @ hand.axes[:, 1] > 0.5)))
    return np.concatenate(out)


def frames(directory, seeds, every):
    """The same sampled frames of the same real trials as `shared.contact`: (arm, pose, pole, line, seat, side)."""
    arms = [[Arm(b, s) for s in SIDES] for b in people(directory)]
    drops = [[a.hang(abs(0.28 - abs(a.body.rest[f"{a.side}_arm"][0]))) for a in pair] for pair in arms]
    for seed in seeds:
        for load in (0, 1):
            t, trace = task(seed, load), []
            trial(seed, load, "strangers", trace)
            method = [METHODS["fore_and_aft" if i < 6 else "short_switch"] for i in t.pair]
            for now, holder, lift, tilt, x in trace[::every]:
                if holder != "hands":
                    yield None
                    continue
                for seat, index in enumerate(t.pair):
                    give = 0.03 + (min(abs(t.slope) * SPAN, RULES["stroke"]) if (t.slope > 0) == (seat == 1) else 0)
                    hips = lift[seat] / (1 - method[seat]["soften"])
                    for k, side in enumerate(SIDES):
                        arm = arms[index][k]
                        shoulder = arm.body.rest[f"{side}_arm"] + [0, hips, 0]
                        still = arm.body.rest[f"{side}_arm"]
                        pole = np.array([arm.sign * 0.28, still[1] - drops[index][k] + give + lift[seat], still[2] + 0.02])
                        line = np.array([0.0, tilt, 1.0])
                        yield arm, arm.solve(shoulder, pole, line), pole, line, seat, k, index, now


def contact(directory, seeds=SEEDS, every=5, tool=None):
    palm, pad, diff, slips, short, n, used_bodies = [], [], [], [], 0, 0, set()
    before, roll = {}, 0.0
    skins = {}
    for item in frames(directory, seeds, every):
        if item is None:
            before = {}
            continue
        arm, pose, pole, line, seat, k, index, now = item
        hand = arm.hand
        key = (index, k)
        if key not in skins:
            own = hand.body.weights[:, [hand.body.names.index(j) for j in hand.joints]].sum(1)
            skins[key] = np.flatnonzero(own > 0), pads(hand)
        verts, padv = skins[key]
        gpu, used, _ = skin_on_gpu(hand.body, verts, hand.joints, matrices(arm, pose), tool)
        cpu = arm.surface(pose, verts)
        diff.append(float(np.abs(gpu - cpu).max()))
        where = {v: i for i, v in enumerate(verts)}
        strip = np.array([where[v] for v in hand.strip])
        padi = np.array([where[v] for v in padv])
        palm.append(np.abs(distance(gpu[strip], pole, line)))
        pad.append(distance(gpu[padi], pole, line))
        short += pose["short"] > 1e-6
        a = line / np.linalg.norm(line)
        up = np.array([0.0, 1.0, 0.0]) - a * a[1]
        up /= np.linalg.norm(up)
        mark = np.stack([(gpu[strip] - pole) @ v for v in (a, up, np.cross(a, up))], 1)
        old = before.get((seat, k))
        if old is not None:
            slips.append(float(np.abs(mark[:, 0] - old[:, 0]).max()))
            roll = max(roll, float(np.linalg.norm(mark - old, axis=1).max()))
        before[seat, k] = mark
        used_bodies.add(index)
        n += 1
    palm = np.concatenate(palm) * 1000
    pad = np.concatenate(pad) * 1000
    return dict(
        bodies=len(used_bodies), trials=2 * len(seeds), hand_frames=n, palm_samples=len(palm), pad_samples=len(pad),
        palm_mm=dict(p50=round(float(np.percentile(palm, 50)), 3), p95=round(float(np.percentile(palm, 95)), 3), max=round(float(palm.max()), 3)),
        pad_mm=dict(p50=round(float(np.percentile(np.abs(pad), 50)), 3), p95=round(float(np.percentile(np.abs(pad), 95)), 3),
                    max=round(float(np.abs(pad).max()), 3), deepest=round(float(-pad.min()), 3), furthest=round(float(pad.max()), 3)),
        gate_mm=5.0, palm_passes=bool(np.percentile(palm, 95) <= 5.0), pad_passes=bool(np.percentile(np.abs(pad), 95) <= 5.0),
        slide_along_pole_mm=round(max(slips) * 1000, 4) if slips else 0.0, roll_about_pole_mm_per_frame=round(roll * 1000, 3),
        arm_too_short=int(short), gpu_vs_cpu_max_mm=round(max(diff) * 1000, 6), seconds_between_frames=every * DT,
        surface="linear blend skinning of the private runtime meshes on the GPU (Metal compute), read back to the CPU",
    )


if __name__ == "__main__":
    a = sys.argv[1:]
    tool = a[a.index("--tool") + 1] if "--tool" in a else None
    seeds = range(int(a[a.index("--seeds") + 1]), int(a[a.index("--seeds") + 2]) + 1) if "--seeds" in a else SEEDS
    every = int(a[a.index("--every") + 1]) if "--every" in a else 5
    r = contact(a[0], seeds, every, tool)
    Path(a[1]).write_text(json.dumps(r, indent=1))
    print(json.dumps(r, indent=1))
