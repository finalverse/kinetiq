from kinetiq.crossing.history import bound
from kinetiq.ferry.world import World, scenario


def test_historical_bound_and_mail():
    assert bound([0, 76], {"speed": 1}, 88) == 89
    rig = {"bodies": [dict(span=0.3, grips=[{"error": 0}] * 2)] * 8}
    counts = []
    for reverse in (False, True):
        w = World(scenario(601, rig), rig)
        order = w.order()
        if reverse:
            order = order[::-1]
        w.order = lambda: order
        obs = w.begin(1)
        w.step(
            {
                a: next(o for o in s.options if o.target == ("nearby" if a == "A" else "loop"))
                for a, s in obs.items()
            }
        )
        counts.append(sum("invitation" in p["mail"] for p in w.people.values()))
    assert sorted(counts) == [0, 7]
