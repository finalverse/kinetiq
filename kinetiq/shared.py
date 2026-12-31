"""The First Shared Load. Two adults who may never have worked together.

A litter with four grips goes from a rack along a street, over a gap, down onto
a deck that moves, and into a cradle. What a rehearsal can change is physical:
the two step lengths draw together and a wrong grip height is corrected while
the litter stands on its legs. There is no bonus for knowing each other.
Metres, seconds, kilograms, newtons. The bodies are synthetic.
"""

from dataclasses import dataclass
from functools import lru_cache
from importlib.resources import files
import json
import math
import random

G = 9.81
SPAN = 1.7  # between the two pairs of hands
FRAME = 6.0  # the empty litter
DT = 0.02
GANGWAY = 0.92
CONDITIONS = ("strangers", "rehearsal", "pause", "familiar", "home_method")
SEEDS = range(401, 449)
DEVELOPMENT = range(361, 385)
# The two streets of the study world, as length and steepest grade.
PLACES = ((60.0, 0.02), (75.1, 0.078))
# Two ways of walking with a load, and how much each spares the arms.
METHODS = {"fore_and_aft": dict(stride=1.0, soften=0.45), "short_switch": dict(stride=0.84, soften=0.6)}
RULES = dict(
    pace=0.86,  # metres per second on the flat
    entrain=0.55,  # rad/s, pull of one gait on the other through the poles
    wander=0.12,  # rad per root second
    learn=0.055,  # share of the step difference closed in one shared step
    feel=0.006,  # how well a hand can tell a height difference
    slosh=1.75,  # hertz, first mode of an open pot 0.3 m across, close to a walking step
    damping=0.07,
    calm=0.7,  # share of the freeboard at which carriers slow down
    stroke=0.07,  # height an elbow can still give while loaded
    practice=(3, 9),  # short lifts, steps in each
    history=240,  # steps a familiar pair has already shared
)


@lru_cache
def bodies():
    rows = json.loads(files("kinetiq").joinpath("carriers.json").read_text("utf8"))["bodies"]
    if len({(r["leg"], r["across"], r["arm"], r["height"]) for r in rows}) != len(rows):
        raise ValueError("Two carriers share a body")
    return rows


def stride(body):
    """The longest step that drops the hips by no more than 55 mm."""
    leg = body["leg"]
    return 2 * math.sqrt(leg * leg - (leg - 0.055) ** 2)


def capacity(body):
    """What two hands can hold for a minute, in kilograms at one end."""
    return 2 * 0.42 * body["grip_n"] / G


@dataclass(frozen=True)
class Task:
    """Everything that is drawn before a condition is known."""

    seed: int
    load: int
    pair: tuple
    kilograms: float
    brim: float  # tilt of the surface that runs over the edge, zero for a closed load
    street: float
    slope: float
    gap: float
    deck: tuple
    offset: float
    reserve: tuple
    due: float
    appointment: tuple
    hard: tuple
    travel: tuple
    willing: tuple
    bystanders: tuple


def task(seed, load):
    if type(seed) is not int or seed < 1 or load not in (0, 1):
        raise ValueError("Unknown trial")
    r = random.Random(13_000_000 + 2 * seed + load)
    here, there = r.sample(range(6), 1)[0], 6 + r.sample(range(6), 1)[0]
    pair = (here, there) if r.random() < 0.5 else (there, here)
    limit = min(capacity(bodies()[i]) for i in pair)
    heavy = load == 1
    street, slope = r.choice(PLACES)
    nominal = street / RULES["pace"] + 30
    due = nominal + r.uniform(20, 95)
    travel = tuple(r.uniform(15, 60) for _ in pair)
    return Task(
        seed,
        load,
        pair,
        round(r.uniform(1.2, 2.0) * limit if heavy else r.uniform(0.35, 0.8) * limit, 2),
        0.0 if heavy else round(r.uniform(0.11, 0.2), 3),
        street,
        slope * r.choice((-1, 1)),
        round(r.uniform(0.25, 0.6), 3),
        (round(r.uniform(0.02, 0.07), 3), round(r.uniform(3.2, 5.5), 2), round(r.uniform(0, 6.283), 3)),
        round(r.gauss(0, 0.045), 4),
        tuple(round(r.uniform(0.45, 1.0), 3) for _ in pair),
        round(due, 1),
        tuple(round(nominal + t + r.uniform(5, 150), 1) for t in travel),
        tuple(r.randrange(4) == 0 for _ in pair),
        tuple(round(t, 1) for t in travel),
        tuple(r.randrange(14) != 0 for _ in pair),
        tuple(sorted(round(r.uniform(0, nominal + 60), 1) for _ in range(r.randint(1, 5)))),
    )


