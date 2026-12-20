"""Grow one step of the route search and keep the best three branches.

A finished branch stays put. An unfinished branch asks for roads toward
the destination, cuts the next gap, and scores the weather at the start
of that leg. ``rank_routes`` drops any branch with a No Travel stop and
orders the rest. This module does not call the network itself. The
caller passes the road and weather fetchers.
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime

from .cut import cut_line
from .checkpoints import next_gap
from .rank import RouteToRank, ScoredStop, rank_routes
from .risk import RiskLevel, score_stop

# How many branches survive a hop.
KEEP = 3

RoadFetcher = Callable[[float, float, float, float, float], list[dict]]
WeatherFetcher = Callable[[float, float, datetime], dict]


@dataclass(frozen=True)
class HopStop:
    """One scored stop on a branch.

    ``miles_owned`` is the road ahead of this stop, up to the next cut.
    ``causes`` names the conditions that set ``level``.
    ``eta`` is the arrival time at this stop, which is also the time
    used to score the weather for the road ahead.
    """

    level: RiskLevel
    miles_owned: float
    causes: tuple[str, ...]
    longitude: float
    latitude: float
    eta: datetime


@dataclass(frozen=True)
class Branch:
    """A partial truck route in the search pool.

    ``longitude`` and ``latitude`` are the current point. ``eta`` is the
    arrival time there, which is the start time of the next leg.
    ``line`` is ``(longitude, latitude)`` pairs from the origin to here.
    ``travel_time`` is seconds so far.
    """

    name: str
    longitude: float
    latitude: float
    miles_traveled: float
    travel_time: float
    eta: datetime
    stops: tuple[HopStop, ...]
    line: tuple[tuple[float, float], ...]
    finished: bool


def search_hop(
    branches: list[Branch] | tuple[Branch, ...],
    destination_lon: float,
    destination_lat: float,
    load_lb: float,
    fetch_roads: RoadFetcher,
    fetch_weather: WeatherFetcher,
) -> tuple[Branch, ...]:
    """Grow every unfinished branch once and return the best three.

    Input is the current pool, the destination as longitude then
    latitude, the load in pounds, and two fetchers. ``fetch_roads``
    matches ``truck_routes``: origin longitude, origin latitude,
    destination longitude, destination latitude, load. ``fetch_weather``
    matches ``weather_at``: latitude, longitude, then the arrival time.

    Output is up to three branches, best first. A branch with a No
    Travel stop is left out. An empty pool, or a hop where every new
    road is No Travel and nothing is already finished, returns an empty
    tuple.

    Finished branches are not sent to the router. They compete with the
    new branches for the three seats.
    """
    candidates: list[Branch] = []
    for branch in branches:
        if branch.finished:
            candidates.append(branch)
            continue
        roads = fetch_roads(
            branch.longitude,
            branch.latitude,
            destination_lon,
            destination_lat,
            load_lb,
        )
        for index, road in enumerate(roads):
            candidates.append(_grow(branch, index, road, load_lb, fetch_weather))

    return _keep_best(candidates)


def _grow(
    branch: Branch,
    index: int,
    road: dict,
    load_lb: float,
    fetch_weather: WeatherFetcher,
) -> Branch:
    """Cut one road and score the weather at the start of the leg.

    The forecast owns the miles from the current point up to the cut.
    The cut's arrival time becomes the child branch's ``eta``.
    """
    distance = float(road["distance_miles"])
    duration = float(road["duration_seconds"])
    keep = next_gap(branch.miles_traveled, distance)
    cut = cut_line(road["line"], distance, duration, keep, branch.eta)
    # weather_at takes latitude first. The branch stores longitude first.
    forecast = fetch_weather(branch.latitude, branch.longitude, branch.eta)
    score = score_stop(
        forecast["wind_mph"],
        forecast["rain_in_per_hour"],
        forecast["snow_in_per_hour"],
        load_lb,
    )
    miles_owned = cut.fraction * distance
    stop = HopStop(
        level=score.level,
        miles_owned=miles_owned,
        causes=score.causes,
        longitude=branch.longitude,
        latitude=branch.latitude,
        eta=branch.eta,
    )
    if branch.line and len(cut.line) > 1:
        line = branch.line + cut.line[1:]
    else:
        line = cut.line
    # A cut that consumes the whole road has reached the destination.
    finished = distance == 0 or cut.fraction >= 1
    return Branch(
        name=f"{branch.name}-{index}",
        longitude=cut.point[0],
        latitude=cut.point[1],
        miles_traveled=branch.miles_traveled + miles_owned,
        travel_time=branch.travel_time + cut.fraction * duration,
        eta=cut.eta,
        stops=branch.stops + (stop,),
        line=line,
        finished=finished,
    )


def _keep_best(candidates: list[Branch]) -> tuple[Branch, ...]:
    """Drop No Travel branches and keep the first three after ranking."""
    by_name = {branch.name: branch for branch in candidates}
    ranked = rank_routes(
        [
            RouteToRank(
                name=branch.name,
                travel_time=branch.travel_time,
                stops=tuple(
                    ScoredStop(level=stop.level, miles_owned=stop.miles_owned)
                    for stop in branch.stops
                ),
            )
            for branch in candidates
        ]
    )
    return tuple(by_name[route.name] for route in ranked[:KEEP])
