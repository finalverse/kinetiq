"""Synthetic v4 parameter study. Distances between generated meshes are not accuracy."""
import json
from time import perf_counter
import numpy as np
import kinetiq as k


def evaluate(variant):
    model = k.load_shape(k.ShapeConfig(variant))
    key = "body_000" if variant == "body" else "head_000"
    base = dict(schema="kinetiq.human/1", variant=variant,
                identity={key: -1.0}, target={key: 1.0}, mix=.5)
    mid = k.compose(base, model=model)
    for t, value in ((0., -1.), (.5, 0.), (1., 1.)):
        x = k.compose(dict(base, mix=t), model=model)
        ref = k.compose(dict(schema=base["schema"], variant=variant,
                             identity={key: value}), model=model)
        assert k.quality(x, ref)["max_m"] < 1e-6
    control = "jaw_drop" if variant == "openxr_head" else "lower_face_region_000"
    active = dict(base, expression={control: .65})
    response = k.quality(k.compose(active, model=model), mid)["rms_m"]
    assert response > 0
    start = perf_counter()
    track = list(k.performance(model, base, dict(active, pose={"head": [0, .15, 0]})))
    elapsed = perf_counter()-start
    delta = np.diff(np.stack([x.vertices for x in track]), axis=0)
    assert k.quality(track[0], mid)["max_m"] < 1e-6
    return dict(variant=variant, control=control, expression_rms_m=response,
                ms_per_frame=elapsed * 1000 / len(track), frames=len(track),
                max_step_m=float(np.linalg.norm(delta, axis=2).max()),
                max_second_difference_m=float(np.linalg.norm(np.diff(delta, axis=0), axis=2).max()),
                **k.quality(mid))


if __name__ == "__main__":
    for name in ("head", "openxr_head", "body"):
        print(json.dumps(evaluate(name), allow_nan=False), flush=True)
