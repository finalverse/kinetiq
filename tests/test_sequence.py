import numpy as np
import pytest

from kinetiq.sequence import catalog, check_splits, diagnostics, fixture, within_budget


def test_rights_and_splits():
    manifest = catalog()
    check_splits(manifest)
    for bad in (dict(split="evaluation"), dict(grants=["train"]), dict(synthetic=False),
                dict(license=None), dict(subject="new", split="evaluation")):
        with pytest.raises(ValueError):
            check_splits(manifest + [manifest[0] | bad])
    with pytest.raises(ValueError):
        fixture("../portrait.jpg")


def test_robust_target_and_frame_guard():
    shared, report = diagnostics([[1, 1], [3, 1], [1, 100]])
    assert shared.tolist() == [1, 1]
    assert report["second_rms"] > 0
    for points in ([], [[1], [2]], [[0], [1], [np.nan]]):
        with pytest.raises(ValueError):
            diagnostics(points)
    base = np.ones((5, 2))
    candidate = base * .5
    assert within_budget(candidate, base)
    candidate[0, 1] = 2.6
    assert not within_budget(candidate, base)
