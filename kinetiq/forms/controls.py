"""Engineered positive control. Excluded from the schedule."""

from kinetiq.social.campaign import layout
from kinetiq.forms.session import blank, evening


def control(rig, i=1):
    l = layout(i, 7, rig)
    for t in l["trips"].values():
        t.update(care=0.9, deadline=118)
    return dict(scope=i, day=7, arm="B", layout=l, shock=None)


def exercise(w, a, d, k):
    if w.t == 1:
        return "offer_east" if "offer_east" in d["options"] and a in "DE" else "go_east"
    if "relief" in d["options"]:
        return "relief"
    return k


def demo(rig):
    return evening(control(rig), rig, blank(), intervene=exercise)[0]
