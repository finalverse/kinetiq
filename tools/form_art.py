"""Private, offline Phase 09 authoring checks. No service, signing or world access."""

from __future__ import annotations

import hashlib
import json
import struct
from pathlib import Path

POSES = ((0, 0), (1, 0), (0.5, 0), (0, 0.25), (0, 0.5), (0, 0.75), (0, 1), (0.5, 0.5))
STATIC = {"Upper teeth", "Upper gum"}
LINING = "Lip roll and oral lining"
JAW = {"Lower teeth", "Lower gum", "Tongue"}
REVIEW = (
    "input.png",
    "prompt.txt",
    "sheet.png",
    "references/smile.png",
    "references/closed.png",
    "references/open.png",
    "review.html",
    "points.json",
    "landmarks.html",
)
MAX_BYTES = 64 << 20


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def review_id(folder: Path, *, scan=False):
    """Fingerprint only. Never create or grant approval."""
    root = folder.resolve(strict=True)
    names = REVIEW + (("initial.glb",) if scan else ())
    record = {}
    for name in names:
        path = root / name
        check(
            path.resolve(strict=True) == path
            and path.is_file()
            and 0 < path.stat().st_size <= MAX_BYTES,
            "Invalid review file",
        )
        record[name] = digest(path)
    return hashlib.sha256(json.dumps(["kinetiq.sheet/1", "closed", record]).encode()).hexdigest()


def require_review(folder, *, scan, reviewed_digest):
    check(reviewed_digest == review_id(folder, scan=scan), "Missing or stale sheet/split/marks review")


def controls(smile=0, jawOpen=0, *, Blink=0, Brows=0, Round=0):
    """Identity calibration for the synthetic fixture only. Convex hull of measured extremes."""
    for v in (smile, jawOpen, Blink, Brows, Round):
        check(type(v) in (float, int) and 0 <= v <= 1, "Invalid weight")
    check(smile + jawOpen <= 1, "Outside calibrated joint envelope")
    for name, v in (("Blink", Blink), ("Brows", Brows), ("Round", Round)):
        check(v == 0, f"{name} unavailable on the synthetic head")
    return {"smile": smile, "jawOpen": jawOpen}


def _unique(pairs):
    d = dict(pairs)
    check(len(pairs) == len(d), "Duplicate JSON keys")
    return d


def chunks(path):
    """Read exactly one JSON and one binary chunk, excluding all external resources."""
    check(28 < path.stat().st_size <= MAX_BYTES, "GLB byte limit")
    data = path.read_bytes()
    magic, version, size, n, kind = struct.unpack_from("<4sIII4s", data)
    check(
        (magic, version, size, kind) == (b"glTF", 2, len(data), b"JSON")
        and 0 < n <= min(8 << 20, len(data) - 28)
        and not n % 4,
        "Bad GLB header",
    )
    m, kind = struct.unpack_from("<I4s", data, 20 + n)
    check(kind == b"BIN\0" and m + n + 28 == size and not m % 4, "Bad binary chunk")
    doc = json.loads(data[20 : 20 + n].decode(), object_pairs_hook=_unique)
    json.dumps(doc, allow_nan=False)
    check(
        doc["asset"]["version"] == "2.0"
        and len(doc["buffers"]) == 1
        and 0 < m - 4 < doc["buffers"][0]["byteLength"] <= m,
        "Bad buffer",
    )
    for item in doc["buffers"] + doc.get("images", []):
        check("uri" not in item, "External resources prohibited")
    return doc, data[28 + n :]


