"""Client for the free Open-Meteo APIs (no API key needed).

Docs: https://open-meteo.com/en/docs/geocoding-api
      https://open-meteo.com/en/docs/historical-weather-api
"""

from dataclasses import dataclass

import pandas as pd
import requests

SEARCH_URL = "https://geocoding-api.open-meteo.com/v1/search"
PLACE_URL = "https://geocoding-api.open-meteo.com/v1/get"
ARCHIVE_URL = "https://archive-api.open-meteo.com/v1/archive"

# Ten full calendar years, so every month is represented equally.
START_DATE = "2016-01-01"
END_DATE = "2025-12-31"

TIMEOUT_SECONDS = 20


class PlaceNotFoundError(Exception):
    """Raised when no place matches a name or id."""


class WeatherServiceError(Exception):
    """Raised when Open-Meteo can't be reached, or refuses the request."""


@dataclass(frozen=True)
class Place:
    """A destination. The id is a GeoNames id, so it is unique even when names are not."""

    id: int
    name: str
    region: str
    country: str
    latitude: float
    longitude: float

    @property
    def label(self):
        """Full name such as 'Portland, Oregon, United States', skipping repeated parts."""
        parts = [self.name]
        for part in (self.region, self.country):
            if part and part not in parts:
                parts.append(part)
        return ", ".join(parts)


def _get_json(url, params):
    """Sends a GET request and returns the JSON, translating failures into our own errors."""
    try:
        response = requests.get(url, params=params, timeout=TIMEOUT_SECONDS)
        if response.status_code == 404:
            raise PlaceNotFoundError("That place doesn't exist.")
        response.raise_for_status()
        return response.json()
    except (requests.RequestException, ValueError) as err:
        raise WeatherServiceError("The weather service is unavailable or busy.") from err


def _parse_place(result):
    return Place(
        id=result["id"],
        name=result["name"],
        region=result.get("admin1") or "",
        country=result.get("country") or "",
        latitude=result["latitude"],
        longitude=result["longitude"],
    )


def search_places(query, limit=5):
    """Returns the places matching a name, best match first. The list may be empty."""
    query = query.strip()
    if len(query) < 2:
        return []
    data = _get_json(SEARCH_URL, {"name": query, "count": limit})
    return [_parse_place(result) for result in data.get("results", [])]


def fetch_place(place_id):
    """Returns the place with this GeoNames id."""
    data = _get_json(PLACE_URL, {"id": place_id})
    if "latitude" not in data:
        raise PlaceNotFoundError(f"No place has the id {place_id}.")
    return _parse_place(data)


def fetch_daily_weather(latitude, longitude):
    """Returns ten years of daily weather with columns date, high_f, low_f, precip_in, sun_hours."""
    data = _get_json(ARCHIVE_URL, {
        "latitude": latitude,
        "longitude": longitude,
        "start_date": START_DATE,
        "end_date": END_DATE,
        "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,sunshine_duration",
        "temperature_unit": "fahrenheit",
        "precipitation_unit": "inch",
        "timezone": "auto",
    })
    daily = data["daily"]
    return pd.DataFrame({
        "date": pd.to_datetime(daily["time"]),
        "high_f": daily["temperature_2m_max"],
        "low_f": daily["temperature_2m_min"],
        "precip_in": daily["precipitation_sum"],
        "sun_hours": pd.Series(daily["sunshine_duration"], dtype="float") / 3600,
    }).dropna()
