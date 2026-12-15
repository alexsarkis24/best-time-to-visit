"""The pages of the web app."""

from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import date

from flask import Blueprint, flash, jsonify, redirect, render_template, request, url_for

from app.destinations import bundled_places, find_places, get_place, get_weather, rank_destinations
from app.open_meteo import PlaceNotFoundError, WeatherServiceError
from app.scoring import rank_months, summarize_months
from web_app.preferences import read_preferences

pages = Blueprint("pages", __name__)

MAX_PLACES = 5


@pages.route("/")
def home():
    return render_template("home.html", prefs=read_preferences(request.args), max_places=MAX_PLACES)


@pages.route("/about")
def about():
    return render_template("about.html", place_count=len(bundled_places()))


@pages.route("/api/places")
def search():
    """Suggests places while the user types a name."""
    try:
        places = find_places(request.args.get("q", ""))
    except WeatherServiceError as err:
        return jsonify(error=str(err)), 503
    return jsonify(places=[{"id": place.id, "label": place.label} for place in places])


def resolve_names(names):
    """Turns typed city names into place ids, flashing a message for each one that fails."""
    ids = []
    for name in names:
        try:
            matches = find_places(name)
        except WeatherServiceError:
            flash(f"We couldn't look up “{name}” right now. Please try again in a minute.", "warning")
            continue
        if matches:
            ids.append(matches[0].id)
        else:
            flash(f"We couldn't find a place called “{name}”. Please check the spelling.", "danger")
    return ids


def build_report(place_id, prefs):
    """Returns everything the comparison page shows about one place, or None if its data can't be loaded."""
    try:
        place = get_place(place_id)
        months = summarize_months(get_weather(place), prefs.trip, prefs.rain)
    except (PlaceNotFoundError, WeatherServiceError):
        return None
    ranking = rank_months(months)
    return {"place": place, "months": months.to_dict("index"), "best": ranking[:3], "worst": ranking[:-4:-1]}


def name_reports(reports):
    """Gives each report a short name, adding the region when two cities share a name."""
    counts = Counter(report["place"].name for report in reports)
    for report in reports:
        place = report["place"]
        report["name"] = f"{place.name} ({place.region or place.country})" if counts[place.name] > 1 else place.name


@pages.route("/compare")
def compare():
    prefs = read_preferences(request.args)
    place_ids = request.args.getlist("place", type=int)
    names = [name.strip() for name in request.args.get("q", "").split(",") if name.strip()]

    if names:
        # Redirect to a link that names the exact places, so that it can be shared.
        place_ids += resolve_names(names[:MAX_PLACES])
        if place_ids:
            return redirect(url_for("pages.compare", place=place_ids, **prefs.to_params()))
        return redirect(url_for("pages.home", **prefs.to_params()))

    place_ids = list(dict.fromkeys(place_ids))  # drop repeats, keep the order
    if not place_ids:
        flash("Please choose at least one city.", "warning")
        return redirect(url_for("pages.home", **prefs.to_params()))
    if len(place_ids) > MAX_PLACES:
        flash(f"You can compare up to {MAX_PLACES} cities, so we kept the first {MAX_PLACES}.", "warning")
        place_ids = place_ids[:MAX_PLACES]

    with ThreadPoolExecutor(MAX_PLACES) as pool:
        loaded = list(pool.map(lambda place_id: build_report(place_id, prefs), place_ids))
    reports = [report for report in loaded if report]
    if not reports:
        flash("The weather service is busy. Please try again in a minute.", "danger")
        return redirect(url_for("pages.home", **prefs.to_params()))
    if len(reports) < len(loaded):
        flash("We couldn't load weather for some of your cities. Please try again in a minute.", "warning")

    name_reports(reports)
    if prefs.month:
        reports.sort(key=lambda report: report["months"][prefs.month]["score"], reverse=True)
    return render_template("compare.html", reports=reports, prefs=prefs)


@pages.route("/explore")
def explore():
    prefs = read_preferences(request.args)
    month = prefs.month or date.today().month
    ranking = rank_destinations(month, prefs.trip, prefs.rain)
    return render_template("explore.html", ranking=ranking, month=month, prefs=prefs)