def neutral_scan(path):
    """Narrow structural preflight only. Never a trust decision or a general asset loader."""
    doc, _ = chunks(path)
    check(
        not any(doc.get(k) for k in ("skins", "animations", "extensionsRequired"))
        and set(doc.get("extensionsUsed", [])) <= {"KHR_materials_specular"},
        "Neutral core GLB only",
    )
    check(
        len(doc["meshes"]) == 1
        and len(doc["nodes"]) == 1
        and doc["nodes"][0]["mesh"] == 0
        and not {"weights", "skin", "extensions"}.intersection(doc["nodes"][0]),
        "Expected one neutral head",
    )
    mesh = doc["meshes"][0]
    check("weights" not in mesh and len(mesh["primitives"]) == 1, "Unsupported mesh")
    p = mesh["primitives"][0]
    attrs = p["attributes"]
    check(
        "targets" not in p
        and "extensions" not in p
        and p.get("mode", 4) == 4
        and not any(x.startswith(("JOINTS_", "WEIGHTS_")) for x in attrs),
        "Rig or morph not allowed",
    )

    def item(name, index):
        check(type(index) is int and 0 <= index < len(doc[name]), "Bad GLB index")
        return doc[name][index]

    count = item("accessors", attrs["POSITION"])["count"]
    check(
        3 <= count <= 250000
        and count == item("accessors", attrs["TEXCOORD_0"])["count"]
        and item("accessors", p["indices"])["count"] <= 1500000,
        "Geometry or UV budget",
    )
    tex = item("materials", p["material"])["pbrMetallicRoughness"]["baseColorTexture"]
    image = item("images", item("textures", tex["index"])["source"])
    check(image["mimeType"] in ("image/png", "image/jpeg"), "Unsupported texture")
    view = item("bufferViews", image["bufferView"])
    check(
        view["buffer"] == 0
        and view.get("byteOffset", 0) >= 0
        and 0 < view["byteLength"] <= doc["buffers"][0]["byteLength"] - view.get("byteOffset", 0),
        "Bad texture",
    )
    return count


def bindings(doc):
    """Bind by exact object and target name. Never infer corresponding vertex indices."""
    parts = {o["name"]: (i, doc["meshes"][o["mesh"]]) for i, o in enumerate(doc["nodes"]) if "mesh" in o}
    check(
        len(parts) == len(doc["meshes"]) == 7
        and sum("mesh" in o for o in doc["nodes"]) == 7
        and (STATIC | JAW | {LINING}) <= parts.keys(),
        "Missing or duplicate oral node",
    )
    result = {}
    for name, (i, mesh) in parts.items():
        keys = mesh.get("extras", {}).get("targetNames", [])
        expected = set() if name in STATIC else {"jawOpen"} if name in JAW else {"smile", "jawOpen"}
        check(
            set(keys) == expected
            and len(keys) == len(expected)
            and mesh["primitives"]
            and all(len(p.get("targets", [])) == len(keys) for p in mesh["primitives"]),
            f"Missing or duplicate follower binding on {name}",
        )
        if keys:
            result[name] = {"node": i, "weights": keys}
    return result


def bake(source, target, poses=POSES):
    """Append one baked performance to an unanimated seven-part GLB, retaining the payload."""
    doc, binary = chunks(source)
    check(not doc.get("animations") and 2 <= len(poses) <= 600, "Invalid performance or double drive")
    bound = bindings(doc)
    samples = [controls(*pose) for pose in poses]
    blob = bytearray(binary)

    def floats(values, clock=False):
        i = len(doc["accessors"])
        doc["accessors"].append(
            {
                "bufferView": len(doc["bufferViews"]),
                "componentType": 5126,
                "type": "SCALAR",
                "count": len(values),
            }
        )
        if clock:
            doc["accessors"][-1].update(min=[0.0], max=[values[-1]])
        doc["bufferViews"].append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(values) * 4})
        blob.extend(struct.pack(f"<{len(values)}f", *values))
        return i

    clock = floats([i / 4 for i in range(len(samples))], True)
    channels, samplers = [], []
    for item in bound.values():
        out = floats([row[key] for row in samples for key in item["weights"]])
        channels.append({"sampler": len(samplers), "target": {"node": item["node"], "path": "weights"}})
        samplers.append({"input": clock, "output": out, "interpolation": "LINEAR"})
    doc["animations"] = [{"name": "KINETIQ oral motion", "channels": channels, "samplers": samplers}]
    doc.setdefault("extras", {})["kinetiqOral"] = {
        "version": 1,
        "drive": "baked-only",
        "bindings": bound,
        "source": digest(source),
    }
    doc["buffers"][0]["byteLength"] = len(blob)
    header = json.dumps(doc, separators=(",", ":"), allow_nan=False).encode()
    header += b" " * (-len(header) % 4)
    total = 28 + len(header) + len(blob)
    check(total <= MAX_BYTES, "Baked GLB byte limit")
    with target.open("xb") as f:
        f.write(struct.pack("<4sIII4s", b"glTF", 2, total, len(header), b"JSON"))
        f.write(header)
        f.write(struct.pack("<I4s", len(blob), b"BIN\0"))
        f.write(blob)
    return bound


