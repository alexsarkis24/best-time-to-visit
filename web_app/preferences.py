"""Reads the trip preferences out of a request's URL parameters."""

from dataclasses import asdict, dataclass

from app.scoring import DEFAULT_RAIN, DEFAULT_TRIP, RAIN_WEIGHTS, TRIP_TYPES


@dataclass(frozen=True)
class Preferences:
    month: int | None = None
    trip: str = DEFAULT_TRIP
    rain: str = DEFAULT_RAIN
    units: str = "f"

    def to_params(self, **changes):
        """Returns these preferences as URL parameters, leaving out an unset month."""
        params = {**asdict(self), **changes}
        return {key: value for key, value in params.items() if value is not None}


def read_preferences(args):
    """Builds Preferences from URL parameters. Anything missing or invalid falls back to its default."""
    month = args.get("month", type=int)
    trip, rain, units = args.get("trip"), args.get("rain"), args.get("units")
    return Preferences(
        month=month if month in range(1, 13) else None,
        trip=trip if trip in TRIP_TYPES else DEFAULT_TRIP,
        rain=rain if rain in RAIN_WEIGHTS else DEFAULT_RAIN,
        units=units if units in ("f", "c") else "f",
    )
