import pytest
from kinetiq.social.memory import revise, forget, forecast, seats
from kinetiq.social.engine import Pier
from kinetiq.social.policy import observation
from kinetiq.ferry.world import scenario


def fixture():
    return dict(
        bodies=[
            dict(span=0.322192, grips=[dict(error=0, palm=[x, 1.06, 0.24]) for x in (0.34, -0.34)])
            for _ in range(8)
        ],
        lamp={"mesh": "test"},
    )


def test_capacity_and_censoring():
    for n in range(9):
        assert sum(seats(range(n)).values()) == (2 if n >= 2 else 0)
        assert not any(seats(range(n), False).values())
        assert forecast({}, 1, n)["selected"]["p"] * n <= 2
    book = {}
    for day in range(1, 6):
        e = dict(id=day, source="direct", day=day, peer="B", renew=0 if day < 4 else None)
        revise(book, e)
        revise(book, e)
    with pytest.raises(ValueError):
        revise(book, dict(e, renew=1))
    assert forecast(book, 6, 8, "B")["renew"]["personal"]
    assert forecast(book, 6, 8, "C")["renew"]["n"] == 3
    assert forecast(book, 18, 8, "B")["renew"]["n"] == 0
    assert forget(book, "B") == {}


def prepared():
    rig = fixture()
    layout = scenario(3011, rig)
    w = Pier(layout, rig)
    for n in range(1, 17):
        obs = w.begin(n)
        picks = {a: dict(key="offer_east" if a in "DE" else "go_loop") for a in obs}
        w.advance(obs, picks)
    assert w.light["status"] == "carry"
    # Move a willing newcomer within the controlled fixture.
    w.people["A"].update(pos=[-2, 0], goal=None, path=[])
    obs = w.begin(17)
    picks = {a: dict(view=observation(w, a, v, {}, 1, True), key="relief") for a, v in obs.items()}
    return w, obs, picks


def test_simultaneous_bids_and_rejection():
    w, obs, picks = prepared()
    x = w.proposal(picks)
    assert len(set(x["next"]) & set(x["old"])) == 1
    start = w.light["pos"]
    with pytest.raises(ValueError):
        w.advance(obs, picks, dict(x, until=99))
    w.advance(obs, picks, x)
    obs = w.begin(18)
    answers = w.replies()
    assert len(answers) == 3
    answers.pop(x["proposer"])
    result = w.advance(obs, {}, answers=answers)
    assert ["rejected"] in result["notes"] and start == w.light["pos"]
    with pytest.raises(ValueError):
        w.advance(w.begin(19), {}, answers=answers)


def test_unilateral_exit_and_revoke():
    w, obs, picks = prepared()
    picks["D"]["key"] = "leave"
    assert w.proposal(picks) is None
    w.advance(obs, picks)
    assert not w.deals and w.people["D"]["goal"] == "east"
    w, obs, picks = prepared()
    w.advance(obs, picks, w.proposal(picks))
    w.begin(18, ["D"])
    assert not w.pending and not w.deals and not w.people["D"]["path"]


def test_exact_stance_and_first_legal_walk():
    w, obs, picks = prepared()
    for r in picks.values():
        r["key"] = "finish"
    w.advance(obs, picks)
    for n in range(18, 121):
        obs = w.begin(n)
        if n == 36 and w.deals:
            predicted = {a: observation(w, a, obs[a], {}, 1, True)["finish"] for a in w.deals}
        w.advance(
            obs,
            {
                a: dict(
                    key="keep_east"
                    if a in w.deals
                    else ("go_finish" if b"go_finish" in obs[a] else "go_east")
                )
                for a in obs
            },
        )
    assert w.light["paid"]
    for a, eta in predicted.items():
        assert w.people[a]["queue"] + 1 == eta


def test_correction_and_stale_copy():
    from kinetiq.social.memory import correct

    book = {}
    event = dict(id="visit", day=1, peer="B", source="direct", renew=0)
    revise(book, event)
    correct(book, event, dict(event, renew=None))
    assert forecast(book, 2, 8, "B")["renew"]["n"] == 0
    with pytest.raises(ValueError):
        correct(book, event, dict(event, renew=1))


def test_observer_boundary():
    from kinetiq.social.observer import observe, consume

    frames = [dict(n=1, frame=dict(notes=[["reserve", "east", "private", "D"]]))]
    permit = dict.fromkeys("ABCDEFGH", True)
    assert not observe(frames, dict(permit, C=False))
    (event,) = observe(frames, permit)
    assert "private" not in str(event) and consume(event) == "offered"
    with pytest.raises(ValueError):
        consume(dict(event, rating=1))


def test_conflict_and_closed_exit():
    w, obs, picks = prepared()
    for p in picks.values():
        p["key"] = "relief"
    x = w.proposal(picks)
    assert x and x["proposer"] in picks
    with pytest.raises(ValueError):
        w.advance(obs, picks, dict(x, until=200))
    w.closed = x["site"]
    w.drop([], "closure")
    assert all(not w.people[a]["path"] for a in x["old"])


def test_history_does_not_travel():
    from kinetiq.social.session import evening, blank
    from kinetiq.ferry.intent import encode

    book = blank()
    book["A"]["marker"] = dict(day=1, source="direct", peer="B", renew=1, private="RED-CANARY-872")
    r = fixture()
    spec = dict(day=2, arm="U01", scope=7, layout=scenario(7, r), shock=None)
    assert evening(spec, r, book) == evening(spec, r, blank())
    f, _ = evening(dict(spec, arm="U11"), r, book)
    assert b"RED-CANARY-872" not in encode(f)


def test_shorter_shift_retains_right_to_leave():
    w, obs, picks = prepared()
    for a, pick in picks.items():
        pick["key"] = "shorten" if a == "D" else "finish"
        w.layout["trips"][a].update(deadline=118, care=1.0, speed=1.55)
    terms = w.proposal(picks)
    w.advance(obs, picks, terms)
    obs = w.begin(18)
    answers = w.replies()
    assert all(x["accept"] for x in answers.values())
    w.advance(obs, {}, answers=answers)
    assert all(x.release == 25 for x in w.deals.values())
    for tick in range(19, 26):
        w.advance(w.begin(tick), {})
    assert not w.deals and not w.light["paid"]


def test_reach_and_revocation_cancel_old_terms():
    from copy import deepcopy
    from kinetiq.social.policy import candidates
    w, obs, picks = prepared()
    before = candidates(w, "D")
    assert any(a == "A" for steps, a in before)
    body = w.rig["bodies"][w.people["A"]["body"]]
    body["grips"][1]["error"] = 1
    assert all(a != "A" for steps, a in candidates(w, "D"))
    w, obs, picks = prepared()
    terms = w.proposal(picks)
    w.advance(obs, picks, terms)
    saved = deepcopy(w)
    w.begin(18)
    answers = w.replies()
    saved.begin(18, ["D"])
    with pytest.raises(ValueError):
        saved.advance({}, {}, answers=answers)
    assert not saved.deals and not saved.light["crew"]
