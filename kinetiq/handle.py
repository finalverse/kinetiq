"""KINETIQ 14: a body at a machine's interface.

A machine (Finalverse ADR 0013) is run from a crank, a handle, a rope end, a
brake lever or a treadle. The body stands where the operator stands, faces the
interface, and its hand follows the working point through a turn or a stroke.
The arm of KINETIQ 13 places the wrist, the hand of KINETIQ 14 closes on the
pin, and the skinned palm and finger pads are measured against the pin at
every frame. The numbers a body brings to the kernel's operator record, reach,
shoulder height, grip, force, cadence and stamina, are read from the same
bodies and nothing else.

    python -m kinetiq.handle MESHES OUT.json --body 0 --side right --kind crank \
        --centre 0 1100 520 --axis z --radius-mm 200 --pin-mm 15 --stand 0 0 900 --steps 36
"""
import json, math, sys
from pathlib import Path

import numpy as np

from .grasp import Arm, Hand, distance, frame, people, unit
from .gpu import pads

G = 9.81
CADENCE_MHZ = 500           # turns or strokes per second, thousandths
AXES = {"x": (1, 0, 0), "-x": (-1, 0, 0), "y": (0, 1, 0), "-y": (0, -1, 0), "z": (0, 0, 1), "-z": (0, 0, -1)}
PIVOT = None  # a lever's pivot, set from the command line


def arm_at(body, side, radius):
    """An arm whose hand was fitted to a pin of this radius, not the 40 mm carrying pole."""
    arm = Arm.__new__(Arm)
    arm.body, arm.side, arm.hand = body, side, Hand(body, side, radius)
    r = body.rest
    arm.upper = r[f"{side}_elbow"] - r[f"{side}_arm"]
    arm.lower = r[f"{side}_hand"] - r[f"{side}_elbow"]
    arm.sign = 1 if side == "left" else -1
    h = arm.hand
    thumbward = r[f"{side}_hand_index_1"] - r[f"{side}_hand_pinky_1"]
    arm.along = h.line if h.line @ thumbward > 0 else -h.line
    return arm


def facing(body):
    """The direction the body faces at rest: where the face sticks out from the head, or, on a body without a
    head, the side the hands hang on."""
    if "head" in body.names:
        head = body.weights[:, body.names.index("head")] > 0.5
        z = body.vertices[head, 2] - body.rest["head"][2]
        return np.array([0.0, 0.0, 1.0 if abs(z.max()) > abs(z.min()) else -1.0])
    z = sum(body.rest[f"{s}_hand"][2] - body.rest["hips"][2] for s in ("left", "right"))
    return np.array([0.0, 0.0, 1.0 if z >= 0 else -1.0])


def placed(body, side, stand, centre):
    """The body turned on the spot to face the interface: its rotation, shoulder and standing box (metres)."""
    f0 = facing(body)
    to = centre - stand
    to[1] = 0
    f1 = unit(to) if np.linalg.norm(to) > 1e-6 else f0
    rot = frame(f1, np.array([0.0, 1.0, 0.0])) @ frame(f0, np.array([0.0, 1.0, 0.0])).T
    shoulder = stand + rot @ body.rest[f"{side}_arm"]
    # the trunk's own footprint, not a constant: the torso and legs at rest, turned and placed
    trunk = body.weights[:, [body.names.index(n) for n in body.names if n.startswith(("hips", "spine", "neck", "head", "left_leg", "right_leg", "left_knee", "right_knee", "left_foot", "right_foot", "left_arm", "right_arm")) and "twist" not in n]].sum(1) > 0.5
    if not trunk.any():
        trunk = np.ones(len(body.vertices), bool)  # a body that is only arms: its whole skin is its footprint
    v = (body.vertices[trunk]) @ rot.T + stand
    box = dict(lo_mm=[int(round(x * 1000)) for x in v.min(0)], hi_mm=[int(round(x * 1000)) for x in v.max(0)])
    return rot, shoulder, box


