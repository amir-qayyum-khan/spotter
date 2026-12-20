"""Fetch 48 hours of wind, rain, and snow for many corridor points.

The browser does not call Open-Meteo. No API key is required.
``weather_at`` stays the one-point, one-hour lookup used by the search.
"""

import json
from datetime import datetime, timedelta, timezone
from urllib.parse import urlencode
from urllib.request import urlopen

from spotter.weather import FORECAST_URL, forecast_hour

# Open-Meteo accepts several coordinates in one request. Keep each
# request small enough for a URL and a short timeout.
BATCH_SIZE = 40
HOUR_COUNT = 48
FORECAST_DAYS = 3


def forecast_band(
    points: tuple[tuple[float, float], ...] | list[tuple[float, float]],
    now: datetime | None = None,
) -> tuple[tuple[datetime, ...], list[list[dict]]]:
    """Return the next 48 UTC hours and a reading for each point.

    Input is ``(longitude, latitude)`` points and an optional clock.
    Output is the hour list, then one list of readings per point.
    Each reading has ``wind_mph``, ``rain_in_per_hour``, and
    ``snow_in_per_hour``.

    Hour 0 is the current UTC hour. A missing hour or a null value
    raises ``LookupError``. Network failures raise the ``urllib`` error.
    """
    start = forecast_hour(now or datetime.now(timezone.utc))
    hours = tuple(start + timedelta(hours=offset) for offset in range(HOUR_COUNT))
    if not points:
        return hours, []

    readings: list[list[dict]] = []
    for index in range(0, len(points), BATCH_SIZE):
        batch = points[index : index + BATCH_SIZE]
        payloads = _fetch_batch(batch)
        for payload in payloads:
            readings.append([_reading_at(payload, hour) for hour in hours])
    return hours, readings


def _fetch_batch(
    points: tuple[tuple[float, float], ...] | list[tuple[float, float]],
) -> list[dict]:
    """Ask Open-Meteo for one batch of points.

    A single point comes back as one object. Several points come back
    as a list, in the same order as the request.
    """
    params = urlencode(
        {
            "latitude": ",".join(str(point[1]) for point in points),
            "longitude": ",".join(str(point[0]) for point in points),
            "hourly": "wind_speed_10m,rain,snowfall",
            "wind_speed_unit": "mph",
            "precipitation_unit": "inch",
            "timezone": "UTC",
            "forecast_days": FORECAST_DAYS,
        }
    )
    with urlopen(f"{FORECAST_URL}?{params}", timeout=20) as response:
        payload = json.load(response)
    if isinstance(payload, list):
        if len(payload) != len(points):
            raise LookupError("forecast batch size mismatch")
        return payload
    if len(points) != 1:
        raise LookupError("forecast batch size mismatch")
    return [payload]


def _reading_at(payload: dict, hour: datetime) -> dict:
    """Pick wind, rain, and snow for ``hour`` from one location payload."""
    hourly = payload.get("hourly", {})
    times = hourly.get("time", [])
    stamp = hour.strftime("%Y-%m-%dT%H:00")
    try:
        index = times.index(stamp)
    except ValueError:
        raise LookupError(f"no forecast for {stamp}") from None

    wind = hourly["wind_speed_10m"][index]
    rain = hourly["rain"][index]
    snow = hourly["snowfall"][index]
    if wind is None or rain is None or snow is None:
        raise LookupError(f"no forecast for {stamp}")
    return {
        "wind_mph": wind,
        "rain_in_per_hour": rain,
        "snow_in_per_hour": snow,
    }
