"""Preflight a real research raster without a display on Mesa Linux."""
import numpy as np
from gnm.shape.visualization.render_gnm import render_gnm
import kinetiq as k

if __name__ == "__main__":
    rgb = render_gnm(k.load_shape(), image_size=(320, 320))
    print(rgb.shape, rgb.min(), rgb.max(), rgb.std())
    if rgb.shape != (320, 320, 3) or not np.isfinite(rgb).all() or rgb.std() < .02:
        raise RuntimeError("Missing or uniform RGB raster")
