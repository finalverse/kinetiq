"""Independent two-segment geometry checks on an analytic fixture."""

import math
import numpy as np
import pytest
from kinetiq.reach_posture import joint, rest


def test_bend_preserves_physical_lengths():
    a = np.zeros(3)
    target = np.array([0.35, 0.24, -0.12])
    elbow = joint(a, target, 0.33, 0.26, np.array([0.0, -1.0, 0.0]))
    assert math.dist(a, elbow) == pytest.approx(0.33)
    assert math.dist(target, elbow) == pytest.approx(0.26)
    assert elbow[1] < 0
    with pytest.raises(ValueError):
        joint(a, target * 5, 0.33, 0.26, np.ones(3))
    with pytest.raises(ValueError):
        joint(a, target, 0.33, 0.26, target)
    with pytest.raises(ValueError):
        rest(bytes(24))
