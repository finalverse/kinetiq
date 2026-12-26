"""Reconstruct the bundled synthetic portrait using GLR Edge and GMR Large."""
from importlib.resources import files

import cv2
import numpy as np

from kinetiq import Perception, preview

sample = files("gnm.prediction").joinpath("fitter/sample_data/single_image/image_01.jpg")
bgr = cv2.imdecode(np.frombuffer(sample.read_bytes(), np.uint8), cv2.IMREAD_COLOR)
image = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
session = Perception()
points = session.landmarks(image)
print(points.image_coordinates[0].shape)
mesh = session.reconstruct(image)
print(mesh.summary())
preview(mesh, "portrait.html")
