"""Build the weather-band points around a set of route lines.

Each line is ``[longitude, latitude]`` pairs. This module does not
fetch weather and does not score a point.
"""

from math import asin, cos, hypot, radians, sin, sqrt

# Mean Earth radius in miles, same sphere the line cut uses.
EARTH_RADIUS_MILES = 3958.7613
# Sample the road this often. Offsets sit this far to each side.
SAMPLE_MILES = 25
OFFSET_MILES = 20
# Nearby samples from overlapping routes share one forecast.
DEDUP_DECIMALS = 2


def corridor_points(
    lines: list[list[list[float]]] | tuple[tuple[tuple[float, float], ...], ...],
) -> tuple[tuple[float, float], ...]:
    """Return band points for every route line.

    Input is the route lines, each a sequence of ``[longitude, latitude]``.
    Output is unique ``(longitude, latitude)`` points: samples along each
    road, plus a point offset to either side of the heading.

    An empty line is skipped. A line with one point still yields that
    point and its two offsets.
    """
    seen: set[tuple[float, float]] = set()
    points: list[tuple[float, float]] = []
    for line in lines:
        for point in _band_for_line(line):
            key = (round(point[0], DEDUP_DECIMALS), round(point[1], DEDUP_DECIMALS))
            if key in seen:
                continue
            seen.add(key)
            points.append(point)
    return tuple(points)


def _band_for_line(
    line: list[list[float]] | tuple[tuple[float, float], ...],
) -> list[tuple[float, float]]:
    """Sample one road and offset each sample left and right."""
    samples = _samples(line)
    band: list[tuple[float, float]] = []
    for point, heading in samples:
        band.append(point)
        band.append(_offset(point, heading, OFFSET_MILES))
        band.append(_offset(point, heading, -OFFSET_MILES))
    return band


def _samples(
    line: list[list[float]] | tuple[tuple[float, float], ...],
) -> list[tuple[tuple[float, float], tuple[float, float]]]:
    """Walk the drawing and keep a point every ``SAMPLE_MILES``.

    Each sample also carries a heading as ``(east_miles, north_miles)``.
    The destination is kept even when it does not land on the grid.
    """
    if not line:
        return []
    points = tuple((float(item[0]), float(item[1])) for item in line)
    if len(points) == 1:
        return [(points[0], (1.0, 0.0))]

    samples = [(points[0], _heading(points[0], points[1]))]
    traveled = 0.0
    next_at = SAMPLE_MILES
    last_heading = samples[0][1]
    for index in range(len(points) - 1):
        start = points[index]
        end = points[index + 1]
        segment = _miles(start, end)
        if segment == 0:
            continue
        last_heading = _heading(start, end)
        while traveled + segment >= next_at:
            share = (next_at - traveled) / segment
            point = (
                start[0] + (end[0] - start[0]) * share,
                start[1] + (end[1] - start[1]) * share,
            )
            samples.append((point, last_heading))
            next_at += SAMPLE_MILES
        traveled += segment

    if samples[-1][0] != points[-1]:
        samples.append((points[-1], last_heading))
    return samples


def _heading(
    start: tuple[float, float],
    end: tuple[float, float],
) -> tuple[float, float]:
    """Heading from start to end as east and north miles.

    A zero-length step faces east so the offsets still have a side.
    """
    lat = (start[1] + end[1]) / 2
    east = (end[0] - start[0]) * _miles_per_degree_lon(lat)
    north = (end[1] - start[1]) * 69.0
    if east == 0 and north == 0:
        return (1.0, 0.0)
    return (east, north)


def _offset(
    point: tuple[float, float],
    heading: tuple[float, float],
    miles: float,
) -> tuple[float, float]:
    """Move ``miles`` perpendicular to ``heading``.

    Positive miles is left of the heading. Negative miles is right.
    """
    east, north = heading
    length = hypot(east, north)
    # Left of (east, north) is (-north, east).
    left_east = -north / length
    left_north = east / length
    lat = point[1] + (left_north * miles) / 69.0
    lon = point[0] + (left_east * miles) / _miles_per_degree_lon(point[1])
    return (lon, lat)


def _miles_per_degree_lon(latitude: float) -> float:
    """Miles in one degree of longitude at this latitude."""
    return max(1.0, 69.0 * cos(radians(latitude)))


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
