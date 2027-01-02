"""Dry rehearsal and measured station fits in a Y-up drawing frame.

Reads KINETIQ operator meshes on demand. No private meshes or native runtime
are needed for replay. GPU callbacks receive the original gpu.pack payload.
"""

import math
from dataclasses import dataclass

import numpy as np

from .. import gpu, handle
from ..grasp import distance


@dataclass(frozen=True)
class Interface:
    center_mm: tuple = (0, 1100, 520)
    radius_mm: int = 200
    pin_mm: int = 15
    kind: str = "crank"
    swept: tuple = ((-100, 1000, -450), (100, 1200, 450))

    def __post_init__(self):
        if self.kind not in ("crank", "rope_end") or not (
            1 <= self.pin_mm <= 50 and 1 <= self.radius_mm <= 500
        ):
            raise ValueError("unsupported interface")
        if not (
            len(self.center_mm) == 3
            and len(self.swept) == 2
            and all(len(p) == 3 for p in self.swept)
            and all(
                type(x) is int and abs(x) <= 10000
                for p in (self.center_mm, *self.swept)
                for x in p
            )
            and all(a < b for a, b in zip(*self.swept))
        ):
            raise ValueError("invalid drawing envelope")


def clearance(box, swept):
    """Signed separating distance on the strongest axis, in mm."""
    return max(
        max(a - d, c - b) for a, b, c, d in zip(box["lo_mm"], box["hi_mm"], *swept)
    )


def episodes(values, band=25):
    """A continuous brush is one episode, regardless of sample count."""
    if not values or any(v is None or not math.isfinite(v) for v in values):
        return None
    near = [0 < v <= band for v in values]
    return {
        "near": sum(v and not prev for v, prev in zip(near, [False] + near)),
        "incursion": any(v <= 0 for v in values),
        "minimum_mm": min(values),
    }


def _stats(samples):
    mm = 1000 * np.stack(samples)
    per_frame = np.percentile(abs(mm), 95, axis=1)
    return {
        "p50": float(np.median(abs(mm))),
        "p95": float(np.percentile(abs(mm), 95)),
        "max": float(abs(mm).max()),
        "deepest": max(0.0, float(-mm.min())),
        "worst_frame_p95": float(per_frame.max()),
        "samples": mm.size,
        "loss_frames": int((per_frame > 5).sum()),
    }


