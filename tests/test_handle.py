"""KINETIQ 14, a body at an interface: standing, facing, reaching, on the synthetic adult of test_shared."""
import numpy as np
import pytest

from kinetiq.gpu import matrices, pack, pads
from kinetiq.grasp import Arm
from kinetiq.handle import OPERATOR_BOX_MM, arm_at, choose_stand, facing, placed, reachable
from test_shared import mitten


@pytest.fixture(scope="module")
def body():
    return mitten()


def test_the_body_faces_one_way_and_turns_on_the_spot_to_face_the_interface(body):
    f = facing(body)
    assert abs(f[2]) == 1.0 and f[0] == 0 and f[1] == 0
    stand = np.array([0.0, 0.0, 0.9])
    rot, shoulder, box = placed(body, "right", stand, np.array([0.0, 1.1, 0.0]))
    assert np.allclose(rot @ rot.T, np.eye(3), atol=1e-9), "a rotation, nothing else"
    assert shoulder[1] == pytest.approx(body.rest["right_arm"][1])
    # the synthetic adult is only arms: its footprint is its whole skin, turned and placed
    lo, hi = np.array(box["lo_mm"]) / 1000, np.array(box["hi_mm"]) / 1000
    assert (hi > lo).all() and lo[1] >= body.vertices[:, 1].min() - 1e-3 and hi[1] <= body.vertices[:, 1].max() + 1e-3
    assert lo[2] <= 0.9 + 0.05 and hi[2] >= 0.9 - 0.05, "placed at the standing point"


def test_an_arm_fitted_to_a_pin_keeps_the_bodys_own_lengths(body):
    arm = arm_at(body, "right", 0.015)
    real = Arm(body, "right")
    assert np.allclose(arm.upper, real.upper) and np.allclose(arm.lower, real.lower)
    assert arm.hand.radius == 0.015


def test_reach_is_worst_over_the_whole_turn(body):
    shoulder_y = body.rest["right_arm"][1]
    near = np.array([0.0, shoulder_y - 0.2, 0.0])
    axis = np.array([0.0, 0.0, 1.0])
    stand = np.array([0.0, 0.0, 0.5])
    close = reachable(body, "right", "crank", near, axis, 150, 15, stand, 12)
    far = reachable(body, "right", "crank", near, axis, 150, 15, np.array([0.0, 0.0, 2.5]), 12)
    assert close < far, "a standing point two and a half metres back leaves more of the turn out of reach"
    assert far > 0.5
    # a larger crank is harder to follow from the same place
    assert reachable(body, "right", "crank", near, axis, 600, 15, stand, 12) >= close


def test_a_standing_point_is_chosen_or_none_is(body):
    shoulder_y = body.rest["right_arm"][1] * 1000
    centre = [0, shoulder_y - 350, 0]
    # a swept volume far from the crank: the nearest standing point that reaches the whole turn
    far_away = ([5000, 0, 5000], [5100, 2000, 5100])
    stand = choose_stand(body, "right", "crank", centre, "z", 50, 15, OPERATOR_BOX_MM, 12, swept=far_away)
    assert stand is not None and stand[1] == 0 and stand[2] >= 0
    assert reachable(body, "right", "crank", np.array(centre) / 1000, np.array([0.0, 0.0, 1.0]), 50, 15, np.array(stand) / 1000, 12) <= 1e-6
    assert choose_stand(body, "right", "crank", [0, 5000, 0], "z", 50, 15, OPERATOR_BOX_MM, 12, swept=far_away) is None, "five metres up is out of every reach"
    # the body may not stand inside the swept volume the drawing declares, by its own skin and by the kernel's box
    around = ([-2000, 0, -2000], [2000, 2000, 2000])
    assert choose_stand(body, "right", "crank", centre, "z", 50, 15, OPERATOR_BOX_MM, 12, swept=around) is None
    # this body is only arms, so its whole skin is its footprint, and the default keep-out around the crank has no room for it
    assert choose_stand(body, "right", "crank", centre, "z", 50, 15, OPERATOR_BOX_MM, 12) is None


def test_finger_pads_and_the_gpu_packing_are_the_bodys_own(body):
    arm = arm_at(body, "right", 0.015)
    p = pads(arm.hand)
    assert len(p) > 0 and len(set(p.tolist())) == len(p)
    assert all(body.weights[i, [body.names.index(n) for n in body.names if n.startswith("right_hand_")]].sum() > 0.6 for i in p)
    pose = arm.solve(body.rest["right_arm"], np.array([0.3, body.rest["right_arm"][1] - 0.3, 0.2]), np.array([0.0, 0.0, 1.0]))
    mats = matrices(arm, pose)
    assert mats.shape == (len(arm.hand.joints), 3, 4)
    blob = pack(body, p, arm.hand.joints, mats)
    n, palette, k = np.frombuffer(blob[:12], dtype=np.uint32)
    assert (n, palette, k) == (len(p), len(arm.hand.joints), 8)
    assert len(blob) == 12 + n * 12 + n * k * 4 + n * k * 4 + mats.size * 4
