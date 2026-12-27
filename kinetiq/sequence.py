"""Local-only, synthetic single-subject evaluation. No face matching."""
import hashlib
from importlib.resources import files
import json
from pathlib import Path

import numpy as np

from .checkpoints import LocalPerception, local_shape
from .shape import Mesh


def catalog():
    return json.loads(files("kinetiq").joinpath("fixtures.json").read_text("utf8"))


def check_splits(items):
    subjects, hashes = {}, {}
    for item in items:
        if (item["synthetic"] is not True or item["license"] != "Apache-2.0"
                or item["grants"] != ["local-evaluation"] or not item["source"]
                or item["split"] not in ("development", "evaluation")):
            raise ValueError("Missing evaluation grant")
        for index, key in ((subjects, "subject"), (hashes, "sha256")):
            if index.setdefault(item[key], item["split"]) != item["split"]:
                raise ValueError("Dataset leakage")


def fixture(name):
    manifest = catalog()
    check_splits(manifest)
    item = next((i for i in manifest if i["file"] == name), None)
    if not item:
        raise ValueError("Select a bundled synthetic fixture")
    asset = Path(str(files("gnm.prediction").joinpath("fitter/sample_data", name)))
    if hashlib.sha256(asset.read_bytes()).hexdigest() != item["sha256"]:
        raise ValueError("Media digest mismatch")
    return asset


def frames(subject, sequence):
    import cv2
    if sequence:
        cap = cv2.VideoCapture(str(fixture(f"video/{subject}/clip_01.mp4")))
        try:
            for i in range(22):
                ok, frame = cap.read()
                if not ok:
                    raise ValueError("Incomplete sequence")
                if i >= 10:
                    yield cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        finally:
            cap.release()
    else:
        for i in range(1, 5):
            path = fixture(f"same_person_images/{subject}/image_{i:02d}.jpg")
            yield cv2.cvtColor(cv2.imread(str(path)), cv2.COLOR_BGR2RGB)


def diagnostics(identities):
    ids = np.asarray(identities, dtype=np.float32)
    if ids.ndim != 2 or len(ids) < 3 or not np.isfinite(ids).all():
        raise ValueError("Need three finite parameter vectors")
    shared = np.median(ids, axis=0)
    return shared, dict(median_rms_spread=float(np.median(
        np.sqrt(np.mean((ids - shared)**2, axis=1)))), second_rms=float(
            np.sqrt(np.mean(np.diff(ids, n=2, axis=0)**2))))


def evaluate(subject="set_01", *, sequence=True, cache=None):
    """Return chosen camera-space meshes and aggregate evidence, no raw RGB."""
    root = Path(cache or Path.home()/".cache/gnm").resolve()
    head = local_shape(root, "head")
    predictor = LocalPerception(root, head)
    images = list(frames(subject, sequence))
    predictions = [predictor.parameters(im) for im in images]
    shared, report = diagnostics([p.identity[0] for p in predictions])
    if not sequence:
        report.pop("second_rms")
    from gnm.prediction.predictors.core.camera import PinholeIntrinsics
    cameras = [PinholeIntrinsics.from_image_sizes([(im.shape[1], im.shape[0])]).camera_to_image[0]
               for im in images]
    pixels = [predictor.landmarks(im).image_coordinates[0] for im in images]
    indices = list(predictor._glr.decoder.metadata.landmark_indices)
    if len(indices) != 729:
        raise ValueError("Unexpected landmark layout")

    def candidate(weight):
        track, errors, ids = [], [], []
        for p, k, uv in zip(predictions, cameras, pixels, strict=True):
            ident = (1-weight) * p.identity[0] + weight * shared
            ids.append(ident)
            m = Mesh(head(identity=ident, expression=p.expression[0], rotations=p.rotations[0],
                          translation=p.translation[0]), head.triangles, frame="camera")
            track.append(m)
            xyz = m.vertices[indices] @ k.T
            if np.any(xyz[:, 2] <= 0) or not np.isfinite(uv).all():
                raise ValueError("Invalid landmark projection")
            delta = np.linalg.norm(xyz[:, :2]/xyz[:, 2:] - uv, axis=1)
            errors.append(np.percentile(delta, [50, 95]))
        return track, np.array(errors), diagnostics(ids)[1]

    base, independent, _ = candidate(0)
    for weight in (1., .5, .25, .125, .0625, 0.):
        track, scores, result = candidate(weight)
        if weight == 1:
            report["full_shared_px"] = scores.mean(0).tolist()
        if within_budget(scores, independent):
            break
    else:
        raise ValueError("No finite solution")
    report.update(subject=subject, count=len(images), sequence=sequence,
                  independent_px=independent.mean(0).tolist(), selected_px=scores.mean(0).tolist(),
                  worst_increase_px=(scores-independent).max(axis=0).tolist(), weight=weight,
                  selected_spread=result["median_rms_spread"], observed="synthetic RGB pixels",
                  inferred="landmarks, camera, head geometry and expression",
                  unknown="true shape, scale, hidden surface and body")
    if sequence:
        report["selected_second_rms"] = result["second_rms"]
    return track if weight else base, report


def within_budget(scores, independent):
    # One weight for the complete sequence. Never mask a bad frame with the mean.
    return bool(np.all(scores - independent <= [.75, 1.5]))