def measure(
    arm, station, stand_mm, *, steps=72, readback=None, capture=None, roll_deg=0
):
    """Re-fit an entire cycle. Sample the closure as well as the start.

    A measured local envelope cannot grant a world clearance. Keep these
    results separate from a host's placement, support and consent decisions.
    """
    if (
        not 36 <= steps <= 720
        or len(stand_mm) != 3
        or stand_mm[1] != 0
        or any(type(v) is not int or abs(v) > 5000 for v in stand_mm)
    ):
        raise ValueError(
            "expected standing point in integer millimetres and 36..720 samples"
        )
    hand = arm.hand
    if abs(hand.radius * 1000 - station.pin_mm) > 1e-6:
        raise ValueError("wrong grip radius")
    centre, stand = (np.array(v) / 1000 for v in (station.center_mm, stand_mm))
    rotation, shoulder, box = handle.placed(arm.body, arm.side, stand, centre)
    x, _, z = stand_mm
    box2 = {"lo_mm": [x - 250, 0, z - 250], "hi_mm": [x + 250, 1800, z + 250]}
    gap = min(clearance(b, station.swept) for b in (box, box2))
    axis = (
        np.array([0.0, 0.0, 1.0])
        if station.kind == "crank"
        else np.array([0.0, 1.0, 0.0])
    )
    verts = np.concatenate((hand.strip, gpu.pads(hand)))
    if len(verts) == len(hand.strip):
        raise ValueError("no pad samples")
    rest = hand.curled(hand.curl, verts)
    palms, pads, slip, frames = [], [], [], []
    delta = 0.0
    for i in range(steps + 1):
        phase = 2 * math.pi * i / steps
        c, s = math.cos(phase), math.sin(phase)
        offset = [-c, -s, 0] if station.kind == "crank" else [0, (c - 1) / 2, 0]
        target = centre + np.array(offset) * (station.radius_mm / 1000)
        pose = (
            arm.solve(shoulder, target, axis)
            if roll_deg is None
            else swivel(arm, shoulder, target, axis, math.radians(roll_deg))
        )
        cpu = (rest - hand.wrist) @ pose["rot"].T + pose["wrist"]
        skin = cpu
        if readback is not None:
            raw = readback(
                gpu.pack(arm.body, verts, hand.joints, gpu.matrices(arm, pose)),
                len(verts),
            )
            if len(raw) != len(verts) * 16:
                raise ValueError("incomplete GPU sample")
            data = np.frombuffer(raw, "<f4")
            if not np.isfinite(data).all() or data[3 * len(verts) :].min() <= 0:
                raise ValueError("invalid GPU sample")
            skin = data[: 3 * len(verts)].reshape(-1, 3)
            delta = max(delta, float(abs(skin - cpu).max() * 1000))
        if not np.isfinite(skin).all():
            raise ValueError("invalid skin")
        palm, pad = np.split(
            distance(skin, target, axis, hand.radius), [len(hand.strip)]
        )
        palms.append(palm)
        pads.append(pad)
        slip.append((skin - target) @ axis)
        frames.append(
            {
                "target": target.tolist(),
                "elbow": pose["elbow"].tolist(),
                "wrist": pose["wrist"].tolist(),
                "rotation": pose["rot"].tolist(),
                "short_mm": float(abs(pose["short"]) * 1000),
                "elbow_deg": float(pose["elbow_bend"]),
                "wrist_deg": float(pose["wrist_bend"]),
                "pad_p95_mm": float(np.percentile(abs(pad), 95) * 1000),
            }
        )
        if capture:
            capture(i, rotation, shoulder, target, pose, skin)
    worst = max(range(steps), key=lambda k: frames[k]["short_mm"])
    reach = frames[worst]["short_mm"]
    slide = float(np.ptp(slip, axis=0).max() * 1000)
    palm, pad = _stats(palms[:-1]), _stats(pads[:-1])
    elbow = max(f["elbow_deg"] for f in frames)
    wrist = max(f["wrist_deg"] for f in frames)
    elbow_speed = float(
        np.linalg.norm(np.diff([f["elbow"] for f in frames], axis=0), axis=1).max()
        * steps
        / 2
    )
    ok = (
        elbow_speed <= 3
        and gap > 0
        and reach <= 0.001
        and slide <= 1
        and delta <= 0.01
        and elbow < 165
        and wrist <= 90
        and all(m["loss_frames"] == 0 and m["deepest"] <= 8 for m in (palm, pad))
    )
    return {
        "at": list(stand_mm),
        "side": arm.side,
        "passed": bool(ok),
        "source": "metal" if readback is not None else "cpu",
        "steps": steps,
        "sample_degrees": 360 / steps,
        "palm": palm,
        "pad": pad,
        "short_mm": reach,
        "far_phase": worst / steps,
        "axial_slip_mm": slide,
        "elbow_peak_m_s_at_half_hz": elbow_speed,
        "wrist_deg": wrist,
        "elbow_deg": elbow,
        "clearance": episodes([gap]),
        "gpu_delta_mm": delta if readback is not None else None,
        "frames": frames,
        "shoulder": shoulder.tolist(),
        "body_rotation": rotation.tolist(),
    }


def swivel(arm, shoulder, target, axis, roll):
    """Keep one continuous roll offset throughout the turn.

    For a fixed grip the elbow lies on a circle. Project the straight-wrist
    elbow onto that circle instead of always bending toward drawing -Z.
    """
    from ..grasp import frame, turn, unit

    h = arm.hand
    radial = target - shoulder
    side = 1 if getattr(arm, "side", "right") == "right" else -1
    # Bias the palm downward near the top of a vertical crank. A radial
    # reference alone can flip by half a turn as the pin passes the shoulder.
    if abs(axis[2]) > 0.99:
        radial = radial - np.array([side * 0.150, 0.080, 0.0])
    if np.linalg.norm(np.cross(axis, radial)) < 1e-7:
        raise ValueError("singular roll reference")
    rot = turn(axis, roll) @ frame(axis, radial) @ frame(arm.along, h.axes[:, 0]).T
    wanted = target + rot @ (h.wrist - h.centre)
    a, b = np.linalg.norm(arm.upper), np.linalg.norm(arm.lower)
    d = np.linalg.norm(wanted - shoulder)
    length = np.clip(d, abs(a - b) + 0.001, 0.999 * (a + b))
    e = unit(wanted - shoulder)
    wrist = shoulder + length * e
    x = (a * a - b * b + length * length) / (2 * length)
    direction = rot @ h.axes[:, 0]
    pole = e * (e @ direction) - direction
    # A pure wrist optimum can put the elbow above the face at top dead
    # centre. Keep an outward, slightly lowered guide in the elbow plane.
    if abs(axis[2]) > 0.99:
        guide = np.array([side, -0.25, 0.25])
        pole += 1.4 * (guide - e * (e @ guide))
    if np.linalg.norm(pole) < 1e-7:
        raise ValueError("singular elbow plane")
    elbow = shoulder + e * x + unit(pole) * math.sqrt(max(0.0, a * a - x * x))
    fore = unit(wrist - elbow)

    def bend(v):
        return math.degrees(math.acos(np.clip(fore @ v, -1, 1)))

    return {
        "rot": rot,
        "wrist": wrist,
        "elbow": elbow,
        "short": d - length,
        "wrist_bend": bend(direction),
        "elbow_bend": bend(unit(elbow - shoulder)),
    }
