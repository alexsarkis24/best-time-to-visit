import pandas as pd
import pytest

from app.scoring import MONTHS, RAIN_WEIGHTS, TRIP_TYPES, describe_month, rank_months, score_days, summarize_months


def make_days(high_f=75, precip_in=0.0, sun_hours=10, dates=("2024-06-01",)):
    """Builds a small weather DataFrame where every day is the same."""
    return pd.DataFrame({
        "date": pd.to_datetime(list(dates)), "high_f": high_f, "low_f": high_f - 15,
        "precip_in": precip_in, "sun_hours": sun_hours,
    })


def score_one(trip="city", rain="normal", **day):
    return score_days(make_days(**day), trip, rain).iloc[0]


def test_perfect_day_scores_100():
    assert score_one() == pytest.approx(100)


def test_worst_day_scores_0():
    assert score_one(high_f=20, precip_in=1.0, sun_hours=0) == pytest.approx(0)


@pytest.mark.parametrize("high_f,expected", [
    (50, 50), (59, 75), (68, 100), (82, 100), (88.5, 75), (95, 50), (120, 50),
])
def test_temperature_falls_steadily_outside_the_ideal_range(high_f, expected):
    # temperature is half of the score with normal rain tolerance
    assert score_one(high_f=high_f) == pytest.approx(expected)


def test_rain_costs_more_the_less_you_tolerate_it():
    scores = [score_one(precip_in=0.5, rain=rain) for rain in ("relaxed", "normal", "strict")]
    assert scores == pytest.approx([85, 70, 50])


def test_trace_rain_still_counts_as_dry():
    assert score_one(precip_in=0.03) == pytest.approx(100)
    assert score_one(precip_in=0.04) < 100


def test_trip_type_changes_the_score():
    assert score_one(trip="beach", high_f=90) > score_one(trip="city", high_f=90) > score_one(trip="active", high_f=90)


@pytest.mark.parametrize("trip", TRIP_TYPES)
@pytest.mark.parametrize("rain", RAIN_WEIGHTS)
def test_scores_stay_between_0_and_100(trip, rain):
    for high_f in range(-40, 131, 10):
        assert 0 <= score_one(trip, rain, high_f=high_f, sun_hours=16) <= 100.000001


def test_summarize_months_averages_across_years():
    days = pd.concat([
        make_days(high_f=70, dates=["2023-06-01", "2023-06-02"], precip_in=1.0),
        make_days(high_f=80, dates=["2024-06-01", "2024-06-02"]),
    ])
    june = summarize_months(days).loc[6]
    assert june["high_f"] == 75
    assert june["rainy_days"] == 1      # two rainy days over two years
    assert june["great_day_pct"] == 50  # only the dry days are great
    assert june["score"] == pytest.approx(85)


def test_rank_months_puts_the_best_first():
    days = pd.concat([
        make_days(high_f=30, dates=["2024-01-01"]),
        make_days(high_f=75, dates=["2024-06-01"]),
        make_days(high_f=60, dates=["2024-10-01"]),
    ])
    assert rank_months(summarize_months(days)) == [6, 10, 1]


@pytest.mark.parametrize("high_f,rainy_days,sun_hours,expected", [
    (75, 2, 11, "ideal temperatures, mostly dry, very sunny"),
    (40, 12, 3, "cold, often rainy, little sun"),
    (64, 7, 7, "a little cool, some rain, fairly sunny"),
    (86, 2, 11, "a little hot, mostly dry, very sunny"),
    (100, 2, 11, "very hot, mostly dry, very sunny"),
])
def test_describe_month(high_f, rainy_days, sun_hours, expected):
    assert describe_month({"high_f": high_f, "rainy_days": rainy_days, "sun_hours": sun_hours}) == expected


def test_there_are_twelve_months():
    assert len(MONTHS) == 12