class Pair:
    """The physical state that work together can change, and nothing else."""

    def __init__(self, t, stubborn=None):
        self.t, self.rows = t, [bodies()[i] for i in t.pair]
        self.method = ["fore_and_aft" if i < 6 else "short_switch" for i in t.pair]
        self.step = [stride(b) * METHODS[m]["stride"] * 0.92 for b, m in zip(self.rows, self.method)]
        self.most = [stride(b) for b in self.rows]
        self.stubborn = stubborn
        self.offset = t.offset + 0.12 * (self.rows[0]["shoulder"] - self.rows[1]["shoulder"])
        self.reserve = list(t.reserve)
        self.dice = random.Random(f"gait/{t.seed}/{t.load}")
        self.phase = [self.dice.uniform(0, 6.283), self.dice.uniform(0, 6.283)]
        self.effort = [0.0, 0.0]
        self.shared = 0

    def learn(self, steps=1):
        for _ in range(steps):
            a, b = self.step
            for i, other in ((0, b), (1, a)):
                if i != self.stubborn:
                    self.step[i] = min(self.most[i], self.step[i] + RULES["learn"] * (other - self.step[i]))
            self.shared += 1

    def regrip(self):
        """Only while the litter stands on its own legs. A hand feels the difference and halves it."""
        share = 0.5 if self.stubborn is None else 0.25
        self.offset = self.offset * (1 - share) + self.dice.gauss(0, RULES["feel"])

    def rest(self, seconds):
        self.reserve = [min(1.0, r + seconds / 150) for r in self.reserve]

    def work(self, i, newtons, dt):
        """A hand at 42 percent of its strength lasts about 80 seconds. Well below that it recovers."""
        hold = 0.42 * self.rows[i]["grip_n"]
        x = newtons / hold
        self.reserve[i] = min(1.0, self.reserve[i] - dt * ((x - 0.8) / 16 if x > 0.8 else (x - 0.8) / 150))
        self.effort[i] += newtons * dt


def held(pair, seconds, kilograms):
    """Stand under the load. It goes onto its legs before a hand would open."""
    t, stops, dropped = 0.0, 0, 0
    while seconds > 1e-9:
        if min(pair.reserve) < 0.12:
            pair.rest(14)
            pair.regrip()
            t, stops = t + 20, stops + 1
        for i in (0, 1):
            pair.work(i, kilograms * G / 4, 0.1)
        dropped += min(pair.reserve) <= 0
        t += 0.1
        seconds -= 0.1
    return t, stops, dropped


def landing(body, end):
    """Fastest step down after which half a second and a forefoot are enough to stand still."""
    high = (body["mass"] * body["centre"] + end * 0.8) / (body["mass"] + end)
    return G * 0.5 * body["forefoot"] / high


def width(pair):
    """Widest point of either carrier with both poles in the hands."""
    return max(max(b["across"] + 0.12, 0.56) + 0.13 for b in pair.rows)