def influence_report(path):
    """Measure four vs eight influences on sampled actual Connect keyframes. No rewriting."""
    import numpy as np
    from scipy.spatial.transform import Rotation

    doc, blob = chunks(path)

    def read(index):
        a = doc["accessors"][index]
        v = doc["bufferViews"][a["bufferView"]]
        check("byteStride" not in v and "sparse" not in a, "Expected packed Connect buffer")
        dtype = {5121: "u1", 5126: "<f4"}[a["componentType"]]
        return np.frombuffer(
            blob,
            dtype,
            offset=v["byteOffset"] + a.get("byteOffset", 0),
            count=v["byteLength"] // np.dtype(dtype).itemsize,
        ).reshape(a["count"], -1)

    mesh = doc["meshes"][0]
    p = mesh["primitives"][0]
    attrs = p["attributes"]
    check(
        all(f"{k}_{i}" in attrs for k in ("JOINTS", "WEIGHTS") for i in range(2)),
        "Both joint and weight sets required",
    )

    def both(name):
        return np.column_stack([read(attrs[f"{name}_{i}"]) for i in range(2)])

    j, w = both("JOINTS"), both("WEIGHTS")
    skin = doc["skins"][0]
    n = len(skin["joints"])
    check(
        skin["joints"] == list(range(n))
        and j.max() < n
        and (w >= 0).all()
        and np.allclose(w.sum(1), 1)
        and (w[:, :4].sum(1) > 0).all(),
        "Invalid skin",
    )
    dw = w.copy()
    dw[:, 4:] = 0
    dw /= dw.sum(1, keepdims=True)
    dw -= w
    bind = read(skin["inverseBindMatrices"]).reshape(n, 4, 4).transpose(0, 2, 1)
    anim = doc["animations"][0]
    tracks = {}
    for ch in anim["channels"]:
        sam = anim["samplers"][ch["sampler"]]
        tracks[ch["target"]["node"], ch["target"]["path"]] = read(sam["output"])
    nodes = doc["nodes"]
    parents = {child: i for i, node in enumerate(nodes) for child in node.get("children", [])}
    xyz = read(attrs["POSITION"])
    morph = np.stack([read(t["POSITION"]) for t in p["targets"]])
    face = tracks[n, "weights"].reshape(-1, len(morph))
    errors = []
    for frame in np.unique(np.linspace(0, len(face) - 1, 9, dtype=int)):
        world = np.tile(np.eye(4), (n, 1, 1))
        for i in range(n):
            world[i, :3, 3] = nodes[i]["translation"]
            if (i, "rotation") in tracks:
                world[i, :3, :3] = Rotation.from_quat(tracks[i, "rotation"][frame]).as_matrix()
            if (i, "translation") in tracks:
                world[i, :3, 3] = tracks[i, "translation"][frame]
            if i in parents:
                check(parents[i] < i, "Unexpected rig order")
                world[i] = world[parents[i]] @ world[i]
        deformed = xyz + np.einsum("i,ijk->jk", face[frame], morph)
        points = np.column_stack([deformed, np.ones(len(xyz))])
        delta = np.einsum("ij,ijkl,il->ik", dw, (world @ bind)[j][:, :, :3, :], points)
        errors.append(np.linalg.norm(delta, axis=1) * 1000)
    check(np.isfinite(errors).all(), "Bad skinning")
    return {
        "joints": n,
        "vertices": len(xyz),
        "frames": len(errors),
        "triangles": doc["accessors"][p["indices"]]["count"] // 3,
        "second_set_vertices": int((w[:, 4:].sum(1) > 0).sum()),
        "max_mm": float(np.max(errors)),
        "rms_mm": float(np.sqrt(np.mean(np.square(errors)))),
        "controls": mesh["extras"]["targetNames"],
    }
