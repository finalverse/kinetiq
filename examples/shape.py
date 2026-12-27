"""Animate a continuous identity blend in a portable KINETIQ Studio document."""
import numpy as np

from kinetiq import ShapeConfig, generate, load_shape, preview

model = load_shape(ShapeConfig(variant="head"))
neutral = generate(model)
weights = np.zeros(model.identity_dim)
weights[:3] = (1.5, -1, 2)
custom = generate(model, identity=weights)
custom.save("custom.glb")
preview(neutral, "blend.html", alternate=custom)
print(custom.summary())
