"""Check real v4 meshes against the research API, one installed backend per process."""

import argparse
from contextlib import redirect_stdout
import sys
import json
import numpy as np
from gnm.shape import gnm_numpy
import kinetiq as k


def compare(backend, variant):
    reference = gnm_numpy.GNM.from_remote(
        version=gnm_numpy.GNMMajorVersion.V4,
        variant=gnm_numpy.GNMVariant(variant),
    )
    model = k.load_shape(k.ShapeConfig(variant=variant, backend=backend))
    actual = model()
    if backend == "pytorch":
        actual = actual.detach().cpu().numpy()
    actual = np.asarray(actual)
    expected = reference()
    np.testing.assert_allclose(actual, expected, rtol=0, atol=1e-6)
    return json.dumps(dict(variant=variant, backend=backend, vertices=len(actual),
                          max_abs_error=float(np.max(np.abs(actual - expected)))))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("backend", choices=k.capabilities()["shape"]["backends"])
    options = parser.parse_args()
    for name in ("head", "body"):
        with redirect_stdout(sys.stderr):
            result = compare(options.backend, name)
        print(result)
