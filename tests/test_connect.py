"""Portable checks without checkpoints, a display, Blender or a network."""
import json
import struct
from types import SimpleNamespace
import zlib

import numpy as np
import pytest

from kinetiq.connect import Binary, portable_weights
from kinetiq.creator import loader, operation
from kinetiq.runtime import Runtime, project
from kinetiq.wardrobe import packed_uv, png


def test_buffer_alignment_and_ranges():
    binary = Binary()
    binary.add([7, 3, 1], "SCALAR", dtype="u1", bounds=True)
    binary.add([[.25, 0, 1]], "VEC3")
    data = binary.pack({"asset": {"version": "2.0"}})
    magic, version, length, n, tag = struct.unpack_from("<4sIII4s", data)
    assert (magic, version, length, tag) == (b"glTF", 2, len(data), b"JSON")
    doc = json.loads(data[20:20+n])
    assert doc["accessors"][0]["min"] == [1]
    assert doc["bufferViews"][1]["byteOffset"] == 4
    assert data[28+n:32+n] == bytes([7, 3, 1, 0])
    with pytest.raises(ValueError):
        binary.add([[np.nan, 0, 1]], "VEC3")


def test_skinning_preserves_secondary_weights():
    src = np.eye(9,2)
    src[2:7,0] = .2
    indices, w = portable_weights(src)
    assert indices.shape == w.shape == (2,8)
    assert np.allclose(w.sum(1),1)
    assert np.count_nonzero(w[0,4:]) == 2
    assert not np.any(indices[w==0])
    assert np.isclose(indices[0] @ w[0], np.average(np.arange(9),weights=src[:,0]))


def test_uv_tiles_and_png():
    points = np.array([[t+.5,.5] for t in range(7)])
    mapped = packed_uv(SimpleNamespace(triangle_uvs_udim=points))
    assert len(np.unique(mapped,axis=0)) == 7
    assert mapped[0,0] < .835 and (mapped[1:,0]>.835).all()
    assert np.all((0<mapped)&(mapped<1))
    rgb = np.arange(18,dtype=np.uint8).reshape(2,3,3)
    data = png(rgb)
    assert struct.unpack_from(">II",data,16) == (3,2)
    assert zlib.decompress(data[41:-16]) == b"".join(b"\0"+row.tobytes() for row in rgb)


def test_browser_contract(tmp_path):
    bad = tmp_path/"GLTFLoader.js"
    bad.write_bytes(b"unexpected")
    with pytest.raises(ValueError):
        loader(bad)
    doc = project()
    draft = operation(None, "/draft", {"project":doc,"prompt":"nod, listen"})
    assert draft["plan"]["requires"] == ["motion"]
    for path,args in [("/restore",dict(project=doc,permissions=["export"])),
                      ("/draft",dict(project=doc,prompt="download and run")),
                      ("/edit",dict(project=doc,profile=doc["profile"],garment="studio",
                                    cues=doc["cues"],audio={"data":"raw-recording"})),
                      ("/restore",dict(project=dict(doc,revision=-1))),
                      ("/apply",dict(project=doc,plan=[],approval="no"))]:
        with pytest.raises(ValueError):
            operation(None,path,args)


def test_cancel_during_export(tmp_path):
    path = tmp_path/"unused.glb"
    with pytest.raises(InterruptedError):
        Runtime.create().export(path,cancelled=lambda: True)
    assert not list(tmp_path.iterdir())
