"""Cut a truck road's line at a mile and compute the arrival time.

The line is ``[longitude, latitude]`` pairs, the same order
``truck_routes`` returns. This module does not call a routing service.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from math import asin, cos, radians, sin, sqrt

# Mean Earth radius in miles. Used only to compare segments of the drawing.
EARTH_RADIUS_MILES = 3958.7613


@dataclass(frozen=True)
class LineCut:
    """The kept piece of a road.

    ``point`` and each point in ``line`` are ``(longitude, latitude)``.
    ``eta`` is the arrival time at ``point``. ``fraction`` is the share
    of the road that was kept, from 0 to 1.
    """

    point: tuple[float, float]
    line: tuple[tuple[float, float], ...]
    eta: datetime
    fraction: float


def cut_line(
    line: list[list[float]] | tuple[tuple[float, float], ...],
    distance_miles: float,
    duration_seconds: float,
    keep_miles: float,
    departure: datetime,
) -> LineCut:
    """Keep the start of a road up to ``keep_miles``.

    Input is the drawn line, the road's reported miles and seconds, how
    many miles to keep, and the departure time.
    Output is the cut point, the shortened line, the arrival time, and
    the fraction kept.

    The cut is that fraction of the way along the drawing. A request
    past the end keeps the whole line. A road of 0 miles stays on its
    first point at the departure time.

    Raises ``ValueError`` when the line is empty or a distance or
    duration is negative.
    """
    if not line:
        raise ValueError("line must contain at least one point")
    if distance_miles < 0 or duration_seconds < 0 or keep_miles < 0:
        raise ValueError("distances and duration must be zero or more")

    points = tuple((float(point[0]), float(point[1])) for point in line)
    # Reported miles set the fraction. The drawing is only used to place the point.
    if distance_miles == 0 or keep_miles == 0:
        fraction = 0.0
    else:
        fraction = min(1.0, keep_miles / distance_miles)

    eta = departure + timedelta(seconds=fraction * duration_seconds)
    point, kept = _point_at_fraction(points, fraction)
    return LineCut(point=point, line=kept, eta=eta, fraction=fraction)


def _point_at_fraction(
    points: tuple[tuple[float, float], ...],
    fraction: float,
) -> tuple[tuple[float, float], tuple[tuple[float, float], ...]]:
    """Return the point that is ``fraction`` of the way along the drawing.

    A straight segment is split in longitude and latitude. Route points
    are close together, so that split stays on the road.
    """
    if fraction <= 0 or len(points) == 1:
        return points[0], (points[0],)

    segment_miles = [
        _miles(points[index], points[index + 1]) for index in range(len(points) - 1)
    ]
    drawn = sum(segment_miles)
    if drawn == 0 or fraction >= 1:
        return points[-1], points

    target = fraction * drawn
    walked = 0.0
    kept = [points[0]]
    for index, segment in enumerate(segment_miles):
        end = points[index + 1]
        if walked + segment < target:
            walked += segment
            kept.append(end)
            continue
        # Land inside this segment. A zero-length segment has no room to split.
        if segment == 0:
            kept.append(end)
            return end, tuple(kept)
        share = (target - walked) / segment
        start = points[index]
        point = (
            start[0] + (end[0] - start[0]) * share,
            start[1] + (end[1] - start[1]) * share,
        )
        kept.append(point)
        return point, tuple(kept)

    return points[-1], points


def _miles(start: tuple[float, float], end: tuple[float, float]) -> float:
    """Miles between two ``(longitude, latitude)`` points on a sphere."""
    lon1, lat1 = start
    lon2, lat2 = end
    lat1_rad = radians(lat1)
    lat2_rad = radians(lat2)
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    haversine = sin(dlat / 2) ** 2 + cos(lat1_rad) * cos(lat2_rad) * sin(dlon / 2) ** 2
    return 2 * EARTH_RADIUS_MILES * asin(sqrt(haversine))
