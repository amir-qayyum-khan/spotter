"""Run search hops from the origin until the routes are finished.

``search_hop`` grows one leg. This module decides whether to call it
again. It does not call the network. The caller passes the same road
and weather fetchers through.
"""

from datetime import datetime

from .hop import Branch, RoadFetcher, WeatherFetcher, search_hop

# The shortest gap is 10 miles, so a 3,000-mile trip finishes well
# before this. The cap only stops a cut that never reaches the destination.
HOP_CAP = 400


def search_routes(
    origin_lon: float,
    origin_lat: float,
    destination_lon: float,
    destination_lat: float,
    load_lb: float,
    departure: datetime,
    fetch_roads: RoadFetcher,
    fetch_weather: WeatherFetcher,
) -> tuple[Branch, ...]:
    """Search from the origin and return the surviving routes.

    Input is the origin and destination as longitude then latitude, the
    load in pounds, the departure time, and the two fetchers used by
    ``search_hop``.
    Output is up to three branches, best first. The first is the
    recommendation when every branch is finished. An empty tuple means
    nothing is recommended.

    The loop stops when every branch is finished, when a hop returns
    nothing, or after ``HOP_CAP`` hops. A capped search can still contain
    an unfinished branch.
    """
    pool: tuple[Branch, ...] = (
        Branch(
            name="origin",
            longitude=origin_lon,
            latitude=origin_lat,
            miles_traveled=0,
            travel_time=0,
            eta=departure,
            stops=(),
            line=((origin_lon, origin_lat),),
            finished=False,
        ),
    )
    for _ in range(HOP_CAP):
        pool = search_hop(
            pool,
            destination_lon,
            destination_lat,
            load_lb,
            fetch_roads,
            fetch_weather,
        )
        if not pool or all(branch.finished for branch in pool):
            return pool
    return pool
