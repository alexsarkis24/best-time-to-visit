"""Flask application factory."""

import os
import secrets

from dotenv import load_dotenv
from flask import Flask, render_template

from app.scoring import MONTHS, RAIN_LABELS, TRIP_TYPES, describe_month
from web_app import formatting
from web_app.routes import pages

load_dotenv()


def show_not_found(_error):
    return render_template("error.html", title="Page not found", message="That page doesn't exist."), 404


def show_server_error(_error):
    return render_template("error.html", title="Something went wrong", message="Please try again in a moment."), 500


def create_app():
    app = Flask(__name__)
    # Without a SECRET_KEY, use a random one: safe, but flash messages won't survive a restart.
    app.config["SECRET_KEY"] = os.getenv("SECRET_KEY") or secrets.token_hex(32)

    app.register_blueprint(pages)
    app.register_error_handler(404, show_not_found)
    app.register_error_handler(500, show_server_error)

    app.add_template_filter(formatting.temperature)
    app.add_template_filter(formatting.heat_level)
    app.add_template_filter(formatting.month_name)
    app.add_template_filter(formatting.join_words)
    app.add_template_filter(formatting.days)
    app.jinja_env.globals.update(
        MONTHS=MONTHS, TRIP_TYPES=TRIP_TYPES, RAIN_LABELS=RAIN_LABELS, describe_month=describe_month,
    )
    return app