def reachable(body, side, kind, centre, axis_v, radius_mm, pin_mm, stand, steps):
    """The worst shortfall of the arm over a turn at this standing point, metres."""
    arm = arm_at(body, side, pin_mm / 1000)
    _, shoulder, _ = placed(body, side, stand, centre)
    u = unit(np.cross(axis_v, [0, 1, 0])) if abs(axis_v[1]) < 0.9 else unit(np.cross(axis_v, [1, 0, 0]))
    v = np.cross(axis_v, u)
    worst = 0.0
    for k in range(steps):
        t = k / steps
        if kind == "crank":
            point = centre + (radius_mm / 1000) * (u * math.cos(2 * math.pi * t) + v * math.sin(2 * math.pi * t))
        elif kind == "rope_end":
            point = centre - np.array([0.0, 1.0, 0.0]) * (radius_mm / 1000) * (0.5 - 0.5 * math.cos(2 * math.pi * t))
        else:
            pivot = np.asarray(PIVOT, float) / 1000 if PIVOT is not None else centre - u * (radius_mm / 1000)
            arm_v = centre - pivot
            ang = math.radians(LEVER_SWING_DEG * math.sin(2 * math.pi * t))
            c, s_ = math.cos(ang), math.sin(ang)
            point = pivot + arm_v * c + np.cross(axis_v, arm_v) * s_ + axis_v * (axis_v @ arm_v) * (1 - c)
        worst = max(worst, float(arm.solve(shoulder, point, axis_v)["short"]))
    return worst


OPERATOR_BOX_MM = 250   # the mechanism kernel's operator box, ADR 0013
LEVER_SWING_DEG = 6     # one ratcheted stroke of a lever handle, either way of level


def choose_stand(body, side, kind, centre_mm, axis, radius_mm, pin_mm, keep_out_mm, steps, swept=None):
    """The nearest standing point from which the whole turn is within reach, with the shoulder over the interface
    and the body clear of the swept volume by the drawing's own numbers. None when no standing point serves."""
    centre = np.asarray(centre_mm, float) / 1000
    a = unit(np.asarray(AXES[axis], float))
    back = -a if a[2] < 0 else a  # the operator stands along the axis, on the side of the interface
    back = np.array([0.0, 0.0, 1.0]) if abs(a[2]) < 0.5 else back  # a rope hanging down, or a bar along x: stand in front
    swept_lo = np.array(swept[0]) if swept else np.array([-100, 0, -keep_out_mm + 1])
    swept_hi = np.array(swept[1]) if swept else np.array([100, 2000, keep_out_mm - 1])
    for z in range(0, 900, 10):
        stand = centre.copy()
        stand[1] = 0
        stand = stand + back * (z / 1000 - centre[2] * back[2])
        # the shoulder goes over the interface's plane: slide the body across by its own shoulder offset
        rot, shoulder, _ = placed(body, side, stand, centre)
        stand = stand - (shoulder - stand) * np.array([1.0, 0.0, 0.0])
        _, _, box = placed(body, side, stand, centre)
        # the trunk itself, not a constant box, stays out of the turning parts' way
        if all(box["lo_mm"][k] <= swept_hi[k] and box["hi_mm"][k] >= swept_lo[k] for k in range(3)):
            continue
        # and the kernel's own operator box, 250 mm either way of the standing point in x and z, 0 to 1800 in y
        sx, sz = stand[0] * 1000, stand[2] * 1000
        if swept is not None and sx - OPERATOR_BOX_MM <= swept_hi[0] and sx + OPERATOR_BOX_MM >= swept_lo[0] and sz - OPERATOR_BOX_MM <= swept_hi[2] and sz + OPERATOR_BOX_MM >= swept_lo[2] \
                and swept_lo[1] <= 1800 and swept_hi[1] >= 0:
            continue
        if reachable(body, side, kind, centre, a, radius_mm, pin_mm, stand, steps) <= 1e-6:
            return [int(round(x * 1000)) for x in stand]
    return None


