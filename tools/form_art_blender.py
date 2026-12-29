"""Blender-only worker. For freshly built, trusted synthetic fixtures exclusively."""

import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils.kdtree import KDTree

sys.path.insert(0, str(Path(__file__).resolve().parent))
from form_art import JAW, LINING, POSES, bake, check, controls, digest, neutral_scan


def objects():
    return {o.name: o for o in bpy.context.scene.objects if o.type == "MESH"}


def capture(pose=None, grouped=False):
    parts = objects()
    check(len(parts) == 7, "Unexpected synthetic scene")
    face = max(parts.values(), key=lambda ob: len(ob.data.vertices))
    if pose is not None:
        for ob in parts.values() if grouped else [face]:
            if keys := ob.data.shape_keys:
                for k, val in controls(*pose).items():
                    if k in keys.key_blocks:
                        keys.key_blocks[k].value = val
    bpy.context.view_layer.update()
    deps = bpy.context.evaluated_depsgraph_get()
    positions, weights = {}, {}
    for name, ob in parts.items():
        evaluated = ob.evaluated_get(deps)
        verts = evaluated.data.vertices
        check(0 < len(verts) <= 250000, "Unexpected vertex count")
        coords = np.empty((len(verts), 3), dtype=np.float32)
        verts.foreach_get("co", coords.ravel())
        transform = np.array(evaluated.matrix_world)
        positions[name] = coords @ transform[:3, :3].T + transform[:3, 3]
        check(np.isfinite(positions[name]).all(), "Invalid vertex")
        if keys := ob.data.shape_keys:
            for key in list(keys.key_blocks)[1:]:
                weights[name, key.name] = key.value
    return positions, weights


def distance(a, b):
    tree = KDTree(len(b))
    for i, point in enumerate(b.tolist()):
        tree.insert(point, i)
    tree.balance()
    return max(tree.find(p)[2] for p in a.tolist()) * 1000.0


def measure(samples, mode):
    errors = {}
    weight = 0.0
    for i, (points, weights) in enumerate(samples):
        if mode == "motion":
            bpy.context.scene.frame_set(i * 6)
            tested, values = capture()
        else:
            tested, values = capture(POSES[i], mode == "grouped")
        check(points.keys() == tested.keys() and weights.keys() == values.keys(), "Parts changed")
        for key, a in points.items():
            b = tested[key]
            errors[key] = max(errors.get(key, 0.0), distance(a, b), distance(b, a))
        for k, x in weights.items():
            check(np.isfinite(values[k]), "Invalid morph weight")
            weight = max(weight, abs(x - values[k]))
    if mode != "face":
        check(weight <= 0.0001 and max(errors.values()) <= 0.25, f"{mode}: {errors} {weight}")
    return {"max_mm": errors, "max_weight": weight}


def load(path):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps = 24
    bpy.context.scene.render.fps_base = 1
    bpy.ops.import_scene.gltf(filepath=str(path))


def run(root, out):
    out.mkdir(exist_ok=False)
    report = {"version": bpy.app.version_string, "scan": neutral_scan(root / "initial.glb")}
    for label in ("demo", "scanDemo"):
        src = root / label / "Head.blend"
        before = digest(src)
        bpy.ops.wm.open_mainfile(filepath=str(src), load_ui=False, use_scripts=False)
        samples = [capture(pose) for pose in POSES]
        for name in JAW | {LINING}:
            check(
                samples[6][1][name, "jawOpen"] == 1
                and np.max(np.linalg.norm(samples[6][0][name] - samples[0][0][name], axis=1)) > 0.001,
                "Missing jaw driver",
            )
        capture(POSES[0])
        asset, clip = out / f"{label}.glb", out / f"{label}-motion.glb"
        bpy.ops.export_scene.gltf(
            filepath=str(asset),
            export_format="GLB",
            export_animations=False,
            export_cameras=False,
            export_lights=False,
            export_morph=True,
        )
        track = bake(asset, clip)
        load(asset)
        tested = {mode: measure(samples, mode) for mode in ("face", "grouped")}
        load(clip)
        tested["motion"] = measure(samples, "motion")
        check(digest(src) == before, "Master changed")
        report[label] = {
            "source": before,
            "visual": digest(asset),
            "performance": digest(clip),
            "tracks": track,
            "poses": len(samples),
            "tests": tested,
        }
        (out / "transport.json").write_text(json.dumps(report, indent=2, allow_nan=False))
        print("VERIFIED", label, tested)


if __name__ == "__main__":
    run(*(Path(p) for p in sys.argv[sys.argv.index("--") + 1 :]))
