"""Produce self-contained, offline 3D inspection documents."""

import base64
from importlib.resources import files
import json
from pathlib import Path

import numpy as np

from .shape import Mesh


def _encode(array, dtype):
    return base64.b64encode(np.asarray(array, dtype=dtype).tobytes()).decode("ascii")


def _pack(mesh: Mesh, alternate: Mesh | None = None) -> str:
    """Quantize for display only. Source exports keep the original coordinates."""
    if len(mesh.vertices) > 65536:
        raise ValueError("Studio supports up to 65536 vertices per mesh")
    if alternate is not None and (mesh.frame != alternate.frame or mesh.vertices.shape != alternate.vertices.shape
                                  or not np.array_equal(mesh.faces, alternate.faces)):
        raise ValueError("Both previews need identical topology and coordinate frames")
    lo, hi = mesh.vertices.min(0), mesh.vertices.max(0)
    center = (lo + hi) / 2
    scale = float((hi - lo).max())
    if not scale:
        raise ValueError("Cannot preview a zero-size mesh")

    def positions(m):
        xyz = (m.vertices - center) / scale
        if m.frame == "camera":
            # GMR uses image Y down and looks along +Z. The viewer looks down -Z.
            xyz *= [1, -1, -1]
        if np.abs(xyz).max() > 1:
            raise ValueError("Alternate extends beyond the preview volume")
        return _encode(np.rint(xyz * 32767), "<i2")

    return json.dumps({"xyz": positions(mesh), "tri": _encode(mesh.faces, "<u2"),
                       "alt": positions(alternate) if alternate is not None else None},
                      separators=(",", ":"))


def preview(mesh: Mesh, path: str | Path, *, alternate: Mesh | None = None) -> None:
    """Save an orbitable WebGL2 preview, optionally with a two-mesh blend."""
    path = Path(path)
    if path.suffix.lower() != ".html":
        raise ValueError("Studio output must be .html")
    script = files("kinetiq").joinpath("studio.js").read_text(encoding="utf-8")
    payload = _pack(mesh, alternate)
    with path.open("x", encoding="utf-8") as out:
        out.write(f"""<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>KINETIQ Studio · Mesh inspection</title><style>
body{{margin:0;background:#101418;color:#f7f5ef;font:16px system-ui}}
main{{display:grid;grid-template-rows:auto 1fr auto;height:100dvh}}
header,footer{{display:flex;align-items:center;justify-content:center;gap:12px;
flex-wrap:wrap;padding:18px}}b{{letter-spacing:.08em}}canvas{{display:block;
width:100%;height:100%;min-height:0;touch-action:none;cursor:grab}}
button{{border:1px solid #77818b;padding:9px 17px;border-radius:30px;background:none;
color:inherit;font:inherit;cursor:pointer}}button[aria-pressed=true]{{color:#101418;
background:#ff7048;border-color:transparent}}input{{accent-color:#ff7048}}
</style><main><header><b>KINETIQ</b> Studio · {len(mesh.vertices):,} vertices</header>
<canvas tabindex="0" aria-label="Mesh. Drag or use arrows to rotate. Use plus and minus to zoom."></canvas>
<footer><button data-mode="0">Surface</button><button data-mode="1">Topology</button>
<button data-mode="2">Points</button><label {'hidden' if alternate is None else ''}>Blend
<input aria-label="Blend" type="range" min="0" max="100" value="0"></label>
<button data-reset>Reset</button><span role="status">Drag to rotate · + / − to zoom</span></footer>
</main><script>{script}\nKinetiqStudio(document.querySelector('main'),{payload})</script></html>""")


_CHANNELS = {
    "Smile": ["lip_corner_puller_l", "lip_corner_puller_r"],
    "Jaw opening": ["jaw_drop"],
    "Brow lift": ["inner_brow_raiser_l", "inner_brow_raiser_r"],
    "Blink": ["eyes_closed_l", "eyes_closed_r"],
}


def _study(model):
    """Precompute a bounded OpenXR study. No checkpoint or texture is embedded."""
    from .human import compose

    project = dict(schema="kinetiq.human/1", variant="openxr_head",
                   identity={"head_000": -1.65, "head_001": .9},
                   target={"head_000": 1.7, "head_002": -1.3}, mix=0)
    a, b = [compose(dict(project, mix=t), model=model) for t in (0, 1)]
    data = json.loads(_pack(a, b))
    lo, hi = a.vertices.min(0), a.vertices.max(0)
    scale = float((hi-lo).max())
    data.update(center=((lo+hi)/2).tolist(), scale=scale, layers=[],
                channels=_CHANNELS, project=project)
    for names in _CHANNELS.values():
        pair = []
        for t, mesh in enumerate((a, b)):
            active = compose(dict(project, mix=t, expression=dict.fromkeys(names, 1)), model=model)
            offset = (active.vertices - mesh.vertices) / scale
            if np.abs(offset).max() > 1:
                raise ValueError("Expression exceeds display range")
            pair.append(_encode(np.rint(offset * 32767), "<i2"))
        data["layers"].append(pair)
    return data


def editor(path: str | Path, *, model=None):
    """Build a portable OpenXR Head editor from ten real parameter evaluations."""
    from .shape import ShapeConfig, load_shape
    path = Path(path)
    if path.suffix.lower() != ".html" or path.exists():
        raise ValueError("Choose a fresh .html file")
    if model is None:
        model = load_shape(ShapeConfig("openxr_head"))
    template = files("kinetiq").joinpath("atelier.html").read_text("utf8")
    script = files("kinetiq").joinpath("studio.js").read_text("utf8")
    data = json.dumps(_study(model), separators=(",", ":"))
    with path.open("x", encoding="utf8") as stream:
        stream.write(template.replace("/*RENDERER*/", script).replace("/*MESH*/", data))