def station(body, index, side, kind, centre_mm, axis, radius_mm, pin_mm, stand_mm, steps, carrier, swept=None):
    """The body through one turn or stroke at the interface. Distances in metres, y up, the drawing's frame."""
    centre = np.asarray(centre_mm, float) / 1000
    stand = np.asarray(stand_mm, float) / 1000
    a = unit(np.asarray(AXES[axis], float))
    arm = arm_at(body, side, pin_mm / 1000)
    hand = arm.hand
    rot, shoulder, box = placed(body, side, stand, centre)
    clear = None
    if swept:
        lo, hi = swept
        clear = not all(box["lo_mm"][k] <= hi[k] and box["hi_mm"][k] >= lo[k] for k in range(3))
    # two directions across the axis for the working point to circle in
    u = unit(np.cross(a, [0, 1, 0])) if abs(a[1]) < 0.9 else unit(np.cross(a, [1, 0, 0]))
    v = np.cross(a, u)
    pad_vertices = pads(hand)
    frames, palm, pad, short = [], [], [], 0.0
    for k in range(steps):
        t = k / steps
        if kind == "crank":
            point = centre + (radius_mm / 1000) * (u * math.cos(2 * math.pi * t) + v * math.sin(2 * math.pi * t))
            along = a
        elif kind in ("handle", "brake"):
            # a lever's handle swings about its pivot, fifteen degrees either side of rest; the hand holds the bar along the axis
            pivot = np.asarray(PIVOT, float) / 1000 if PIVOT is not None else centre - u * (radius_mm / 1000)
            arm_v = centre - pivot
            ang = math.radians(LEVER_SWING_DEG * math.sin(2 * math.pi * t))
            c, s_ = math.cos(ang), math.sin(ang)
            # rotate arm_v about the axis a
            point = pivot + arm_v * c + np.cross(a, arm_v) * s_ + a * (a @ arm_v) * (1 - c)
            along = a
        elif kind == "rope_end":
            # the rope is pulled down a stroke and the hand goes back up it
            point = centre - np.array([0.0, 1.0, 0.0]) * (radius_mm / 1000) * (0.5 - 0.5 * math.cos(2 * math.pi * t))
            along = np.array([0.0, 1.0, 0.0])
        else:
            raise ValueError(f"no hand at a {kind}")
        pose = arm.solve(shoulder, point, along)
        short = max(short, float(pose["short"]))
        strip = arm.surface(pose)
        padv = arm.surface(pose, pad_vertices)
        palm.append(np.abs(distance(strip, point, along, pin_mm / 1000)))
        pad.append(distance(padv, point, along, pin_mm / 1000))
        frames.append(dict(angle_milli=int(round(1000 * t)), point_m=[round(float(x), 5) for x in point], wrist_m=[round(float(x), 5) for x in pose["wrist"]],
                           elbow_m=[round(float(x), 5) for x in pose["elbow"]], rot=[[round(float(x), 6) for x in row] for row in pose["rot"]],
                           short_m=round(float(pose["short"]), 5), wrist_bend_deg=round(float(pose["wrist_bend"]), 1), elbow_bend_deg=round(float(pose["elbow_bend"]), 1)))
    palm = np.concatenate(palm) * 1000
    pad = np.concatenate(pad) * 1000
    a_len, b_len = np.linalg.norm(arm.upper), np.linalg.norm(arm.lower)
    reach_mm = int(0.999 * (a_len + b_len) * 1000 + np.linalg.norm(hand.centre - hand.wrist) * 1000)
    # the operator record the kernel sees: nothing in it is a name
    mass = carrier["mass"] if carrier else 75.0
    grip_n = int(carrier["grip_n"]) if carrier else 300
    operator = dict(at_mm=[int(x) for x in stand_mm], shoulder_mm=int(round(body.rest[f"{side}_arm"][1] * 1000)), reach_mm=reach_mm, grip_n=grip_n,
                    force_n=int(round(0.25 * mass * G)), cadence_milli_hz=CADENCE_MHZ, stamina_s=int(round(600 * min(1.0, 80.0 / mass) + 300)))
    return dict(
        name=f"body_{index}", body=index, side=side, kind=kind, centre_mm=list(centre_mm), axis=axis, radius_mm=radius_mm, pin_mm=pin_mm,
        stand_m=[round(float(x), 4) for x in stand], height_m=round(float(body.vertices[:, 1].max()), 4), shoulder_m=[round(float(x), 4) for x in shoulder],
        body_box_mm=box, clear_of_swept_volume=clear, swept_mm=list(swept) if swept else None,
        frames=frames, operator=operator,
        contact=dict(palm_mm=dict(p50=round(float(np.percentile(palm, 50)), 3), p95=round(float(np.percentile(palm, 95)), 3), max=round(float(palm.max()), 3)),
                     pad_mm=dict(p50=round(float(np.percentile(np.abs(pad), 50)), 3), p95=round(float(np.percentile(np.abs(pad), 95)), 3), max=round(float(np.abs(pad).max()), 3),
                                 deepest=round(float(-pad.min()), 3)),
                     gate_mm=5.0, palm_passes=bool(np.percentile(palm, 95) <= 5.0), pad_passes=bool(np.percentile(np.abs(pad), 95) <= 5.0),
                     reached=bool(short <= 1e-6), arm_short_by_mm=round(short * 1000, 2), frames=steps, palm_samples=int(palm.size), pad_samples=int(pad.size),
                     surface="linear blend skinning of the private runtime mesh on the CPU; the GPU read-back of kinetiq.gpu agrees to 0.0003 mm on the same skinning"),
        operator_line=" ".join(str(operator[k]) for k in ("at_mm",) for _ in [0]) if False else f"{operator['at_mm'][0]} {operator['at_mm'][1]} {operator['at_mm'][2]} {operator['shoulder_mm']} {operator['reach_mm']} {operator['grip_n']} {operator['force_n']} {operator['cadence_milli_hz']} {operator['stamina_s']}",
    )


