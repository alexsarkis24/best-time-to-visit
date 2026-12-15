import pytest

from app import destinations
from app.destinations import bundled_places, bundled_weather, get_place, get_weather, rank_destinations
from app.open_meteo import Place, WeatherServiceError
from app.scoring import rank_months, summarize_months


def find(name):
    return next(place for place in bundled_places().values() if place.name == name)


def test_every_bundled_place_has_ten_full_years_of_weather():
    assert len(bundled_places()) >= 40
    assert set(bundled_places()) == set(bundled_weather())
    for days in bundled_weather().values():
        assert len(days) == 3653
        assert not days.isna().any().any()


def test_bundled_places_never_use_the_network(monkeypatch):
    monkeypatch.setattr(destinations, "fetch_place", lambda *args: pytest.fail("should not call the API"))
    monkeypatch.setattr(destinations, "fetch_daily_weather", lambda *args: pytest.fail("should not call the API"))
    lisbon = get_place(find("Lisbon").id)
    assert len(get_weather(lisbon)) == 3653


def test_other_places_are_fetched_once_and_remembered(monkeypatch):
    calls = []
    monkeypatch.setattr(destinations, "fetch_daily_weather", lambda lat, lon: calls.append((lat, lon)) or "weather")
    place = Place(-1, "Nowhere", "", "Testland", 12.34, 56.78)
    assert get_weather(place) == get_weather(place) == "weather"
    assert calls == [(12.34, 56.78)]


def test_results_match_well_known_seasons():
    best_in_lisbon = rank_months(summarize_months(get_weather(find("Lisbon"))))[:5]
    best_in_cape_town = rank_months(summarize_months(get_weather(find("Cape Town"))))[:5]
    assert 6 in best_in_lisbon and 1 not in best_in_lisbon
    assert 1 in best_in_cape_town and 7 not in best_in_cape_town


def test_rank_destinations_is_sorted_and_complete():
    ranking = rank_destinations(10)
    scores = [month["score"] for _, month in ranking]
    assert scores == sorted(scores, reverse=True)
    assert len(ranking) == len(bundled_places())


def test_beach_trips_only_rank_places_with_beaches():
    names = {place.name for place, _ in rank_destinations(3, "beach")}
    assert names == destinations.BEACH_DESTINATIONS
    assert "Mexico City" not in names


def test_trip_type_changes_the_ranking():
    assert rank_destinations(7, "active")[0][0] != rank_destinations(7, "beach")[0][0]


def test_find_places_lists_bundled_matches_before_others(monkeypatch):
    lisbon = find("Lisbon")
    other = Place(-2, "Lisbon", "Iowa", "United States", 41.9, -91.4)
    monkeypatch.setattr(destinations, "search_places", lambda query: [other, lisbon])
    assert destinations.find_places("lisb") == [lisbon, other]


def test_find_places_still_works_when_the_search_is_down(monkeypatch):
    def down(query):
        raise WeatherServiceError("down")
    monkeypatch.setattr(destinations, "search_places", down)
    assert destinations.find_places("Lisbon") == [find("Lisbon")]
    with pytest.raises(WeatherServiceError):
        destinations.find_places("Timbuktu")
