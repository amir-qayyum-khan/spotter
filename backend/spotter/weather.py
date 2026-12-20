"""Fetch wind, rain, and snow for one point at one hour.

Django calls ``weather_at``. The browser does not call Open-Meteo.
No API key is required. The numbers are miles per hour and inches per
hour, which matches the risk tables. This module does not score a stop.
"""

import json
from datetime import datetime, timezone
from urllib.parse import urlencode
from urllib.request import urlopen

FORECAST_URL = "https://api.open-meteo.com/v1/forecast"


def weather_at(latitude: float, longitude: float, arrival: datetime) -> dict:
    """Return the forecast for the clock hour of ``arrival``.

    Input is a latitude, a longitude, and the arrival time.
    Output is a dict with ``wind_mph``, ``rain_in_per_hour``, and
    ``snow_in_per_hour``.

    The arrival is floored to the clock hour. A timezone-aware time is
    converted to UTC first. A naive time is treated as UTC.

    Raises ``LookupError`` when that hour is missing or a value is null.
    Network failures raise the ``urllib`` error from the request.
    """
    hour = forecast_hour(arrival)
    params = urlencode(
        {
            "latitude": latitude,
            "longitude": longitude,
            "hourly": "wind_speed_10m,rain,snowfall",
            "wind_speed_unit": "mph",
            "precipitation_unit": "inch",
            "timezone": "UTC",
        }
    )
    with urlopen(f"{FORECAST_URL}?{params}", timeout=5) as response:
        payload = json.load(response)
    return reading_at(payload, hour)


def forecast_hour(arrival: datetime) -> datetime:
    """Floor ``arrival`` to the UTC clock hour used in the forecast."""
    if arrival.tzinfo is None:
        aware = arrival.replace(tzinfo=timezone.utc)
    else:
        aware = arrival.astimezone(timezone.utc)
    return aware.replace(minute=0, second=0, microsecond=0)


def reading_at(payload: dict, hour: datetime) -> dict:
    """Pick wind, rain, and snow for ``hour`` from a forecast payload.

    ``hour`` must be timezone-aware UTC, already floored.
    A missing hour or a null value raises ``LookupError``.
    """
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
    # A null is a hole in the forecast, not calm weather.
    if wind is None or rain is None or snow is None:
        raise LookupError(f"no forecast for {stamp}")
    return {
        "wind_mph": wind,
        "rain_in_per_hour": rain,
        "snow_in_per_hour": snow,
    }
