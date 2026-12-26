"""Offline checks of the sparse v4 parameter contract."""
from types import SimpleNamespace as NS

import numpy as np
import pytest
import kinetiq as k
from kinetiq import human


def model():
    return NS(variant=NS(value="openxr_head"), version=NS(value="4.0"),
              identity_names=["x", "y"], expression_names=["jaw_drop"], joint_names=["head"])


BASE = dict(schema="kinetiq.human/1", variant="openxr_head", identity={"x": 1})


@pytest.mark.parametrize("bad", [
    {"mix": 1}, {"target": {}}, {"identity": {"x": True}}, {"pose": {"head": [0, 2, 0]}},
    {"pose": {"neck": [0, 0, 0]}}, {"expression": {"jaw_drop": -1}},
    {"expression": {"jaw_drop": float("nan")}}, {"identity": {"x": 4}}, {"extra": []},
    {"mix": 0, "target": {"unknown": 1}}, {"variant": "body"},
])
def test_invalid(bad):
    with pytest.raises(ValueError):
        k.coefficients(model(), {**BASE, **bad})


def test_parameters_and_track(monkeypatch):
    a = dict(BASE, mix=.25, target={"y": 1})
    b = dict(a, pose={"head": [0, 1, 0]}, expression={"jaw_drop": .5})
    monkeypatch.setattr(human, "generate", lambda _, **params: params)
    track = list(k.performance(model(), a, b, frames=3))
    for frame in track:
        np.testing.assert_array_equal(frame["identity"], [.75, .25])
    np.testing.assert_array_equal(track[1]["rotations"], [[0, .5, 0]])
    assert [t["expression"][0] for t in track] == [0, .25, .5]
    with pytest.raises(ValueError):
        list(k.performance(model(), BASE, b))
    with pytest.raises(ValueError):
        list(k.performance(model(), a, b, frames=121))


def test_quality():
    mesh = k.Mesh(np.eye(3), np.array([[0, 1, 2]]))
    result = k.quality(mesh, k.Mesh(mesh.vertices + [0, 1, 0], mesh.faces))
    assert result["rms_m"] == 1 and result["surface_m2"] == pytest.approx(np.sqrt(3)/2)
    with pytest.raises(ValueError):
        k.quality(mesh, k.Mesh(mesh.vertices, mesh.faces, "camera"))