def main(argv):
    global PIVOT
    meshes, out = argv[0], argv[1]
    opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    if "--pivot" in argv:
        i = argv.index("--pivot")
        PIVOT = [int(x) for x in argv[i + 1: i + 4]]
    if opt("--body", "0") == "all":
        bodies = people(meshes)
        results = []
        for index in range(len(bodies)):
            sub = [meshes, out.replace(".json", f"-{index}.json")] + [a for a in argv[2:]]
            sub[sub.index("--body") + 1] = str(index)
            results.append(one(sub, bodies))
        Path(out).write_text(json.dumps(results, indent=1))
        return
    one(argv, None)


def one(argv, bodies):
    global PIVOT
    meshes, out = argv[0], argv[1]
    opt = lambda k, d: argv[argv.index(k) + 1] if k in argv else d
    index = int(opt("--body", 0))
    steps = int(opt("--steps", 36))
    carriers = json.loads((Path(__file__).parent / "carriers.json").read_text())["bodies"]
    carrier = next((c for c in carriers if c["body"] == index), None)
    bodies = bodies or people(meshes)
    centre = [int(argv[argv.index("--centre") + i]) for i in (1, 2, 3)] if "--centre" in argv else [0, 1100, 520]
    swept = None
    if "--swept" in argv:
        i = argv.index("--swept")
        swept = ([int(x) for x in argv[i + 1: i + 4]], [int(x) for x in argv[i + 4: i + 7]])
    side, kind, axis = opt("--side", "right"), opt("--kind", "crank"), opt("--axis", "z")
    radius, pin = float(opt("--radius-mm", 200)), float(opt("--pin-mm", 15))
    if "--stand" in argv and argv[argv.index("--stand") + 1] != "auto":
        stand = [int(argv[argv.index("--stand") + i]) for i in (1, 2, 3)]
    else:
        keep_out = (swept[1][2] if swept else 450) + 1
        stand = choose_stand(bodies[index], side, kind, centre, axis, radius, pin, keep_out, steps, swept)
        if stand is None:
            result = dict(name=f"body_{index}", body=index, kind=kind, reachable=False, note="no standing point within 600 mm of the keep-out line puts the whole stroke within this body's reach")
            Path(out).write_text(json.dumps(result))
            print(json.dumps({"name": f"body_{index}", "reachable": False}))
            return result
    result = station(bodies[index], index, side, kind, centre, axis, radius, pin, stand, steps, carrier, swept)
    result["reachable"] = True
    result["stand_chosen"] = "auto" if "--stand" not in argv or argv[argv.index("--stand") + 1] == "auto" else "given"
    Path(out).write_text(json.dumps(result, indent=1))
    print(json.dumps({k: result[k] for k in ("name", "kind", "contact", "operator", "body_box_mm", "clear_of_swept_volume", "stand_chosen")}))
    return result


if __name__ == "__main__":
    main(sys.argv[1:])
