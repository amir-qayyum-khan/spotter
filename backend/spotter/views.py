"""HTTP views for the trip app.

``health`` reports that the server is up. ``geocode_place`` looks up a
name. ``trip`` runs the route search. ``corridor`` scores the weather
band around the returned routes.
"""

import json
import logging
from urllib.error import URLError

from django.conf import settings
from django.http import FileResponse, HttpRequest, HttpResponse, JsonResponse
from django.views.decorators.csrf import csrf_exempt

from routing import search_routes
from spotter.corridor import corridor_payload, parse_lines
from spotter.geocode import geocode
from spotter.trip import parse_trip, routes_payload
from spotter.rate_limit import rate_limited
from spotter.truck_route import truck_routes
from spotter.weather import weather_at

logger = logging.getLogger(__name__)


def spa(_request: HttpRequest) -> HttpResponse:
    """Serve the built React page.

    Local development uses Vite, so this view is only needed after a
    production build. The routing key is never included in this file.
    """
    index = settings.FRONTEND_DIST / "index.html"
    if not index.exists():
        return HttpResponse("Frontend build is missing.", status=503)
    return FileResponse(index.open("rb"), content_type="text/html")


def health(_request: HttpRequest) -> JsonResponse:
    """Report that the server is up.

    Input is any GET request to ``/health/``.
    Output is JSON ``{"status": "ok"}``.
    """
    return JsonResponse({"status": "ok"})


@rate_limited("geocode")
def geocode_place(request: HttpRequest) -> JsonResponse:
    """Look up a place name.

    Input is the query string ``q``.
    Output is JSON ``{"results": [...]}``. Each result has ``name``,
    ``region``, ``latitude``, and ``longitude``. A blank ``q`` returns
    an empty list. If Open-Meteo cannot be reached, the status is 502
    and ``error`` explains that the geocoder is unavailable.
    """
    try:
        results = geocode(request.GET.get("q", ""))
    except (URLError, TimeoutError, json.JSONDecodeError) as error:
        logger.warning("geocode upstream failure: %s", error)
        return JsonResponse(
            {"results": [], "error": "geocoder unavailable"},
            status=502,
        )
    return JsonResponse({"results": results})


@csrf_exempt
@rate_limited("trip")
def trip(request: HttpRequest) -> JsonResponse:
    """Search up to three routes.

    Input is a JSON body with origin and destination coordinates,
    ``departure``, and ``load_lb``.
    Output is ``{"routes": [...]}``. The first finished route is
    recommended. An empty list means nothing is recommended.

    A bad body returns 400. A missing API key or a failed outside
    service returns 502. This view does not use a session cookie, so
    the CSRF check is skipped for the browser on another port.
    """
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)
    try:
        body = json.loads(request.body or b"{}")
        fields = parse_trip(body)
    except (json.JSONDecodeError, ValueError, TypeError):
        return JsonResponse({"error": "invalid trip"}, status=400)
    try:
        branches = search_routes(
            fields["origin_lon"],
            fields["origin_lat"],
            fields["destination_lon"],
            fields["destination_lat"],
            fields["load_lb"],
            fields["departure"],
            truck_routes,
            weather_at,
        )
    except (RuntimeError, URLError, TimeoutError, LookupError) as error:
        logger.warning("trip upstream failure: %s", error)
        return JsonResponse({"error": "route service unavailable"}, status=502)
    return JsonResponse({"routes": routes_payload(branches)})


@csrf_exempt
@rate_limited("corridor")
def corridor(request: HttpRequest) -> JsonResponse:
    """Score the weather band around the route lines.

    Input is JSON ``{"lines": [[[longitude, latitude], ...], ...]}``.
    Output is 48 UTC hours and a level for each corridor point at each
    hour. Load is not applied.

    A bad body returns 400. A failed forecast returns 502. This view
    does not use a session cookie, so the CSRF check is skipped.
    """
    if request.method != "POST":
        return JsonResponse({"error": "POST required"}, status=405)
    try:
        body = json.loads(request.body or b"{}")
        lines = parse_lines(body)
    except (json.JSONDecodeError, ValueError, TypeError):
        return JsonResponse({"error": "invalid corridor"}, status=400)
    try:
        payload = corridor_payload(lines)
    except (URLError, TimeoutError, LookupError, json.JSONDecodeError) as error:
        logger.warning("corridor upstream failure: %s", error)
        return JsonResponse({"error": "weather service unavailable"}, status=502)
    return JsonResponse(payload)
