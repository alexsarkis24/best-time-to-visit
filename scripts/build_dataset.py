"""Downloads ten years of daily weather for popular destinations into the data/ folder.

The app ships with this data so that popular destinations load instantly and keep working
even when the live weather service is busy. Only run this again to add destinations:

    python -m scripts.build_dataset

Open-Meteo allows 600 "cost units" a minute and ten years of one city costs about 104,
so the script pauses between cities. Cities that are already saved are skipped.
"""

import time
from pathlib import Path

import pandas as pd

from app.open_meteo import WeatherServiceError, fetch_daily_weather, search_places

DATA_DIR = Path(__file__).parent.parent / "data"
PLACES_PATH = DATA_DIR / "destinations.csv"
WEATHER_PATH = DATA_DIR / "weather.csv.gz"
PAUSE_SECONDS = 13

# (search name, country), where the country picks the right match
DESTINATIONS = [
    ("Lisbon", "Portugal"), ("Barcelona", "Spain"), ("Paris", "France"), ("Nice", "France"),
    ("London", "United Kingdom"), ("Edinburgh", "United Kingdom"), ("Dublin", "Ireland"),
    ("Amsterdam", "The Netherlands"), ("Berlin", "Germany"), ("Prague", "Czechia"), ("Vienna", "Austria"),
    ("Rome", "Italy"), ("Venice", "Italy"), ("Athens", "Greece"), ("Dubrovnik", "Croatia"),
    ("Istanbul", "Republic of Türkiye"), ("Stockholm", "Sweden"), ("Reykjavik", "Iceland"),
    ("New York", "United States"), ("Washington", "United States"), ("Miami", "United States"),
    ("New Orleans", "United States"), ("Chicago", "United States"), ("Denver", "United States"),
    ("San Francisco", "United States"), ("San Diego", "United States"), ("Honolulu", "United States"),
    ("Vancouver", "Canada"), ("Montreal", "Canada"), ("Mexico City", "Mexico"), ("Cancún", "Mexico"),
    ("Cartagena", "Colombia"), ("Cusco", "Peru"), ("Rio de Janeiro", "Brazil"), ("Buenos Aires", "Argentina"),
    ("Marrakesh", "Morocco"), ("Cairo", "Egypt"), ("Nairobi", "Kenya"), ("Cape Town", "South Africa"),
    ("Dubai", "United Arab Emirates"), ("Mumbai", "India"), ("Bangkok", "Thailand"), ("Singapore", "Singapore"),
    ("Denpasar", "Indonesia"), ("Hanoi", "Vietnam"), ("Hong Kong", "Hong Kong"), ("Seoul", "South Korea"),
    ("Tokyo", "Japan"), ("Sydney", "Australia"), ("Auckland", "New Zealand"),
]


def find_place(name, country):
    """Returns the best match for a city name within one country."""
    for place in search_places(name, limit=10):
        if place.country == country or place.name == country:
            return place
    raise ValueError(f"No match for {name}, {country}")


def load_saved():
    if PLACES_PATH.exists() and WEATHER_PATH.exists():
        return pd.read_csv(PLACES_PATH), pd.read_csv(WEATHER_PATH)
    return pd.DataFrame(), pd.DataFrame()


def main():
    places, weather = load_saved()
    for name, country in DESTINATIONS:
        try:
            place = find_place(name, country)
        except ValueError as err:
            print("SKIPPED:", err, flush=True)
            continue
        if not places.empty and place.id in set(places["id"]):
            continue
        for _ in range(5):
            try:
                daily = fetch_daily_weather(place.latitude, place.longitude)
                break
            except WeatherServiceError:
                time.sleep(60)
        else:
            print("FAILED:", place.label, flush=True)
            continue
        daily = daily.round({"high_f": 1, "low_f": 1, "precip_in": 2, "sun_hours": 1})
        daily.insert(0, "place_id", place.id)
        daily["date"] = daily["date"].dt.strftime("%Y-%m-%d")
        places = pd.concat([places, pd.DataFrame([vars(place)])], ignore_index=True)
        weather = pd.concat([weather, daily], ignore_index=True)
        places.to_csv(PLACES_PATH, index=False)
        weather.to_csv(WEATHER_PATH, index=False)
        print(f"{len(places):>2} saved: {place.label} ({len(daily):,} days)", flush=True)
        time.sleep(PAUSE_SECONDS)


if __name__ == "__main__":
    main()
