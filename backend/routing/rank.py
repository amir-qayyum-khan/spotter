"""Rank routes by severe miles, high miles, average risk, then travel time.

A route with any No Travel stop is dropped. It is not ranked and it
cannot be recommended. The first remaining route is the recommendation.
"""

from dataclasses import dataclass

from .risk import RiskLevel


@dataclass(frozen=True)
class ScoredStop:
    """One stop's level and the miles its weather owns."""

    level: RiskLevel
    miles_owned: float


@dataclass(frozen=True)
class RouteToRank:
    """A route ready to sort.

    ``travel_time`` is smaller for a shorter trip. Every route in one
    call must use the same unit.
    """

    name: str
    travel_time: float
    stops: tuple[ScoredStop, ...]


@dataclass(frozen=True)
class RankedRoute:
    """One route after sorting.

    ``recommended`` is true only for the first route.
    ``severe_miles`` counts Severe stops only. No Travel routes are dropped
    before this total is used.
    ``average_risk`` uses Low 1 through Severe 4 for routes that remain.
    """

    name: str
    severe_miles: float
    high_miles: float
    average_risk: float
    travel_time: float
    recommended: bool


def rank_routes(routes: list[RouteToRank] | tuple[RouteToRank, ...]) -> tuple[RankedRoute, ...]:
    """Sort the routes that are still drivable.

    A route is dropped when any stop is No Travel, including a stop that
    owns 0 miles. Dropped routes are left out of the result. When every
    route is dropped, the result is empty and nothing is recommended.

    The remaining routes sort by fewest Severe miles, fewest High miles,
    lowest average risk, then shortest travel time. A full tie keeps the
    order the routes arrived in.

    An empty list returns an empty tuple. A route with no owned miles
    uses its worst level as the average. A route with no stops averages
    as Low, 1.
    """
    drivable = [route for route in routes if not _has_no_travel(route)]
    scored = [_score(route) for route in drivable]
    # Stable sort: equal keys stay in input order.
    scored.sort(
        key=lambda route: (
            route.severe_miles,
            route.high_miles,
            route.average_risk,
            route.travel_time,
        )
    )
    return tuple(
        RankedRoute(
            name=route.name,
            severe_miles=route.severe_miles,
            high_miles=route.high_miles,
            average_risk=route.average_risk,
            travel_time=route.travel_time,
            recommended=index == 0,
        )
        for index, route in enumerate(scored)
    )


def _has_no_travel(route: RouteToRank) -> bool:
    """True when any stop on the route is No Travel."""
    return any(stop.level == RiskLevel.NO_TRAVEL for stop in route.stops)


def _score(route: RouteToRank) -> RankedRoute:
    """Add up one route. ``recommended`` is filled in after the sort."""
    severe_miles = 0.0
    high_miles = 0.0
    weighted = 0.0
    owned = 0.0
    worst = RiskLevel.LOW
    for stop in route.stops:
        owned += stop.miles_owned
        weighted += int(stop.level) * stop.miles_owned
        # No Travel routes are already removed. Only Severe miles count here.
        if stop.level == RiskLevel.SEVERE:
            severe_miles += stop.miles_owned
        elif stop.level == RiskLevel.HIGH:
            high_miles += stop.miles_owned
        if stop.level > worst:
            worst = stop.level

    # No gap to weight: use the worst level, or Low when the route is empty.
    if owned > 0:
        average = weighted / owned
    elif route.stops:
        average = float(worst)
    else:
        average = float(RiskLevel.LOW)

    return RankedRoute(
        name=route.name,
        severe_miles=severe_miles,
        high_miles=high_miles,
        average_risk=average,
        travel_time=route.travel_time,
        recommended=False,
    )
