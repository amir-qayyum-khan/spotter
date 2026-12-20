"""Risk bands for one stop on a truck route.

Wind is miles per hour. Rain and snow are inches per hour. Load is pounds.
The trip scorer calls ``score_stop`` once per stop.
"""

from dataclasses import dataclass
from enum import IntEnum


class RiskLevel(IntEnum):
    """Calmest to worst. The integer is the rank used for comparisons."""

    LOW = 1
    MODERATE = 2
    HIGH = 3
    SEVERE = 4
    NO_TRAVEL = 5


LABELS = {
    RiskLevel.LOW: "Low",
    RiskLevel.MODERATE: "Moderate",
    RiskLevel.HIGH: "High",
    RiskLevel.SEVERE: "Severe",
    RiskLevel.NO_TRAVEL: "No Travel",
}


@dataclass(frozen=True)
class StopScore:
    """The risk at one stop and the conditions that set it.

    ``causes`` keeps every condition that landed on ``level``, in the
    order wind, rain, snow. A tie lists more than one name.
    """

    level: RiskLevel
    causes: tuple[str, ...]

    @property
    def label(self) -> str:
        """Human name for the level, such as ``No Travel``."""
        return LABELS[self.level]


def score_stop(
    wind_mph: float,
    rain_in_per_hour: float,
    snow_in_per_hour: float,
    load_lb: float,
) -> StopScore:
    """Score one stop from wind, rain, snow, and load weight.

    Each condition is banded on its own. Load weight can raise the wind
    band only. The stop's level is the worst of the three bands.

    Returns the level and the condition names that sit on that level.
    """
    bands = (
        ("wind", wind_band(wind_mph, load_lb)),
        ("rain", rain_band(rain_in_per_hour)),
        ("snow", snow_band(snow_in_per_hour)),
    )
    level = max(band for _, band in bands)
    causes = tuple(name for name, band in bands if band == level)
    return StopScore(level=level, causes=causes)


def wind_band(wind_mph: float, load_lb: float) -> RiskLevel:
    """Band the wind, then let a heavy load raise that band.

    55 mph or more is No Travel at any weight. 45–54 mph and a load over
    30,000 lb becomes No Travel. 35–44 mph and a load over 40,000 lb
    becomes Severe. The cutoffs are strict: 30,000 lb and 40,000 lb stay
    on the weather band.
    """
    if wind_mph >= 55:
        return RiskLevel.NO_TRAVEL
    if wind_mph >= 45:
        if load_lb > 30_000:
            return RiskLevel.NO_TRAVEL
        return RiskLevel.SEVERE
    if wind_mph >= 35:
        if load_lb > 40_000:
            return RiskLevel.SEVERE
        return RiskLevel.HIGH
    if wind_mph >= 25:
        return RiskLevel.MODERATE
    return RiskLevel.LOW


def rain_band(rain_in_per_hour: float) -> RiskLevel:
    """Band the rain. A value on a shared edge takes the worse band.

    0.25 is High, 0.50 and 1.00 are Severe, and only rain over 1.00 is
    No Travel.
    """
    if rain_in_per_hour > 1:
        return RiskLevel.NO_TRAVEL
    if rain_in_per_hour >= 0.50:
        return RiskLevel.SEVERE
    if rain_in_per_hour >= 0.25:
        return RiskLevel.HIGH
    if rain_in_per_hour >= 0.10:
        return RiskLevel.MODERATE
    return RiskLevel.LOW


def snow_band(snow_in_per_hour: float) -> RiskLevel:
    """Band the snow. A value on a shared edge takes the worse band.

    1.0 is High, 2.0 and 3.0 are Severe, and only snow over 3.0 is
    No Travel.
    """
    if snow_in_per_hour > 3:
        return RiskLevel.NO_TRAVEL
    if snow_in_per_hour >= 2:
        return RiskLevel.SEVERE
    if snow_in_per_hour >= 1:
        return RiskLevel.HIGH
    if snow_in_per_hour >= 0.5:
        return RiskLevel.MODERATE
    return RiskLevel.LOW
