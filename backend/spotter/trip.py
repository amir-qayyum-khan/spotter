"""Turn a trip request into the search inputs and the JSON routes.

The view calls ``search_routes``. This module only reads the body and
writes the response. A naive departure is treated as UTC.
"""

from datetime import datetime, timezone

from routing.risk import LABELS

FIELDS = (
    "origin_lon",
    "origin_lat",
    "destination_lon",
    "destination_lat",
    "departure",
    "load_lb",
)


def parse_trip(body: dict) -> dict:
    """Read the trip fields from a JSON object.

    Input is the request body. Output is the origin, destination, load
    in pounds, and an aware departure time.
    Raises ``ValueError`` when a field is missing, a number is not a
    number, the load is negative, or the departure is not an ISO time.
    """
    missing = [name for name in FIELDS if name not in body]
    if missing:
        raise ValueError("missing " + ", ".join(missing))

    departure = datetime.fromisoformat(str(body["departure"]))
    if departure.tzinfo is None:
        departure = departure.replace(tzinfo=timezone.utc)
    load_lb = float(body["load_lb"])
    if load_lb < 0:
        raise ValueError("load_lb must be zero or more")
    return {
        "origin_lon": float(body["origin_lon"]),
        "origin_lat": float(body["origin_lat"]),
        "destination_lon": float(body["destination_lon"]),
        "destination_lat": float(body["destination_lat"]),
        "departure": departure,
        "load_lb": load_lb,
    }


def routes_payload(branches: tuple) -> list[dict]:
    """Shape branches for the browser.

    The first route is recommended only when it has reached the
    destination. ``line`` points are ``[longitude, latitude]``.
    ``arrival`` is the time at the current end of the route. Each stop
    ``eta`` is the arrival at that checkpoint.
    """
    routes = []
    for index, branch in enumerate(branches):
        routes.append(
            {
                "name": branch.name,
                "recommended": index == 0 and branch.finished,
                "finished": branch.finished,
                "miles": branch.miles_traveled,
                "travel_seconds": branch.travel_time,
                "arrival": branch.eta.isoformat(),
                "line": [[lon, lat] for lon, lat in branch.line],
                "stops": [
                    {
                        "level": LABELS[stop.level],
                        "causes": list(stop.causes),
                        "miles_owned": stop.miles_owned,
                        "longitude": stop.longitude,
                        "latitude": stop.latitude,
                        "eta": stop.eta.isoformat(),
                    }
                    for stop in branch.stops
                ],
            }
        )
    return routes
