"""Flask application for the FastGuys web interface."""

import os

from flask import Flask, render_template
from pymongo.errors import PyMongoError

from db import connect
from store import ROUNDS_TOTAL, top_players

app = Flask(__name__)

GAME_ENGINE_URL = os.getenv("GAME_ENGINE_URL")
db = connect()


@app.route("/")
def index():
    """Render the home page."""
    return render_template("index.html")


@app.route("/blackjack")
def blackjack():
    """Render the blackjack game."""
    return render_template("blackjack.html")


@app.route("/coinflip")
def coinflip():
    """Render the coinflip game."""
    return render_template("coinflip.html")


@app.route("/diceroll")
def diceroll():
    """Render the dice roll game."""
    return render_template("diceroll.html")


@app.route("/rockpaperscissors")
def rockpaperscissors():
    """Render the rock,paper,scissors game."""
    return render_template("rockpaperscissors.html")


@app.route("/roulette")
def roulette():
    """Render the roulette game."""
    return render_template("roulette.html")


@app.route("/leaderboard")
def leaderboard():
    """Show the top players, or a message if the database is down."""

    try:
        players = top_players(db)
    except PyMongoError:
        return render_template("leaderboard.html", players=[], error=True), 503

    return render_template(
        "leaderboard.html", players=players, error=False, rounds_total=ROUNDS_TOTAL
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
