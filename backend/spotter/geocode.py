"""Look up place names with Open-Meteo.

The browser calls Django. Django calls ``geocode``. The browser does not
call Open-Meteo itself.
"""

import json
from urllib.parse import urlencode
from urllib.request import urlopen

GEOCODE_URL = "https://geocoding-api.open-meteo.com/v1/search"
MATCH_LIMIT = 5


def geocode(query: str) -> list[dict]:
    """Return up to five places for a name.

    Input is a place name, such as ``Chicago``.
    Output is a list of dicts with ``name``, ``region``, ``latitude``,
    and ``longitude``. A blank name returns an empty list. A name with
    no matches returns an empty list. Network failures raise the
    ``urllib`` error from the request.
    """
    text = query.strip()
    if not text:
        return []

    params = urlencode(
        {
            "name": text,
            "count": MATCH_LIMIT,
            "language": "en",
            "format": "json",
        }
    )
    with urlopen(f"{GEOCODE_URL}?{params}", timeout=5) as response:
        payload = json.load(response)

    # A miss comes back with no "results" key. That is an empty list.
    matches = []
    for place in payload.get("results", []):
        matches.append(
            {
                "name": place.get("name", ""),
                "region": _region(place),
                "latitude": place["latitude"],
                "longitude": place["longitude"],
            }
        )
    return matches


def _region(place: dict) -> str:
    """Join the state and country so two cities can be told apart."""
    parts = [place.get("admin1"), place.get("country")]
    return ", ".join(part for part in parts if part)
