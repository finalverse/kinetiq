"""Compile two synthetic tracks to a private standalone Studio, without weights."""
import argparse
import hashlib
from importlib.resources import files
import json
from pathlib import Path

import numpy as np

from .performer import Performer
from .state import PROFILE, profile, validate
from .studio import _encode

SCRIPTS = {
    "three.min.js": "74782bdbcf6518f7745ed77035968fcae95ed4ab5c9a0f90cf646a69c20785ec",
    "OrbitControls.js": "c82ab5badf4f657c7f479f15be54c5b1d6b416d85fdeec585576614db94f17d4",
    "LICENSE": "7dddf7c5b8fd10ee654db8857d75d104b5557889aa5a91fc4ca545ea7c07062f"
}


def vendor(directory):
    scripts = []
    for name, checksum in SCRIPTS.items():
        data = (directory/name).read_bytes()
        if hashlib.sha256(data).hexdigest() != checksum:
            raise ValueError("Stage the reviewed Three.js assets with tools/site.py")
        scripts.append(data.decode("utf8"))
    return "/*\n" + scripts.pop() + "*/\n" + "\n".join(scripts)


def zones(engine):
    zone = np.zeros(len(engine.rest), np.uint8)
    for i, region in enumerate(("left_hand", "right_hand", "scleras", "irises",
                                "pupils", "upper_lip", "lower_lip", "teeth", "gums",
                                "tongue", "mouth_sock", "eye_exteriors", "ears"), 1):
        zone[engine.body.vertex_group_indices(region)] = i
    return zone


def outfit(vertices, rest):
    """Smooth the midsection into a technical suit. Only applied to display copies."""
    x, y, depth = rest.T
    result = vertices.copy()
    u, _, z = result.T
    # Soften the contour under the jersey, retaining body shape at the sides.
    mask = np.clip((y-.775)/.09, 0, 1)*np.clip((1.37-y)/.09, 0, 1)
    mask *= np.clip((.21-np.abs(x))/.065, 0, 1)
    center = np.interp(y, [.8, .97, 1.16, 1.34], [.01, .03, .04, 0])
    radius = np.interp(y, [.8, .95, 1.14, 1.34], [.147, .153, .144, .152])
    surface = center + np.sign(depth-center)*radius*np.sqrt(np.maximum(.03, 1-(u/.204)**2))
    z += mask * (surface-z) * .83
    return result


def offsets(engine, params):
    # One rest-space finite difference per control. Preserve the native mesh.
    def surface(legs, shoulders):
        pose = engine.bind(dict(params, legs=legs, shoulders=shoulders)).at(0)
        return outfit(pose.mesh.vertices, engine.rest)

    base = surface(0, 0)
    return {name: _encode((surface(l, s) - base), "<f4")
            for name, l, s in (("legs", 1, 0), ("shoulders", 0, 1))}


def track(engine, params):
    zero, full = [engine.bind(dict(params, smile=amount)) for amount in (0, 1)]
    if full.metrics["heldout_mm"] > full.metrics["baseline_mm"]:
        raise ValueError("Transfer regression")
    frames, deltas, eyes = [], [], []
    joints = [engine.body.joint_names.index(side+"_eye") for side in ("left", "right")]
    for i in range(24):
        base = zero.at(i/24)
        v = base.mesh.vertices
        frames.append(outfit(v, engine.rest))
        deltas.append(full.at(i/24).mesh.vertices - v)
        eyes.append(base.joints[joints].mean(0).tolist())
    # Store only vertices where expression response exceeds half a display step.
    active = np.flatnonzero(np.max(np.abs(deltas), axis=(0, 2)) >= .000025)
    offsets = np.stack(deltas)[:, active]
    xyz = np.rint(np.stack(frames)*14000)
    if abs(xyz).max() > 32767:
        raise ValueError("Outside preview volume")
    return dict(frames=_encode(xyz, "<i2"), active=_encode(active, "<u2"),
                smile=_encode(np.rint(offsets*20000), "<i2"), eyes=eyes,
                height=full.metrics["height_m"], error=full.metrics["heldout_mm"],
                floor=float(np.min(xyz[0, :, 1])/14000))


def build(output, *, params=None, cache=None, scripts=Path("_site/vendor/three")):
    deps = vendor(scripts)
    p = profile() if params is None else params
    validate(PROFILE, p)
    p = profile(**p)
    engine = Performer(cache)
    if len(engine.rest) >= 65536:
        raise ValueError("Too many vertices")
    body = engine.body
    neutral = dict(p, legs=0, shoulders=0)
    block = dict(profile=p, offsets=offsets(engine, neutral), rest=_encode(engine.rest, "<f4"), faces=_encode(body.triangles, "<u2"),
                 zones=_encode(zones(engine), "u1"),
                 tracks=[track(engine, dict(neutral, mix=m)) for m in (0, 1)])
    template = files("kinetiq").joinpath("world.html").read_text("utf8")
    code = files("kinetiq").joinpath("world.js").read_text("utf8")
    data = json.dumps(block, separators=(",", ":"), allow_nan=False).replace("<", r"\u003c")
    html = template.replace("/*APP*/", code).replace("/*VENDOR*/", deps).replace("/*TRACKS*/", data)
    with Path(output).open("x", encoding="utf8") as stream:
        stream.write(html)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--profile", type=Path)
    parser.add_argument("--cache", type=Path)
    parser.add_argument("--scripts", type=Path, default=Path("_site/vendor/three"))
    args = parser.parse_args()
    build(args.output, params=json.loads(args.profile.read_text()) if args.profile else None,
          cache=args.cache, scripts=args.scripts)
