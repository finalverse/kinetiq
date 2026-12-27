"""Validate garment independence and lookup coverage using verified private models."""
import json
import numpy as np

from kinetiq import profile, quality, Mesh
from kinetiq.performer import Performer
from kinetiq.runtime import Runtime, project
from kinetiq.wardrobe import COLORS, atlas, paint, png, surface


def measure():
    engine = Performer()
    fields = atlas(engine)
    assert fields.shape == (2048,2048,4) and np.isfinite(fields).all()
    for garment in ("studio","race"):
        for palette in sorted(COLORS):
            rgb = paint(fields,palette,garment)
            assert rgb.shape == (2048,2048,3) and rgb.dtype==np.uint8
            assert png(rgb).startswith(b"\x89PNG")
    displacements = []
    for seed,mix,leg,width in [(17,0,0,0),(17,1,-1,1),(42,.5,1,-1),(21,.25,.75,.6)]:
        p = profile(seed=seed,mix=mix,legs=leg,shoulders=width)
        doc = project(p)
        a,b = [Runtime(dict(doc,garment=g)).initialize(engine) for g in ("studio","race")]
        assert np.array_equal(a.clip.identity,b.clip.identity)
        before = a.sample(1500)
        jacket,suit = surface(a.clip,"studio"),surface(b.clip,"race")
        for display in (jacket,suit):
            assert np.isfinite(display).all()
            assert quality(Mesh(display,engine.body.triangles))["tiny_triangles"] == 0
        for s in (a.sample(1500),b.sample(1500)):
            assert before.state["geometry"] == s.state["geometry"]
            assert before.state["identity"] == s.state["identity"]
        diff = np.linalg.norm(jacket-suit,axis=1)
        assert np.count_nonzero(diff>1e-4)>100
        displacements.append(float(diff.max())*1000)
    return dict(bind_pairs=len(displacements),combinations=2*len(COLORS),
                peak_garment_difference_mm=displacements)


if __name__=="__main__":
    print(json.dumps(measure(),indent=2))
