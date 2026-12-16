"""Flask application for the FastGuys web interface."""

import os

from flask import Flask, jsonify, render_template, request
from pymongo.errors import PyMongoError

from db import connect
from game_client import GameEngineClient, GameEngineError
from store import FINISHED, ROUNDS_TOTAL, clean_name, save_player, save_run, top_players

app = Flask(__name__)

GAME_ENGINE_URL = os.getenv("GAME_ENGINE_URL")
db = connect()
engine = GameEngineClient(GAME_ENGINE_URL)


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


def engine_error(exc):
    """Turn a game engine problem into a JSON error for the page."""
    return jsonify(error=str(exc)), exc.status


def finish_if_done(data):
    """Save the run if this move ended it, and report whether it saved."""

    run = data.get("run", data) if isinstance(data, dict) else {}

    if not isinstance(run, dict) or run.get("status") not in FINISHED:
        return data

    try:
        saved = save_run(db, run)
    except (PyMongoError, ValueError, KeyError):
        saved = False

    return {**data, "saved": saved}


def body_field(name):
    """Read one field from the request's JSON body."""

    body = request.get_json(silent=True)

    if not isinstance(body, dict):
        return None

    return body.get(name)


@app.post("/api/runs")
def api_start_run():
    """Start a run for the named player."""

    name = clean_name(body_field("player_name"))

    if name is None:
        return jsonify(error="name must be 1 to 20 characters"), 400

    try:
        save_player(db, name)
    except PyMongoError:
        pass

    try:
        return jsonify(engine.start_run(name)), 201
    except GameEngineError as exc:
        return engine_error(exc)


@app.post("/api/runs/<run_id>/play")
def api_play_round(run_id):
    """Play the current round of a run."""

    choice = body_field("choice")

    if choice is None:
        return jsonify(error="missing choice"), 400

    try:
        return jsonify(finish_if_done(engine.play_round(run_id, choice)))
    except GameEngineError as exc:
        return engine_error(exc)


@app.post("/api/runs/<run_id>/blackjack")
def api_blackjack(run_id):
    """Hit or stand in the blackjack round of a run."""

    try:
        data = engine.blackjack_move(run_id, body_field("action"))
    except GameEngineError as exc:
        return engine_error(exc)

    return jsonify(finish_if_done(data))


@app.post("/api/games/<game>")
def api_play_single(game):
    """Play one game on its own, outside of a run."""

    choice = body_field("choice")

    if choice is None:
        return jsonify(error="missing choice"), 400

    try:
        return jsonify(engine.play_single(game, choice))
    except GameEngineError as exc:
        return engine_error(exc)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
