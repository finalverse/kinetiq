"""Compare two local predictors on the bundled synthetic image through a session."""
from importlib.resources import files
import json
from pathlib import Path
import sys
from kinetiq.agent import Session

image = files("gnm.prediction").joinpath("fitter/sample_data/single_image/image_01.jpg")
session = Session(Path(sys.argv[1] if len(sys.argv) > 1 else "portrait-review"),
                  image=image, consent=True)
print(json.dumps(session.review(progress=lambda *args: print(*args, file=sys.stderr)), indent=2))
