from collections import Counter

import numpy as np
import pytest

from kinetiq.grasp import SIDES, Arm, Body, distance
from kinetiq.shared import CONDITIONS, DEVELOPMENT, FRAME, Pair, bodies, capacity, study, stride, summary, task, trial


def mitten():
    """A small skinned adult made of boxes: two arms with jointed fingers and a torso."""
    rest, parents = {"hips": (0, 1.0, 0)}, {}

    def joint(name, parent, at):
        rest[name], parents[name] = at, parent

    boxes = []
    for side, sign in (("left", 1), ("right", -1)):
        joint(f"{side}_arm", "hips", (0.18 * sign, 1.35, 0))
        joint(f"{side}_elbow", f"{side}_arm", (0.36 * sign, 1.17, 0))
        joint(f"{side}_hand", f"{side}_elbow", (0.54 * sign, 0.99, 0.02))
        d = np.array([sign, -1, 0]) / np.sqrt(2)
        palm = np.array([-sign, -1, 0]) / np.sqrt(2)
        for k, f in enumerate(("index", "middle", "ring", "pinky")):
            base = np.array(rest[f"{side}_hand"]) + d * 0.09 + [0, 0, 0.033 - 0.022 * k]
            up = f"{side}_hand"
            for j in range(4):
                joint(f"{side}_hand_{f}_{j + 1}", up, tuple(base + d * 0.03 * j))
                up = f"{side}_hand_{f}_{j + 1}"
                if j < 3:
                    boxes.append((up, base + d * 0.03 * j, base + d * 0.03 * (j + 1), palm, 0.01, 0.0105))
            boxes.append((f"{side}_hand", base - d * 0.08, base, palm, 0.011, 0.0115))
        for j in range(4):
            joint(f"{side}_hand_thumb_{j + 1}", f"{side}_hand" if j == 0 else f"{side}_hand_thumb_{j}", tuple(np.array(rest[f"{side}_hand"]) + [0, -0.02 * j, 0.05 + 0.02 * j] + palm * 0.01 * (j + 1)))
        a = np.array(rest[f"{side}_hand_thumb_2"])
        boxes.append((f"{side}_hand_thumb_2", a, np.array(rest[f"{side}_hand_thumb_4"]), palm, 0.009, 0.009))
    names = list(rest)
    v, f, w = [], [], []
    for owner, a, b, up, thick, half in boxes:
        a, b = np.asarray(a, float), np.asarray(b, float)
        along = (b - a) / np.linalg.norm(b - a)
        up = up - along * (up @ along)
        up = up / np.linalg.norm(up)
        wide = np.cross(along, up)
        n, m = 7, 5
        for face in (1, -1):
            start = len(v)
            for i in range(n):
                for j in range(m):
                    v.append(a + (b - a) * i / (n - 1) + up * thick * face + wide * half * (2 * j / (m - 1) - 1))
                    w.append(names.index(owner))
            for i in range(n - 1):
                for j in range(m - 1):
                    q = start + i * m + j
                    quad = [(q, q + 1, q + m), (q + 1, q + m + 1, q + m)]
                    f += quad if face * (np.cross(b - a, wide) @ up) < 0 else [t[::-1] for t in quad]
    return Body(v, f, np.array(w)[:, None], np.ones((len(v), 1)), names, parents, rest)


@pytest.fixture(scope="module")
def body():
    return mitten()


def test_the_skin_meets_the_pole(body):
    for side in SIDES:
        arm = Arm(body, side)
        assert len(arm.hand.strip) > 20
        drop = arm.hang(0.1)
        shoulder = body.rest[f"{side}_arm"]
        for tilt in (-0.05, 0.0, 0.05):
            pole = shoulder + [arm.sign * 0.1, 0.04 - drop, 0.02]
            line = [0, tilt, 1]
            near = arm.solve(shoulder, pole, line)
            assert near["short"] < 1e-9
            gap = np.abs(distance(arm.surface(near), pole, np.array(line)))
            # The boxes are flat, so a round pole cannot touch all of the strip.
            assert np.median(gap) < 0.004
            assert np.allclose(np.sort(gap), np.sort(np.abs(arm.hand.residual)), atol=1e-9)
        # A pole out of reach is not quietly pulled into the hand.
        far = arm.solve(shoulder, shoulder + [0, -drop - 0.05, 0.02], [0, 0, 1])
        assert far["short"] > 0.03
        assert np.median(distance(arm.surface(far), shoulder + [0, -drop - 0.05, 0.02], [0, 0, 1])) > 0.02


