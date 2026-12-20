"""Fetch truck roads from OpenRouteService.

Django calls ``truck_routes``. The browser does not call OpenRouteService.
The API key is read from ``ORS_API_KEY``, ``OPENROUTESERVICE_API_KEY``, or
``OPEN_ROUTE_SERVICE_API_KEY`` (first non-empty wins).
"""

import json
import logging
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

logger = logging.getLogger(__name__)

# api.openrouteservice.org was shut down. Directions now live under api.heigit.org.
ROUTE_URL = "https://api.heigit.org/openrouteservice/v2/directions/driving-hgv/geojson"
# OpenRouteService measures truck weight in metric tons. One metric ton is 2204.6 lb.
POUNDS_PER_METRIC_TON = 2204.6
METERS_PER_MILE = 1609.344

# Hosts and dashboards use several names for the same key.
_ORS_ENV_NAMES = (
    "ORS_API_KEY",
    "OPENROUTESERVICE_API_KEY",
    "OPEN_ROUTE_SERVICE_API_KEY",
)


def ors_api_key() -> str:
    """Return the first non-empty OpenRouteService API key from the environment."""
    for name in _ORS_ENV_NAMES:
        value = os.environ.get(name, "").strip()
        if value:
            return value
    return ""


def truck_routes(
    origin_lon: float,
    origin_lat: float,
    destination_lon: float,
    destination_lat: float,
    load_lb: float,
) -> list[dict]:
    """Return up to three truck roads between two points.

    Input is the origin and destination as longitude then latitude, plus
    the load in pounds.
    Output is a list of dicts with ``line``, ``distance_miles``, and
    ``duration_seconds``. ``line`` is ``[longitude, latitude]`` pairs.
    A short trip may return fewer than three roads.

    Raises ``ValueError`` when the load is negative.
    Raises ``RuntimeError`` when ``ORS_API_KEY`` is missing or the
    service rejects the request.
    """
    if load_lb < 0:
        raise ValueError("load_lb must be zero or more")
    key = ors_api_key()
    if not key:
        names = ", ".join(_ORS_ENV_NAMES)
        logger.error("OpenRouteService key missing; set one of: %s", names)
        raise RuntimeError("OpenRouteService API key is not configured")

    try:
        return _fetch_routes(
            key,
            _request_body(
                origin_lon,
                origin_lat,
                destination_lon,
                destination_lat,
                load_lb,
            ),
        )
    except HTTPError as error:
        detail = error.read().decode("utf-8", errors="replace")
        # Alternative routes are refused when the trip is longer than 100 km.
        if error.code == 400 and "alternative" in detail.lower():
            return _preference_routes(
                key,
                origin_lon,
                origin_lat,
                destination_lon,
                destination_lat,
                load_lb,
            )
        logger.warning(
            "OpenRouteService HTTP %s: %s",
            error.code,
            _safe_upstream_detail(detail),
        )
        raise RuntimeError(
            f"OpenRouteService returned {error.code}: {_safe_upstream_detail(detail)}"
        ) from error
    except (URLError, TimeoutError) as error:
        logger.warning("OpenRouteService network failure: %s", error)
        raise RuntimeError("OpenRouteService is unavailable") from error


def routes_from_geojson(payload: dict) -> list[dict]:
    """Read distance, duration, and the line from a directions response.

    Distance in the response is meters. Duration is seconds.
    """
    routes = []
    for feature in payload.get("features", []):
        summary = feature["properties"]["summary"]
        routes.append(
            {
                "line": feature["geometry"]["coordinates"],
                "distance_miles": summary["distance"] / METERS_PER_MILE,
                "duration_seconds": summary["duration"],
            }
        )
    return routes


def _auth_headers(key: str) -> dict[str, str]:
    """Headers HeiGIT expects for POST directions."""
    authorization = key if key.lower().startswith("bearer ") else key
    return {
        "Authorization": authorization,
        "Content-Type": "application/json",
        "Accept": "application/geo+json, application/json",
        "User-Agent": "SpotterAssessment/1.0 (Django proxy)",
    }


def _safe_upstream_detail(detail: str, limit: int = 240) -> str:
    """Trim upstream error text for logs and client-safe error messages."""
    cleaned = " ".join(detail.split())
    if len(cleaned) <= limit:
        return cleaned
    return cleaned[: limit - 3] + "..."


def _fetch_routes(key: str, body: dict) -> list[dict]:
    """POST one directions body and return the parsed roads."""
    request = Request(
        ROUTE_URL,
        data=json.dumps(body).encode(),
        headers=_auth_headers(key),
        method="POST",
    )
    # Long truck routes can take more than a few seconds to compute.
    with urlopen(request, timeout=60) as response:
        payload = json.load(response)
    return routes_from_geojson(payload)


def _preference_routes(
    key: str,
    origin_lon: float,
    origin_lat: float,
    destination_lon: float,
    destination_lat: float,
    load_lb: float,
) -> list[dict]:
    """Ask for up to three roads with different routing preferences.

    Used when the trip is too long for the alternative-routes option.
    Duplicate lines are dropped.
    """
    found: list[dict] = []
    seen: set[tuple] = set()
    last_error: Exception | None = None
    for preference in ("recommended", "fastest", "shortest"):
        body = _request_body(
            origin_lon,
            origin_lat,
            destination_lon,
            destination_lat,
            load_lb,
        )
        del body["alternative_routes"]
        body["preference"] = preference
        try:
            roads = _fetch_routes(key, body)
        except HTTPError as error:
            last_error = error
            continue
        except (URLError, TimeoutError) as error:
            last_error = error
            continue
        for road in roads:
            mark = (
                round(road["distance_miles"], 2),
                round(road["duration_seconds"]),
                tuple(road["line"][0]),
                tuple(road["line"][-1]),
            )
            if mark in seen:
                continue
            seen.add(mark)
            found.append(road)
    if not found:
        if isinstance(last_error, HTTPError):
            detail = last_error.read().decode("utf-8", errors="replace")
            logger.warning(
                "OpenRouteService preference fallback failed HTTP %s: %s",
                last_error.code,
                _safe_upstream_detail(detail),
            )
            raise RuntimeError(
                f"OpenRouteService returned {last_error.code}: {_safe_upstream_detail(detail)}"
            ) from last_error
        if last_error is not None:
            logger.warning(
                "OpenRouteService preference fallback network failure: %s",
                last_error,
            )
            raise RuntimeError("OpenRouteService is unavailable") from last_error
        raise RuntimeError("OpenRouteService returned no roads")
    return found[:3]


def _request_body(
    origin_lon: float,
    origin_lat: float,
    destination_lon: float,
    destination_lat: float,
    load_lb: float,
) -> dict:
    """Build the driving-hgv body.

    ``share_factor`` 0.6 and ``weight_factor`` 1.4 are the usual
    alternate-route settings: the other roads may share about 60 percent
    of the fastest road, and they may cost up to 1.4 times as much.
    ``target_count`` 3 asks for up to three roads.
    """
    return {
        "coordinates": [
            [origin_lon, origin_lat],
            [destination_lon, destination_lat],
        ],
        "alternative_routes": {
            "target_count": 3,
            "share_factor": 0.6,
            "weight_factor": 1.4,
        },
        "options": {
            "vehicle_type": "hgv",
            "profile_params": {
                "restrictions": {"weight": load_lb / POUNDS_PER_METRIC_TON}
            },
        },
    }
