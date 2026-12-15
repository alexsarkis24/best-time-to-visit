"""Finds places and their weather, using the bundled dataset first and the live API otherwise."""

from functools import lru_cache
from pathlib import Path

import pandas as pd

from app.open_meteo import Place, WeatherServiceError, fetch_daily_weather, fetch_place, search_places
from app.scoring import DEFAULT_RAIN, DEFAULT_TRIP, summarize_months

DATA_DIR = Path(__file__).parent.parent / "data"

# Popular destinations with swimming beaches in or near the city. Warm weather alone doesn't
# make a beach trip, so only these are ranked for one.
BEACH_DESTINATIONS = {
    "Lisbon", "Barcelona", "Nice", "Athens", "Dubrovnik", "Miami", "San Diego", "Honolulu", "Cancún",
    "Cartagena", "Rio de Janeiro", "Cape Town", "Dubai", "Singapore", "Denpasar", "Hong Kong", "Sydney", "Auckland",
}


@lru_cache(maxsize=1)
def bundled_places():
    """Returns the popular destinations that ship with the app, as a dict of id to Place."""
    places = pd.read_csv(DATA_DIR / "destinations.csv", keep_default_na=False)
    return {row["id"]: Place(**row) for row in places.to_dict("records")}


@lru_cache(maxsize=1)
def bundled_weather():
    """Returns the bundled daily weather, as a dict of place id to DataFrame."""
    weather = pd.read_csv(DATA_DIR / "weather.csv.gz", parse_dates=["date"])
    return {place_id: days.drop(columns="place_id") for place_id, days in weather.groupby("place_id")}


@lru_cache(maxsize=256)
def get_place(place_id):
    """Returns a place by id."""
    return bundled_places().get(place_id) or fetch_place(place_id)


@lru_cache(maxsize=32)
def _live_weather(latitude, longitude):
    return fetch_daily_weather(latitude, longitude)


def get_weather(place):
    """Returns the daily weather of a place. Live results are remembered, as history doesn't change."""
    if place.id in bundled_weather():
        return bundled_weather()[place.id]
    return _live_weather(place.latitude, place.longitude)


@lru_cache(maxsize=64)
def rank_destinations(month, trip=DEFAULT_TRIP, rain=DEFAULT_RAIN):
    """Ranks the bundled destinations that suit the trip for one month (1-12), best first.

    Returns a list of (Place, month summary) pairs.
    """
    results = [
        (place, summarize_months(get_weather(place), trip, rain).loc[month])
        for place in bundled_places().values()
        if trip != "beach" or place.name in BEACH_DESTINATIONS
    ]
    return sorted(results, key=lambda result: result[1]["score"], reverse=True)


def find_places(query, limit=6):
    """Returns places matching a name: bundled destinations first, then other places worldwide.

    If the live search is down, the bundled matches are still returned.
    """
    text = query.strip().casefold()
    if len(text) < 2:
        return []
    matches = [place for place in bundled_places().values() if place.name.casefold().startswith(text)]
    try:
        known_ids = {place.id for place in matches}
        matches += [place for place in search_places(query) if place.id not in known_ids]
    except WeatherServiceError:
        if not matches:
            raise
    return matches[:limit]
