"""Reproducible, aggregate-only checks. Use the verified v4 cache."""
import argparse
import json
from pathlib import Path
from time import perf_counter

import numpy as np

from kinetiq import profile, quality
from kinetiq.performer import Performer
from kinetiq.sequence import evaluate


def score(engine, clip, seed):
    """Rebuild the Head target independently, zero only the transferred modes."""
    head, body = engine.head, engine.body
    latent = np.random.Generator(np.random.PCG64(seed)).normal(0, .86, 40)
    reference = np.zeros(head.identity_dim, "f4")
    reference[:40] = latent.clip(-2, 2)
    target = head(identity=reference)[engine.hi].astype(float)
    fitted = clip.identity.copy()
    baseline = fitted.copy()
    baseline[[i for i, key in enumerate(body.identity_names) if key.startswith("face_")]] = 0
    result = []
    for coefficients in (baseline, fitted):
        error = body(identity=coefficients)[engine.bi] - target
        origin = np.delete(error, np.s_[::5], axis=0).mean(0)
        distances = np.linalg.norm(error[::5]-origin, axis=1)
        result.append(float(np.sqrt(np.mean(distances**2))*1000))
    return result


def geometry(engine):
    pairs = []
    for seed in range(32):
        clip = engine.bind(profile(seed=seed))
        pairs.append(score(engine, clip, seed))
        np.testing.assert_allclose(pairs[-1], [clip.metrics[k] for k in ("baseline_mm", "heldout_mm")])
        assert quality(clip.at(.5).mesh)["tiny_triangles"] == 0
    pairs = np.array(pairs)
    assert (pairs[:, 1] < pairs[:, 0]).all()
    assert ((~engine.train).sum(), engine.train.sum()) == (919, 3673)
    sizes = [engine.bind(profile(legs=i, shoulders=i)).metrics for i in (-1, 0, 1)]
    height = [m["height_m"] for m in sizes]
    width = [m["shoulder_span_m"] for m in sizes]
    assert min(np.diff(height)) > 0 and min(np.diff(width)) > 0
    assert engine.bind(profile(legs=1)).metrics["shoulder_span_m"] == sizes[1]["shoulder_span_m"]
    return dict(n=len(pairs), median_mm=np.median(pairs, axis=0).tolist(),
                p95_mm=np.percentile(pairs, 95, axis=0).tolist(), height_m=height, span_m=width)


def motion(engine):
    clip = engine.bind(profile())
    model = engine.body
    start = perf_counter()
    frames = [clip.at(i/72) for i in range(73)]
    elapsed = perf_counter()-start
    vertices = np.stack([s.mesh.vertices for s in frames])
    assert np.array_equal(vertices[0], vertices[-1])
    assert len({s.state["identity"] for s in frames}) == 1
    assert len({s.state["geometry"]["topology"] for s in frames}) == 1
    alternate = engine.bind(profile(palette="ember")).at(.5)
    assert np.array_equal(alternate.mesh.vertices, vertices[36])
    assert np.array_equal(engine.bind(profile(seed=63)).identity,
                          engine.bind(profile(mix=1)).identity)
    feet = model.vertex_group_indices("feet_bases")
    joints = np.stack([s.joints for s in frames])
    arm = joints[:, model.joint_names.index("left_elbow")] - joints[:, model.joint_names.index("left_hand")]
    drift = np.ptp(np.linalg.norm(arm, axis=-1))
    foot = np.linalg.norm(vertices[:, feet] - vertices[0, feet], axis=2).max()
    assert drift < 1e-5 and foot < 1e-5
    delta = np.diff(vertices, axis=0)
    return dict(samples=len(vertices), arm_drift_m=float(drift), foot_drift_m=float(foot),
                ms_per_sample=elapsed*1000/len(frames), peak_step_m=float(np.linalg.norm(delta, axis=2).max()),
                peak_second_m=float(np.linalg.norm(np.diff(delta, axis=0), axis=2).max()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--video", action="store_true")
    parser.add_argument("--cache", type=Path)
    args = parser.parse_args()
    adapter = Performer(args.cache)
    for test in (geometry, motion):
        print(json.dumps({test.__name__: test(adapter)}, allow_nan=False), flush=True)
    if args.video:
        for seq in (True, False):
            for i in range(1, 5 if seq else 3):
                _, metrics = evaluate(f"set_{i:02d}", sequence=seq, cache=args.cache)
                print(json.dumps(metrics, allow_nan=False), flush=True)
