"""Time-expanded departure and approach paths in the local east/north plane."""

from math import dist
from kinetiq.crossing.engine import swept, walk


def vacate(start, lamp, seat, pace):
    target = [lamp[0] + (2 * seat - 1) * 2.1, start[1]]
    next_pos = walk(start, target, pace)
    if swept(start, next_pos, lamp, lamp) < 0.87 or dist(start, next_pos) < 0.6:
        raise ValueError("No lateral foothold")
    return next_pos
