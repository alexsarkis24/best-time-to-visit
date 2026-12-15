"""Jinja filters that turn numbers into text for the pages."""

from app.scoring import MONTHS


def temperature(value_f, units="f"):
    """Formats a temperature stored in °F in the units the user chose."""
    value = (value_f - 32) * 5 / 9 if units == "c" else value_f
    return f"{value:.0f}°{units.upper()}"


def heat_level(score):
    """Maps a 0-100 score to one of seven color steps (0-6). See the heat-* classes in style.css."""
    return min(max(round(score) // 10 - 3, 0), 6)


def month_name(number):
    """Returns the name of a month number from 1 to 12."""
    return MONTHS[number - 1]


def days(count):
    """Formats a number of days, such as '1 day' or '4 days'."""
    rounded = round(count)
    return f"{rounded} day" if rounded == 1 else f"{rounded} days"


def join_words(words):
    """Joins words the way people write them, such as 'May, June and July'."""
    words = list(words)
    if len(words) < 2:
        return "".join(words)
    return f"{', '.join(words[:-1])} and {words[-1]}"