def carry(pair, kilograms, metres, slope, begin, trace=None, brim=0.0):
    """Walk a distance. Returns seconds, stops, whether something spilled and the worst tilt."""
    t, x, stops, worst, careful, counted, dropped = 0.0, 0.0, 0, 0.0, 0.0, 0, 0
    spilled = False
    w = 2 * math.pi
    surface, swing, own, pace = 0.0, 0.0, w * RULES["slosh"], RULES["pace"]
    while x < metres:
        if min(pair.reserve) < 0.12:
            # Put it down before a hand opens. The legs take the load first.
            stops += 1
            t += 3
            pair.rest(14)
            t += 14
            pair.regrip()
            t += 3
            if stops > 12:
                return dict(seconds=t, stops=stops, spilled=spilled, tilt=worst, dropped=dropped, gave_up=True)
        # Somebody sees the surface near the edge, calls it, and both slow within a step.
        want = RULES["pace"] * (0.62 if 0 < careful < 2.0 else 1.0) * (0.88 if slope > 0.05 else 0.94 if slope < -0.05 else 1.0)
        pace += (want - pace) * DT / 0.4
        careful = max(0.0, careful - DT)
        rate = [w * pace / s for s in pair.step]
        pull = RULES["entrain"] * math.sin(pair.phase[1] - pair.phase[0])
        noise = RULES["wander"] * math.sqrt(DT)
        pair.phase[0] += DT * (rate[0] + pull) + pair.dice.gauss(0, noise)
        pair.phase[1] += DT * (rate[1] - pull) + pair.dice.gauss(0, noise)
        lift = []
        for i in (0, 1):
            b, m = pair.rows[i], METHODS[pair.method[i]]
            # Hips over a stiff leg rise and fall by step squared over eight legs.
            rise = (1 - m["soften"]) * pair.step[i] ** 2 / (8 * b["leg"]) * math.cos(pair.phase[i])
            lift.append((rise, -rise * rate[i] ** 2))
        # The lower carrier on a slope raises the poles as far as an elbow gives.
        lean = slope * SPAN
        lean -= math.copysign(min(abs(lean), RULES["stroke"]), lean)
        tilt = (lift[0][0] - lift[1][0] + pair.offset + lean) / SPAN
        worst = max(worst, abs(tilt))
        if brim:
            # The surface wants to stay level and rings at its own frequency.
            swing += DT * (own * own * (tilt - surface) - 2 * RULES["damping"] * own * swing)
            surface += DT * swing
            spilled |= abs(surface) > brim
            if abs(surface) > RULES["calm"] * brim:
                careful = 2.5 if careful == 0 else max(careful, 1.5)
        for i in (0, 1):
            end = kilograms * (G / 2 + lift[i][1] / 3 + lift[1 - i][1] / 6)
            # The lower end of a tilted load is the heavier one.
            end *= 1 + (0.9 if i else -0.9) * tilt
            pair.work(i, end / 2, DT)
        dropped += min(pair.reserve) <= 0
        x += pace * DT
        t += DT
        done = int(x / (sum(pair.step) / 2))
        if done > counted:
            counted = done
            pair.learn()
        if trace is not None:
            trace.append((round(begin + t, 3), "hands", [v[0] for v in lift], tilt, x))
    return dict(seconds=t, stops=stops, spilled=spilled, tilt=worst, dropped=dropped, gave_up=False)


def answers(t, plan):
    """Each carrier answers alone, from their own body and their own next appointment."""
    out = []
    for i in (0, 1):
        body = bodies()[t.pair[i]]
        if not t.willing[i]:
            out.append("no")
        elif t.kilograms / 2 + FRAME / 2 > 1.05 * capacity(body):
            out.append("too heavy")
        elif t.hard[i] and plan + t.travel[i] > t.appointment[i]:
            out.append("no time")
        else:
            out.append("yes")
    return out


def practice_seconds():
    lifts, steps = RULES["practice"]
    return lifts * (4 + steps * 0.55 + 3)


