"""Turn route lines into a scored 48 hour corridor.

The view posts the lines. This module builds the band, fetches the
forecast, and scores each hour with the weather tables only.
"""

from datetime import datetime

from routing.corridor import corridor_points
from routing.risk import LABELS, score_stop
from spotter.band_weather import forecast_band


def parse_lines(body: dict) -> list[list[list[float]]]:
    """Read route lines from a JSON object.

    Input is the request body. Output is a list of lines, each a list
    of ``[longitude, latitude]`` pairs.
    Raises ``ValueError`` when ``lines`` is missing or a point is not
    two numbers.
    """
    if "lines" not in body:
        raise ValueError("missing lines")
    raw_lines = body["lines"]
    if not isinstance(raw_lines, list):
        raise ValueError("lines must be a list")

    lines: list[list[list[float]]] = []
    for raw_line in raw_lines:
        if not isinstance(raw_line, list):
            raise ValueError("each line must be a list")
        line: list[list[float]] = []
        for raw_point in raw_line:
            if not isinstance(raw_point, (list, tuple)) or len(raw_point) != 2:
                raise ValueError("each point must be longitude and latitude")
            line.append([float(raw_point[0]), float(raw_point[1])])
        lines.append(line)
    return lines


def corridor_payload(
    lines: list[list[list[float]]],
    now: datetime | None = None,
) -> dict:
    """Score the corridor for the next 48 hours.

    Input is the route lines and an optional clock.
    Output is ``hours`` and ``points``. Each point has longitude,
    latitude, and 48 level labels. Load is not used: the score is
    called with 0 pounds.
    """
    points = corridor_points(lines)
    hours, readings = forecast_band(points, now)
    scored = []
    for point, series in zip(points, readings, strict=True):
        levels = []
        for reading in series:
            # Load 0 keeps the 30,000 lb and 40,000 lb wind rules off.
            score = score_stop(
                reading["wind_mph"],
                reading["rain_in_per_hour"],
                reading["snow_in_per_hour"],
                0,
            )
            levels.append(LABELS[score.level])
        scored.append(
            {
                "longitude": point[0],
                "latitude": point[1],
                "levels": levels,
            }
        )
    return {
        "hours": [hour.isoformat() for hour in hours],
        "points": scored,
    }
