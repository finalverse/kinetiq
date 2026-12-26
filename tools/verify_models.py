"""Evaluate fixed v4 CPU probes against NumPy, one framework per process."""

import argparse
from contextlib import redirect_stdout
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import numpy as np
import kinetiq as k


def array(x):
    return x.detach().cpu().numpy() if hasattr(x, "detach") else np.asarray(x)


def derivative(backend, model, args, index):
    """Jacobian of a single coordinate w.r.t. the whole identity vector."""
    def scalar(identity):
        return model(identity, *args[1:])[index]

    if backend == "jax":
        import jax
        grad = jax.grad(scalar)(args[0])
    elif backend == "tensorflow":
        import tensorflow as tf
        with tf.GradientTape() as tape:
            tape.watch(args[0])
            value = scalar(args[0])
        grad = tape.gradient(value, args[0])
    else:
        import torch
        x = args[0].clone().requires_grad_()
        grad, = torch.autograd.grad(scalar(x), x)
    assert np.isfinite(array(grad)).all()
    return float(array(grad)[0])


def compare(backend, variant):
    ref = k.load_shape(k.ShapeConfig(variant))
    model = k.load_shape(k.ShapeConfig(variant, backend))
    for field in ("joint_names", "identity_names", "expression_names", "rotation_frame"):
        np.testing.assert_equal(getattr(ref, field), getattr(model, field))
    np.testing.assert_array_equal(array(model.triangles), ref.triangles)
    rng = np.random.default_rng(201)
    inputs = [rng.normal(0, sigma, (2, *shape)).astype("f4") for sigma, shape in (
        (.12, (ref.identity_dim,)), (.08, (ref.expression_dim,)),
        (.025, (ref.num_joints, 3)), (.1, (3,)))]
    expected = ref(*inputs)
    args = [model.xnp.asarray(x) for x in inputs]
    neutral = array(model())
    np.testing.assert_allclose(neutral, ref(), rtol=0, atol=1e-6)
    result = model(*args)
    actual = array(result)
    assert np.isfinite(actual).all()
    np.testing.assert_allclose(actual, expected, rtol=0, atol=1e-5)
    np.testing.assert_allclose(array(model(*args)), actual, rtol=0, atol=1e-6)
    single = [x[0] for x in args]
    np.testing.assert_allclose(array(model(*single)), actual[0], rtol=0, atol=1e-5)
    with TemporaryDirectory() as tmp:
        path = Path(tmp) / "probe.npz"
        k.Mesh(actual[0], ref.triangles).save(path)
        with np.load(path, allow_pickle=False) as data:
            np.testing.assert_array_equal(data["vertices"], actual[0])
            np.testing.assert_array_equal(data["faces"], ref.triangles)
    # Pick a responsive coordinate independently on the reference model.
    x, *rest = [p[0] for p in inputs]
    dx = np.zeros_like(x)
    dx[0] = 0.01
    fd = (ref(x + dx, *rest) - ref(x - dx, *rest)) / .02
    index = np.unravel_index(np.abs(fd).argmax(), fd.shape)
    slope = float(fd[index])
    assert abs(slope) > 1e-5
    grad = None
    if backend != "numpy":
        grad = derivative(backend, model, single, index)
        np.testing.assert_allclose(grad, slope, atol=3e-5, rtol=.005)
    return dict(variant=variant, backend=backend, device=str(getattr(result, "device", "cpu")),
                vertices=len(neutral), max_abs_error=float(np.max(np.abs(actual-expected))),
                finite_difference=slope, gradient=grad)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("backend", choices=k.capabilities()["shape"]["backends"])
    options = parser.parse_args()
    for name in ("head", "body"):
        with redirect_stdout(sys.stderr):
            result = compare(options.backend, name)
        print(json.dumps(result, allow_nan=False), flush=True)