def trial(seed, load, condition, trace=None):
    if condition not in CONDITIONS:
        raise ValueError("Unknown condition")
    t = task(seed, load)
    newcomer = next(i for i, b in enumerate(t.pair) if b >= 6)
    pair = Pair(t, newcomer if condition == "home_method" else None)
    before = practice_seconds() if condition in ("rehearsal", "pause", "home_method") else 0.0
    nominal = 4 + before + t.street / RULES["pace"] + 24
    vote = answers(t, nominal)
    out = dict(seed=seed, load=load, condition=condition, pair=list(t.pair), kilograms=t.kilograms, answers=vote)
    if vote != ["yes", "yes"]:
        # The litter never leaves the rack. A refusal is a result.
        return out | dict(outcome="refused", installed=False, timely=False, stops=0, spilled=False, seconds=4.0, effort=[0, 0], waiting=0.0, late=[0.0, 0.0], unsupported=0, clear=None, tilt=0.0, step_gap=round(abs(pair.step[0] - pair.step[1]), 4), offset=round(pair.offset, 4))
    now = 4.0
    if condition == "familiar":
        pair.learn(RULES["history"])
        for _ in range(5):
            pair.regrip()
    if condition in ("rehearsal", "home_method"):
        lifts, steps = RULES["practice"]
        for _ in range(lifts):
            for i in (0, 1):
                for _ in range(steps):
                    pair.work(i, FRAME * G / 4, 0.55)
            pair.learn(steps)
            pair.regrip()
    if condition == "pause":
        pair.rest(before)
    now += before
    total = t.kilograms + FRAME
    first = dict(step_gap=round(abs(pair.step[0] - pair.step[1]), 4), offset=round(pair.offset, 4))
    if trace is not None:
        trace.append((round(now, 3), "legs", [0, 0], 0.0, 0.0))
    now += 3
    walk = carry(pair, total, t.street, t.slope, now, trace, t.brim)
    now += walk["seconds"]
    # The gap. One foot of each carrier stays down. A gap longer than a loaded
    # step is crossed by resting the litter on both edges.
    reach = min(pair.step) * 1.18 - 0.1
    bridged = t.gap > reach
    stops, dropped = walk["stops"] + int(bridged), walk["dropped"]
    extra = held(pair, 2.5, total)
    now += extra[0] + (6.5 if bridged else 0)
    # The deck. They wait on the quay until it is near level, then step down no
    # faster than both of them can stand up to.
    a, period, phase = t.deck
    waited = 0.0
    while abs(a * math.sin(2 * math.pi * (now + waited) / period + phase)) > 0.6 * a:
        waited += 0.1
    speed = min(RULES["pace"], *(landing(b, total / 2) for b in pair.rows))
    down = held(pair, waited + 2 * SPAN / speed, total)
    now += down[0]
    deck_tilt = 0.4 * a / SPAN + abs(pair.offset) / SPAN
    spilled = walk["spilled"] or 0 < t.brim < deck_tilt
    # The cradle has four pins. Every correction halves what is left.
    tries = 1 + max(0, math.ceil(math.log2(max(abs(pair.offset), 1e-6) / 0.008)))
    pins = held(pair, 2.0 * tries, total)
    now += pins[0] + 2
    stops += extra[1] + down[1] + pins[1]
    dropped += extra[2] + down[2] + pins[2]
    clear = round(GANGWAY - width(pair), 3)
    seated = not walk["gave_up"] and clear > 0 and not dropped
    if trace is not None:
        trace.append((round(now, 3), "cradle", [0, 0], 0.0, t.street))
    late = [round(max(0.0, now + x - y), 1) for x, y in zip(t.travel, t.appointment)]
    return out | dict(
        outcome="spilled" if spilled else "seated" if seated else "gave up",
        installed=seated and not spilled,
        timely=seated and not spilled and now <= t.due,
        stops=stops,
        spilled=spilled,
        seconds=round(now, 1),
        effort=[round(e / 1000, 2) for e in pair.effort],
        waiting=round(sum(max(0.0, now - max(4.0, b)) for b in t.bystanders), 1),
        late=late,
        unsupported=dropped,
        clear=clear,
        tilt=round(walk["tilt"], 4),
        **first,
    )


def contact(directory, seeds, every=5):
    """Put the skinned hands of both carriers on the poles for every sampled frame of real trials.

    Hips rise and fall with the gait, the poles with the load, and the arm has to
    make up the difference. Distances are taken on the skin, not on a proxy.
    """
    import numpy as np

    from .grasp import SIDES, Arm, distance, people

    arms = [[Arm(b, s) for s in SIDES] for b in people(directory)]
    drops = [[a.hang(abs(0.28 - abs(a.body.rest[f"{a.side}_arm"][0]))) for a in pair] for pair in arms]
    gaps, slips, wrists, short, frames, used, hanging = [], [], [], 0, 0, set(), 0
    for seed in seeds:
        for load in (0, 1):
            t, trace = task(seed, load), []
            trial(seed, load, "strangers", trace)
            method = [METHODS["fore_and_aft" if i < 6 else "short_switch"] for i in t.pair]
            before = {}
            for now, holder, lift, tilt, x in trace[:: every]:
                if holder != "hands":
                    before = {}
                    continue
                frames += 1
                for seat, index in enumerate(t.pair):
                    used.add(index)
                    give = 0.03 + (min(abs(t.slope) * SPAN, RULES["stroke"]) if (t.slope > 0) == (seat == 1) else 0)
                    hips = lift[seat] / (1 - method[seat]["soften"])
                    for k, side in enumerate(SIDES):
                        arm = arms[index][k]
                        shoulder = arm.body.rest[f"{side}_arm"] + [0, hips, 0]
                        still = arm.body.rest[f"{side}_arm"]
                        pole = np.array([arm.sign * 0.28, still[1] - drops[index][k] + give + lift[seat], still[2] + 0.02])
                        line = np.array([0.0, tilt, 1.0])
                        pose = arm.solve(shoulder, pole, line)
                        skin = arm.surface(pose)
                        gaps.append(np.abs(distance(skin, pole, line)))
                        short += pose["short"] > 1e-6
                        wrists.append(pose["wrist_bend"])
                        # Where the skin sits along and around the pole, in the frame of the pole.
                        a = line / np.linalg.norm(line)
                        up = np.array([0.0, 1.0, 0.0]) - a * a[1]
                        up /= np.linalg.norm(up)
                        mark = np.stack([(skin - pole) @ v for v in (a, up, np.cross(a, up))], 1)
                        old = before.get((seat, k))
                        if old is not None:
                            slips.append(float(np.abs(mark[:, 0] - old[:, 0]).max()))
                            hanging = max(hanging, float(np.linalg.norm(mark - old, axis=1).max()))
                        before[seat, k] = mark
    gaps = np.concatenate(gaps) * 1000
    return dict(
        bodies=len(used),
        trials=2 * len(seeds),
        frames=frames,
        samples=len(gaps),
        palm_mm=dict(p50=round(float(np.percentile(gaps, 50)), 3), p95=round(float(np.percentile(gaps, 95)), 3), max=round(float(gaps.max()), 3)),
        slide_along_pole_mm=round(max(slips) * 1000, 4),
        roll_about_pole_mm_per_frame=round(hanging * 1000, 3),
        arm_too_short=int(short),
        wrist_bend_deg=round(max(wrists), 1),
        seconds_between_frames=every * DT,
        surface="linear blend skinning of the private runtime meshes, evaluated on the CPU",
    )


