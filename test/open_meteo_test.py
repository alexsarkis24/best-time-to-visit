"""Tests for the API client. The network is always faked, so tests are fast and work offline."""

import pytest
import requests

from app import open_meteo
from app.open_meteo import Place, PlaceNotFoundError, WeatherServiceError

PORTLANDS = {"results": [
    {"id": 1, "name": "Portland", "admin1": "Oregon", "country": "United States", "latitude": 45.5, "longitude": -122.7},
    {"id": 2, "name": "Portland", "admin1": "Maine", "country": "United States", "latitude": 43.7, "longitude": -70.3},
]}


class FakeResponse:
    def __init__(self, data, status_code=200):
        self.data = data
        self.status_code = status_code

    def raise_for_status(self):
        if self.status_code >= 400:
            raise requests.HTTPError(str(self.status_code))

    def json(self):
        return self.data


@pytest.fixture
def fake_api(monkeypatch):
    """Returns a function that sets what the API will answer."""
    def set_answer(data, status_code=200):
        monkeypatch.setattr(open_meteo.requests, "get", lambda *args, **kwargs: FakeResponse(data, status_code))
    return set_answer


def test_search_tells_apart_places_with_the_same_name(fake_api):
    fake_api(PORTLANDS)
    assert [place.label for place in open_meteo.search_places("Portland")] == [
        "Portland, Oregon, United States", "Portland, Maine, United States",
    ]


def test_search_with_no_match_is_empty(fake_api):
    fake_api({"generationtime_ms": 0.5})
    assert open_meteo.search_places("Zzzzzz") == []


def test_search_ignores_very_short_queries(monkeypatch):
    monkeypatch.setattr(open_meteo.requests, "get", lambda *args, **kwargs: pytest.fail("should not call the API"))
    assert open_meteo.search_places(" a ") == []


def test_label_skips_missing_and_repeated_parts():
    assert Place(1, "Singapore", "", "Singapore", 1.3, 103.8).label == "Singapore"


def test_fetch_place(fake_api):
    fake_api(PORTLANDS["results"][1])
    assert open_meteo.fetch_place(2).region == "Maine"


def test_fetch_unknown_place(fake_api):
    fake_api({"error": True}, status_code=404)
    with pytest.raises(PlaceNotFoundError):
        open_meteo.fetch_place(999)


def test_fetch_daily_weather_converts_sunshine_and_drops_gaps(fake_api):
    fake_api({"daily": {
        "time": ["2024-06-01", "2024-06-02"],
        "temperature_2m_max": [75.0, None],
        "temperature_2m_min": [60.0, 61.0],
        "precipitation_sum": [0.1, 0.0],
        "sunshine_duration": [36000.0, 3600.0],
    }})
    weather = open_meteo.fetch_daily_weather(0, 0)
    assert len(weather) == 1
    assert weather.iloc[0]["sun_hours"] == 10


def test_rate_limit_becomes_a_weather_service_error(fake_api):
    fake_api({"error": True}, status_code=429)
    with pytest.raises(WeatherServiceError):
        open_meteo.fetch_daily_weather(0, 0)


def test_lost_connection_becomes_a_weather_service_error(monkeypatch):
    def no_network(*args, **kwargs):
        raise requests.ConnectionError("offline")
    monkeypatch.setattr(open_meteo.requests, "get", no_network)
    with pytest.raises(WeatherServiceError):
        open_meteo.search_places("Lisbon")