def test_another_body_has_other_bones(body):
    other = body.reshaped({"left_elbow": 1.1, "left_hand": 0.9})
    assert other.span("left_arm", "left_elbow") == pytest.approx(1.1 * body.span("left_arm", "left_elbow"))
    assert other.span("left_elbow", "left_hand") == pytest.approx(0.9 * body.span("left_elbow", "left_hand"))
    assert other.span("right_arm", "right_elbow") == pytest.approx(body.span("right_arm", "right_elbow"))
    # The hand moves with its wrist and keeps its own size.
    assert other.span("left_hand", "left_hand_index_4") == pytest.approx(body.span("left_hand", "left_hand_index_4"))


@pytest.fixture(scope="module")
def development():
    return study(DEVELOPMENT)


def test_twelve_bodies():
    rows = bodies()
    assert len(rows) == 12 and Counter(r["home"] for r in rows) == {"landing": 6, "northlight": 6}
    assert all(r["palm_p95_mm"] <= 5 for r in rows)
    assert all(0.4 < stride(r) < 0.75 and 20 < capacity(r) < 50 for r in rows)


def test_conditions_share_everything_that_was_drawn():
    for seed in DEVELOPMENT[:6]:
        for load in (0, 1):
            rows = [trial(seed, load, c) for c in CONDITIONS]
            assert len({(tuple(r["pair"]), r["kilograms"]) for r in rows}) == 1
            assert rows == [trial(seed, load, c) for c in CONDITIONS]
            # Time spent resting and time spent rehearsing is the same time.
            assert rows[1]["answers"] == rows[2]["answers"] == rows[4]["answers"]


def test_rehearsal_changes_steps_and_grip_and_nothing_else():
    t = task(DEVELOPMENT[0], 0)
    a, b = Pair(t), Pair(t)
    gap = abs(a.step[0] - a.step[1])
    a.learn(20)
    assert abs(a.step[0] - a.step[1]) < gap / 4
    a.regrip()
    same = {k for k in vars(a) if k not in ("step", "offset", "shared", "dice") and getattr(a, k) == getattr(b, k)}
    assert same == {"t", "rows", "method", "most", "stubborn", "phase", "reserve", "effort"}


def test_somebody_who_keeps_the_home_method_leaves_the_work_to_the_other():
    t = task(DEVELOPMENT[0], 0)
    p = Pair(t, stubborn=0)
    mine, theirs = p.step
    p.learn(30)
    assert p.step[0] == mine and p.step[1] != theirs


def test_a_refusal_leaves_the_load_on_the_rack(development):
    rows = [r for r in development if r["outcome"] == "refused"]
    assert rows and all(not r["timely"] and r["effort"] == [0, 0] and "yes" != r["answers"][0] or "yes" != r["answers"][1] for r in rows)


def test_nobody_holds_what_a_hand_cannot_hold(development):
    from kinetiq.shared import carry

    t = task(DEVELOPMENT[1], 1)
    p = Pair(t)
    p.reserve = [0.05, 1.0]
    trace = []
    r = carry(p, t.kilograms + FRAME, 5.0, 0.0, 0.0, trace)
    assert r["stops"] >= 1 and r["dropped"] == 0
    assert all(x["unsupported"] == 0 and (x["clear"] is None or x["clear"] > 0) for x in development)


def test_an_open_pot_rings_near_a_walking_step(development):
    """The spill is physics of the surface. A closed load of the same weight cannot spill."""
    rows = [r for r in development if r["load"] == 1]
    assert not any(r["spilled"] for r in rows)


def test_summary_keeps_both_loads_of_a_seed_together():
    s = summary(study(DEVELOPMENT[:4]), 200)
    assert s["trials"] == 40 and set(s["conditions"]) == set(CONDITIONS)
    with pytest.raises(ValueError):
        trial(DEVELOPMENT[0], 0, "encouraged")
    with pytest.raises(ValueError):
        task(True, 0)


def test_a_body_in_millimetres_or_in_a_mirror_is_not_measured():
    good = mitten()
    good.check()

    def altered(scale, faces):
        k = np.asarray(scale, float)
        joints = np.argmax(good.weights, axis=1)[:, None]
        return Body(good.vertices * k, faces, joints, np.ones((len(joints), 1)), good.names, good.parents, {n: v * k for n, v in good.rest.items()})

    for scale, faces, said in ((1000, good.faces, "metres"), (0.01, good.faces, "metres"), ((-1, 1, 1), good.faces[:, ::-1], "mirrored"), (1, good.faces[:, ::-1], "inside out")):
        with pytest.raises(ValueError, match=said):
            altered(scale, faces).check()