def study(seeds=SEEDS):
    return [trial(s, load, c) for s in seeds for load in (0, 1) for c in CONDITIONS]


def summary(rows, draws=10_000):
    """Whole seeds are resampled. Both loads of a seed stay together."""
    by = {c: {} for c in CONDITIONS}
    for r in rows:
        by[r["condition"]].setdefault(r["seed"], []).append(r)
    seeds = sorted(by["pause"])
    mean = lambda c, f: sum(f(r) for s in seeds for r in by[c][s]) / sum(len(by[c][s]) for s in seeds)
    dice = random.Random(20261231)
    picks = [dice.choices(range(len(seeds)), k=len(seeds)) for _ in range(draws)]

    def contrast(a, b, f):
        d = [sum(f(x) for x in by[a][s]) / 2 - sum(f(x) for x in by[b][s]) / 2 for s in seeds]
        v = sorted(sum(d[i] for i in p) / len(p) for p in picks)
        return [round(x, 4) for x in (sum(d) / len(d), v[int(0.025 * draws)], v[int(0.975 * draws) - 1])]

    timely = lambda r: float(r["timely"])
    table = {
        c: dict(
            timely=round(mean(c, timely), 4),
            installed=round(mean(c, lambda r: r["installed"]), 4),
            refused=sum(r["outcome"] == "refused" for s in seeds for r in by[c][s]),
            spilled=sum(r["spilled"] for s in seeds for r in by[c][s]),
            stops=round(mean(c, lambda r: r["stops"]), 3),
            seconds=round(mean(c, lambda r: r["seconds"]), 1),
            effort_kns=round(mean(c, lambda r: sum(r["effort"])), 2),
            bystander_seconds=round(mean(c, lambda r: r["waiting"]), 1),
            late_seconds=round(mean(c, lambda r: sum(r["late"])), 1),
            late_people=sum(x > 0 for s in seeds for r in by[c][s] for x in r["late"]),
        )
        for c in CONDITIONS
    }
    return dict(
        trials=len(rows),
        seeds=[seeds[0], seeds[-1]],
        conditions=table,
        primary=dict(name="rehearsal minus equal pause, timely safe installation", estimate=contrast("rehearsal", "pause", timely)),
        secondary={f"{a} minus {b}": contrast(a, b, timely) for a, b in (("rehearsal", "strangers"), ("familiar", "rehearsal"), ("home_method", "rehearsal"), ("pause", "strangers"))},
        by_load={
            name: {c: round(sum(r["timely"] for s in seeds for r in by[c][s] if r["load"] == k) / len(seeds), 4) for c in CONDITIONS}
            for k, name in enumerate(("open and light", "heavy"))
        },
    )


if __name__ == "__main__":
    import sys

    if sys.argv[1:2] == ["contact"]:
        print(json.dumps(contact(sys.argv[2], SEEDS), indent=2))
    else:
        print(json.dumps(summary(study(DEVELOPMENT if sys.argv[1:] == ["development"] else SEEDS)), indent=2))
