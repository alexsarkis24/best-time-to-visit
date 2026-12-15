"""Turns daily weather into a 0-100 comfort score, tailored to the kind of trip.

Each day is scored on three things, then days are averaged by calendar month:

- temperature: full marks inside the trip's ideal range of daytime highs, falling
  steadily to zero at COLD_MARGIN_F below it or HOT_MARGIN_F above it
- dryness: full marks if there was almost no rain
- sunshine: hours of sun, up to FULL_SUN_HOURS
"""

from dataclasses import dataclass

import numpy as np

MONTHS = ["January", "February", "March", "April", "May", "June", "July",
          "August", "September", "October", "November", "December"]

COLD_MARGIN_F = 18
HOT_MARGIN_F = 13
DRY_DAY_INCHES = 0.04
FULL_SUN_HOURS = 10
GREAT_DAY_SCORE = 80

# What is left after the rain weight is split between temperature and sunshine in this ratio.
TEMPERATURE_SHARE = 5 / 7


@dataclass(frozen=True)
class TripType:
    """A kind of trip, and the daytime highs (°F) that suit it."""

    label: str
    ideal_low_f: int
    ideal_high_f: int


TRIP_TYPES = {
    "city": TripType("City sightseeing", 68, 82),
    "beach": TripType("Beach and swimming", 78, 91),
    "active": TripType("Hiking and outdoors", 58, 74),
}

# How much of the score depends on staying dry.
RAIN_WEIGHTS = {"relaxed": 0.15, "normal": 0.30, "strict": 0.50}
RAIN_LABELS = {"relaxed": "I don't mind rain", "normal": "Some rain is fine", "strict": "I want it dry"}

DEFAULT_TRIP = "city"
DEFAULT_RAIN = "normal"


def score_days(weather, trip=DEFAULT_TRIP, rain=DEFAULT_RAIN):
    """Returns the comfort score (0-100) of every day in a weather DataFrame."""
    trip_type = TRIP_TYPES[trip]
    rain_weight = RAIN_WEIGHTS[rain]
    temperature_weight = (1 - rain_weight) * TEMPERATURE_SHARE
    sun_weight = 1 - rain_weight - temperature_weight

    low, high = trip_type.ideal_low_f, trip_type.ideal_high_f
    temperature = np.interp(weather["high_f"], [low - COLD_MARGIN_F, low, high, high + HOT_MARGIN_F], [0, 1, 1, 0])
    dry = weather["precip_in"] < DRY_DAY_INCHES
    sun = (weather["sun_hours"] / FULL_SUN_HOURS).clip(upper=1)
    return 100 * (temperature_weight * temperature + rain_weight * dry + sun_weight * sun)


def summarize_months(weather, trip=DEFAULT_TRIP, rain=DEFAULT_RAIN):
    """Returns one row per calendar month (index 1-12), averaged over all the years."""
    scores = score_days(weather, trip, rain)
    days = weather.assign(
        month=weather["date"].dt.month,
        score=scores,
        great_day_pct=100.0 * (scores >= GREAT_DAY_SCORE),
        rainy=weather["precip_in"] >= DRY_DAY_INCHES,
    )
    years = weather["date"].dt.year.nunique()
    months = days.groupby("month").agg(
        score=("score", "mean"),
        great_day_pct=("great_day_pct", "mean"),
        high_f=("high_f", "mean"),
        low_f=("low_f", "mean"),
        rainy_days=("rainy", "sum"),
        sun_hours=("sun_hours", "mean"),
    )
    months["rainy_days"] = months["rainy_days"] / years
    return months


def rank_months(months):
    """Returns the month numbers ordered from the best score to the worst."""
    return months["score"].sort_values(ascending=False, kind="stable").index.tolist()


def describe_month(month, trip=DEFAULT_TRIP):
    """Explains a month's score in a few words, such as 'ideal temperatures, mostly dry, very sunny'."""
    trip_type = TRIP_TYPES[trip]
    if month["high_f"] < trip_type.ideal_low_f - COLD_MARGIN_F / 2:
        temperature = "cold"
    elif month["high_f"] < trip_type.ideal_low_f:
        temperature = "a little cool"
    elif month["high_f"] <= trip_type.ideal_high_f:
        temperature = "ideal temperatures"
    elif month["high_f"] <= trip_type.ideal_high_f + HOT_MARGIN_F / 2:
        temperature = "a little hot"
    else:
        temperature = "very hot"

    if month["rainy_days"] < 5:
        rain = "mostly dry"
    elif month["rainy_days"] < 11:
        rain = "some rain"
    else:
        rain = "often rainy"

    if month["sun_hours"] >= 9:
        sun = "very sunny"
    elif month["sun_hours"] >= 6:
        sun = "fairly sunny"
    else:
        sun = "little sun"
    return f"{temperature}, {rain}, {sun}"
