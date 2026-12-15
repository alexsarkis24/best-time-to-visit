import pytest

from app import destinations
from app.destinations import bundled_places
from app.open_meteo import Place, PlaceNotFoundError, WeatherServiceError
from web_app import create_app, formatting, routes

IDS = {place.name: place.id for place in bundled_places().values()}


@pytest.fixture
def client(monkeypatch):
    """A test browser. The live API is switched off, so only bundled destinations work."""
    def down(*args):
        raise WeatherServiceError("The weather service is unavailable or busy.")
    for function in ("search_places", "fetch_place", "fetch_daily_weather"):
        monkeypatch.setattr(destinations, function, down)
    app = create_app()
    app.config.update(TESTING=True)
    return app.test_client()


def get_text(client, url):
    response = client.get(url, follow_redirects=True)
    assert response.status_code == 200
    return " ".join(response.get_data(as_text=True).split())


@pytest.mark.parametrize("url,heading", [
    ("/", "When should you go?"), ("/about", "How it works"), ("/explore?month=10", "Where to go in October"),
])
def test_pages_load(client, url, heading):
    assert heading in get_text(client, url)


def test_unknown_page_is_friendly(client):
    response = client.get("/nope")
    assert response.status_code == 404
    assert b"Page not found" in response.data


def test_one_city(client):
    html = get_text(client, f"/compare?place={IDS['Lisbon']}")
    assert "Visit Lisbon in" in html and "Months to avoid" in html


def test_comparison_is_ranked_for_the_chosen_month(client):
    html = get_text(client, f"/compare?place={IDS['Reykjavik']}&place={IDS['Cape Town']}&month=1")
    assert "In January, go to Cape Town" in html


def test_typed_names_become_a_shareable_link(client):
    response = client.get("/compare?q=lisbon, tokyo&month=5")
    assert response.status_code == 302
    assert f"place={IDS['Lisbon']}" in response.location and f"place={IDS['Tokyo']}" in response.location
    assert "month=5" in response.location and "q=" not in response.location


def test_units_can_be_celsius(client):
    html = get_text(client, f"/compare?place={IDS['Lisbon']}&units=c")
    assert "20°C to 28°C" in html and "°F" not in html


def test_no_city_shows_a_message(client):
    assert "Please choose at least one city" in get_text(client, "/compare")


def test_unknown_city_shows_a_message(client, monkeypatch):
    monkeypatch.setattr(destinations, "search_places", lambda query: [])
    assert "find a place called “Zzzzzz”" in get_text(client, "/compare?q=Zzzzzz")


def test_too_many_cities_are_trimmed(client):
    url = "/compare?" + "&".join(f"place={place_id}" for place_id in list(IDS.values())[:7])
    html = get_text(client, url)
    assert "You can compare up to 5 cities" in html
    assert html.count("Months to avoid") == 5


def test_repeated_cities_are_shown_once(client):
    html = get_text(client, f"/compare?place={IDS['Lisbon']}&place={IDS['Lisbon']}")
    assert html.count("Months to avoid") == 1


def test_cities_with_the_same_name_are_told_apart(client, monkeypatch):
    oregon = Place(-10, "Portland", "Oregon", "United States", 45.5, -122.7)
    maine = Place(-11, "Portland", "Maine", "United States", 43.7, -70.3)
    weather = destinations.get_weather(bundled_places()[IDS["Lisbon"]])
    monkeypatch.setattr(routes, "get_place", {-10: oregon, -11: maine}.get)
    monkeypatch.setattr(routes, "get_weather", lambda place: weather)
    html = get_text(client, "/compare?place=-10&place=-11")
    assert "Portland (Oregon)" in html and "Portland (Maine)" in html


def test_service_outage_keeps_the_cities_that_work(client):
    html = get_text(client, f"/compare?place={IDS['Lisbon']}&place=123")
    assert "load weather for some of your cities" in html and "Visit Lisbon in" in html


def test_service_outage_with_nothing_to_show(client):
    assert "The weather service is busy" in get_text(client, "/compare?place=123")


def test_unknown_place_id(client, monkeypatch):
    def missing(place_id):
        raise PlaceNotFoundError("no")
    monkeypatch.setattr(routes, "get_place", missing)
    assert "When should you go?" in get_text(client, "/compare?place=1")


@pytest.mark.parametrize("params", ["month=13", "month=abc", "trip=space", "rain=x", "units=k", "place=abc"])
def test_invalid_parameters_fall_back_to_defaults(client, params):
    assert "Visit Lisbon in" in get_text(client, f"/compare?place={IDS['Lisbon']}&{params}")


def test_explore_ranks_every_destination(client):
    html = get_text(client, "/explore?month=7&trip=active")
    assert all(place.name in html for place in bundled_places().values())
    assert "50 popular destinations, ranked for hiking and outdoors" in html


def test_user_input_is_escaped(client, monkeypatch):
    monkeypatch.setattr(destinations, "search_places", lambda query: [])
    assert "<script>alert" not in get_text(client, "/compare?q=<script>alert(1)</script>")


def test_search_api(client):
    places = client.get("/api/places?q=lisb").get_json()["places"]
    assert places == [{"id": IDS["Lisbon"], "label": "Lisbon, Lisbon District, Portugal"}]


def test_search_api_reports_an_outage(client):
    response = client.get("/api/places?q=timbuktu")
    assert response.status_code == 503
    assert "busy" in response.get_json()["error"]


@pytest.mark.parametrize("score,level", [(0, 0), (39.4, 0), (39.6, 1), (40, 1), (75, 4), (89.4, 5), (89.6, 6), (100, 6)])
def test_heat_level(score, level):
    assert formatting.heat_level(score) == level


def test_text_formatting():
    assert formatting.temperature(50) == "50°F"
    assert formatting.temperature(50, "c") == "10°C"
    assert formatting.days(0.9) == "1 day" and formatting.days(4.4) == "4 days"
    assert formatting.join_words(["May"]) == "May"
    assert formatting.join_words(["May", "June", "July"]) == "May, June and July"
