"""Contract tests run offline, including from an installed wheel."""

import io
import json
import sys
from types import SimpleNamespace

import numpy as np
import pytest

import kinetiq as k
from kinetiq import cli, protocol


def triangle():
    return k.Mesh(np.eye(3), np.array([[0, 1, 2]]))


def test_capabilities():
    report = k.capabilities()
    assert report["schema"] == "kinetiq.capabilities/1"
    assert "body" not in report["shape"]["v3"]
    assert report["recipe"]["properties"]["schema"]["const"] == "kinetiq.shape/1"
    report["outputs"].clear()
    assert "obj" in k.capabilities()["outputs"]


@pytest.mark.parametrize("options", [
    {"variant": "body", "major": 3}, {"major": True}, {"source": "ftp"},
    {"variant": "world"}, {"backend": "os"}, {"major": 4.0},
])
def test_unsupported_model(options):
    with pytest.raises(ValueError):
        k.ShapeConfig(**options)


def test_loader_routes_to_research_class(monkeypatch, tmp_path):
    from gnm.shape import gnm_numpy as g
    monkeypatch.setattr(g.GNM, "from_remote", lambda **kw: kw)
    result = k.load_shape(k.ShapeConfig("body", source="kaggle", cache_dir=tmp_path))
    assert result == dict(version=g.GNMMajorVersion.V4, variant=g.GNMVariant.BODY,
                          source=g.GNMRemoteSource.KAGGLE, cache_dir=tmp_path)


def test_error_keeps_cause(monkeypatch):
    from gnm.shape import gnm_numpy as g

    def broken(**_):
        raise OSError("offline")

    monkeypatch.setattr(g.GNM, "from_remote", broken)
    with pytest.raises(k.ModelError, match="GNM_CACHE_DIR") as exc:
        k.load_shape()
    assert isinstance(exc.value.__cause__, OSError)


@pytest.mark.parametrize("bad", [
    {"schema": "unknown"}, {"output": "thing"}, {"variant": "other"},
    {"identity": {"a": True}}, {"identity": {"a": -4}}, {"expression": None},
    {"identity": {"a": float("nan")}}, {"identity": {"a": "1"}},
    {"expression": {"../../": .1}}, {"expression": {str(i): 1 for i in range(33)}},
])
def test_untrusted_recipe(monkeypatch, bad):
    monkeypatch.setattr(protocol, "load_shape", lambda _: pytest.fail("unexpected load"))
    with pytest.raises(ValueError):
        k.execute(dict({"schema": "kinetiq.shape/1", "variant": "head"}, **bad))


def test_recipe_maps_names(monkeypatch):
    model = SimpleNamespace(identity_names=["x", "y"], expression_names=["z"])
    monkeypatch.setattr(protocol, "load_shape", lambda _: model)
    monkeypatch.setattr(protocol, "generate", lambda m, **kw: kw)
    recipe = {"schema": "kinetiq.shape/1", "variant": "head", "identity": {"y": 1}}
    np.testing.assert_equal(k.execute(recipe)["identity"], [0, 1])
    recipe["identity"]["unknown"] = 0
    with pytest.raises(ValueError, match="Unknown identity"):
        k.execute(recipe)


def test_geometry_validation():
    with pytest.raises(ValueError):
        k.Mesh(np.eye(3), np.array([[-1, 1, 2]]))
    with pytest.raises(ValueError):
        k.Mesh(np.eye(3) * np.nan, np.array([[0, 1, 2]]))
    with pytest.raises(TypeError):
        k.generate(None)


@pytest.mark.parametrize("extension", ["obj", "glb", "npz"])
def test_export(tmp_path, extension):
    m = triangle()
    path = tmp_path / ("example." + extension)
    m.save(path)
    with pytest.raises(FileExistsError):
        m.save(path)
    if extension == "npz":
        with np.load(path, allow_pickle=False) as data:
            np.testing.assert_equal(data["faces"], m.faces)
    else:
        import trimesh
        result = trimesh.load(path, force="mesh", process=False)
        np.testing.assert_allclose(result.vertices, m.vertices)


def test_preview(tmp_path):
    path = tmp_path / "local.html"
    m = triangle()
    k.preview(m, path, alternate=m)
    html = path.read_text(encoding="utf-8")
    assert "KinetiqStudio" in html and "https:" not in html
    with pytest.raises(FileExistsError):
        k.preview(m, path)
    with pytest.raises(ValueError, match="topology"):
        k.preview(m, tmp_path / "bad.html", alternate=k.Mesh(m.vertices, m.faces[:, ::-1]))


def test_portrait_rejected_before_loading():
    with pytest.raises(ValueError):
        k.PerceptionConfig("other")
    with pytest.raises(ValueError, match="RGB"):
        k.Perception().reconstruct(np.eye(3))


def test_cli(monkeypatch, capsys):
    assert cli.main(["capabilities"]) == 0
    assert json.loads(capsys.readouterr().out) == k.capabilities()
    monkeypatch.setattr(sys, "stdin", io.StringIO('{"schema": "unknown"}'))
    assert cli.main(["run"]) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert json.loads(captured.err)["error"] == "ValueError"


def test_camera_preview_preserves_source_vertices():
    import base64
    from kinetiq.studio import _pack

    original = triangle()
    camera = k.Mesh(original.vertices.copy(), original.faces, "camera")

    def unpack(mesh):
        return np.frombuffer(base64.b64decode(json.loads(_pack(mesh))["xyz"]),
                             dtype="<i2").reshape(-1, 3)

    np.testing.assert_equal(unpack(camera), unpack(original) * [1, -1, -1])
    np.testing.assert_equal(camera.vertices, original.vertices)
    with pytest.raises(ValueError, match="coordinate frames"):
        _pack(camera, original)
