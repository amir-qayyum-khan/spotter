"""Checkpoint miles along one route.

The cycle inside every 50-mile block is mile 10, mile 25, and mile 50.
The next block starts at 50, 100, 150, and so on. ``score_stop`` scores
the weather at each of these miles.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class Checkpoint:
    """One stop on the route.

    ``mile`` is the distance from the origin.
    ``miles_owned`` is the road ahead of this stop, up to the next stop.
    The destination owns 0 miles. The previous stop already covers the
    road up to the destination, and the destination forecast is the
    arrival weather.
    """

    mile: float
    miles_owned: float


def checkpoint_miles(length_miles: float) -> tuple[Checkpoint, ...]:
    """Build the stops for a route of ``length_miles``.

    The first stop is mile 0. The cycle then places stops at 10, 25, and
    50 miles inside each 50-mile block. The destination is always the last
    stop. When the next cycle mile would pass the destination, the
    destination replaces that cycle mile.

    Each stop owns the miles from itself forward to the next stop.

    Raises ``ValueError`` when ``length_miles`` is negative.
    """
    if length_miles < 0:
        raise ValueError("length_miles must be zero or more")

    miles = [0.0]
    block_start = 0
    # Offsets from the start of the current 50-mile block.
    offsets = (10, 25, 50)
    while miles[-1] < length_miles:
        for offset in offsets:
            mile = block_start + offset
            # The destination takes the place of a cycle mile past the end.
            if mile >= length_miles:
                if miles[-1] != length_miles:
                    miles.append(float(length_miles))
                return _with_owned_miles(miles)
            miles.append(float(mile))
        block_start += 50

    return _with_owned_miles(miles)


def next_gap(miles_traveled: float, distance_remaining: float) -> float:
    """Return how far the next cut is, in miles.

    ``miles_traveled`` is how far this branch has already gone. The cycle
    gaps are 10, then 15, then 25 miles inside each 50-mile block. The
    cut is the smaller of that next gap and ``distance_remaining``.

    A finished branch passes ``distance_remaining`` of 0 and gets 0 back.
    A branch that is not sitting on a cycle mile aims at the next cycle
    mile. ``checkpoint_miles`` is unchanged. This reads the same stops.

    Raises ``ValueError`` when either distance is negative.
    """
    if miles_traveled < 0:
        raise ValueError("miles_traveled must be zero or more")
    if distance_remaining < 0:
        raise ValueError("distance_remaining must be zero or more")
    if distance_remaining == 0:
        return 0.0

    # The longest gap in the cycle is 25 miles. Looking 50 miles ahead
    # always includes the next cycle stop.
    stops = checkpoint_miles(miles_traveled + 50)
    next_mile = next(stop.mile for stop in stops if stop.mile > miles_traveled)
    cycle_gap = next_mile - miles_traveled
    return min(cycle_gap, distance_remaining)


def _with_owned_miles(miles: list[float]) -> tuple[Checkpoint, ...]:
    """Give each stop the gap ahead of it. The last stop gets 0."""
    stops = []
    for index, mile in enumerate(miles):
        if index + 1 < len(miles):
            gap = miles[index + 1] - mile
        else:
            gap = 0.0
        stops.append(Checkpoint(mile=mile, miles_owned=gap))
    return tuple(stops)
