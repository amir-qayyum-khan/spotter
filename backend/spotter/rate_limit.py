"""Lightweight per-IP rate limits for public proxy endpoints.

Limits are enforced in-process. Each Gunicorn worker keeps its own
counters, which is enough to blunt accidental abuse of OpenRouteService
and Open-Meteo without adding Redis.
"""

from __future__ import annotations

import os
import time
from collections import defaultdict
from collections.abc import Callable
from threading import Lock

from django.http import HttpRequest, JsonResponse

# Rolling window length in seconds.
WINDOW_SECONDS = 60

# Default requests per IP per window for each view name.
DEFAULT_LIMITS: dict[str, int] = {
    "trip": 12,
    "corridor": 18,
    "geocode": 45,
}


def _limits() -> dict[str, int]:
    """Read optional ``RATE_LIMIT_<VIEW>`` overrides from the environment."""
    resolved = dict(DEFAULT_LIMITS)
    for name in DEFAULT_LIMITS:
        raw = os.environ.get(f"RATE_LIMIT_{name.upper()}", "").strip()
        if not raw:
            continue
        try:
            resolved[name] = max(1, int(raw))
        except ValueError:
            continue
    return resolved


_buckets: dict[str, list[float]] = defaultdict(list)
_lock = Lock()


def client_ip(request: HttpRequest) -> str:
    """Best-effort client IP behind Railway or another reverse proxy."""
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "").strip()
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.META.get("REMOTE_ADDR", "unknown")


def rate_limited(view_name: str) -> Callable:
    """Return a decorator that returns HTTP 429 when the IP exceeds its quota."""

    def decorator(view_func: Callable) -> Callable:
        def wrapped(request: HttpRequest, *args, **kwargs):
            limit = _limits().get(view_name, 30)
            key = f"{view_name}:{client_ip(request)}"
            now = time.monotonic()
            with _lock:
                window_start = now - WINDOW_SECONDS
                recent = [stamp for stamp in _buckets[key] if stamp > window_start]
                if len(recent) >= limit:
                    return JsonResponse(
                        {"error": "rate limit exceeded"},
                        status=429,
                    )
                recent.append(now)
                _buckets[key] = recent
            return view_func(request, *args, **kwargs)

        return wrapped

    return decorator