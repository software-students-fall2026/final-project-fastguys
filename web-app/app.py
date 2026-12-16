"""Flask application for the FastGuys web interface."""

import os

from flask import Flask, jsonify, redirect, render_template, request, session, url_for
from pymongo.errors import PyMongoError

from db import connect
from game_client import GameEngineClient, GameEngineError
from store import FINISHED, ROUNDS_TOTAL, clean_name, save_player, save_run, top_players

app = Flask(__name__)

app.secret_key = os.environ.get("SECRET_KEY") or os.urandom(32)
GAME_ENGINE_URL = os.getenv("GAME_ENGINE_URL", "http://game-engine:5001")
db = connect()
engine = GameEngineClient(GAME_ENGINE_URL)

GAME_ROUTE_MAP = {
    "coin_flip": "coinflip",
    "dice_roll": "diceroll",
    "rps": "rps",
    "lucky_number": "lucky_number",
    "blackjack": "blackjack",
}


def _play_choice(game, choice):
    """Play one choice either inside an active run or as a standalone game."""
    run_id = session.get("run_id")
    if run_id:
        data = engine.play_round(run_id, choice)
        finish_if_done(data)
        return data["outcome"], data["run"]
    return engine.play_single(game, choice), None


@app.route("/")
def index():
    """Render the home page."""
    session.pop("run_id", None)
    return render_template("index.html")


@app.route("/start", methods=["POST"])
def start():
    """Start a new run for the player."""
    player_name = clean_name(request.form.get("player_name")) or "Player"
    try:
        save_player(db, player_name)
    except PyMongoError:
        pass

    current_run = engine.start_run(player_name)
    session["run_id"] = current_run["run_id"]

    next_endpoint = GAME_ROUTE_MAP.get(
        current_run["current_game"], current_run["current_game"]
    )
    return redirect(url_for(next_endpoint))


@app.route("/next", methods=["GET", "POST"])
def next_game():
    """Advance to the next stage in the active run, or end if won/lost."""
    run_id = session.get("run_id")
    if not run_id:
        return redirect(url_for("index"))

    try:
        run = engine.get_run(run_id)
    except GameEngineError:
        session.pop("run_id", None)
        return redirect(url_for("index"))

    if run.get("status") != "active" or not run.get("current_game"):
        return redirect(url_for("game_over"))

    next_endpoint = GAME_ROUTE_MAP.get(run["current_game"], run["current_game"])
    return redirect(url_for(next_endpoint))


@app.route("/game_over")
def game_over():
    """Handle when the run ends in a win or loss."""
    run_id = session.pop("run_id", None)
    run = None
    if run_id:
        try:
            run = engine.get_run(run_id)
            finish_if_done(run)
        except GameEngineError:
            run = None

    try:
        players = top_players(db)
        return render_template(
            "leaderboard.html",
            players=players,
            error=False,
            rounds_total=ROUNDS_TOTAL,
            run=run,
        )
    except PyMongoError:
        return redirect(url_for("index"))


@app.route("/blackjack", methods=["GET", "POST"])
def blackjack():
    """Render and play the blackjack stage."""
    run_id = session.get("run_id")
    run = None
    if run_id:
        try:
            if request.method == "POST":
                action = request.form.get("action")
                if action in ("hit", "stand"):
                    run = engine.blackjack_move(run_id, action)
                    finish_if_done(run)
                else:
                    run = engine.get_run(run_id)
            else:
                run = engine.get_run(run_id)
        except GameEngineError:
            run = None

    bj_state = run.get("blackjack_state") if isinstance(run, dict) else None
    return render_template("blackjack.html", run=run, state=bj_state)


@app.route("/coinflip")
def coinflip():
    """Render the coinflip game."""
    return render_template(
        "coinflip.html", unplayed=True, in_run=bool(session.get("run_id"))
    )


@app.route("/coinflip/result", methods=["POST"])
def coinflip_result():
    """Get player choice for coin flip."""
    coin_side = request.form.get("choice")
    result, run = _play_choice("coin_flip", coin_side)
    return render_template(
        "coinflip.html",
        unplayed=False,
        in_run=bool(run),
        run=run,
        player_choice=result["player_choice"],
        actual_choice=result["result"],
        won=result["win"],
    )


@app.route("/diceroll")
def diceroll():
    """Render the dice roll game."""
    return render_template(
        "diceroll.html", unplayed=True, in_run=bool(session.get("run_id"))
    )


@app.route("/diceroll/result", methods=["POST"])
def diceroll_result():
    """Get results for dice roll."""
    dice_choice = int(request.form.get("choice"))
    result, run = _play_choice("dice_roll", dice_choice)
    return render_template(
        "diceroll.html",
        unplayed=False,
        in_run=bool(run),
        run=run,
        player_choice=result["player_choice"],
        actual_choice=result["result"],
        won=result["win"],
    )


@app.route("/rps")
def rps():
    """Render the rock, paper, scissors game."""
    return render_template(
        "rockpaperscissors.html", unplayed=True, in_run=bool(session.get("run_id"))
    )


@app.route("/rps/result", methods=["POST"])
def rps_result():
    """Get results for rock, paper, scissors."""
    rps_choice = request.form.get("choice")
    result, run = _play_choice("rps", rps_choice)
    return render_template(
        "rockpaperscissors.html",
        unplayed=False,
        in_run=bool(run),
        run=run,
        player_choice=result["player_choice"],
        actual_choice=result["result"],
        won=result["win"],
        tie=result["tie"],
    )


@app.route("/lucky_number")
def lucky_number():
    """Render the lucky_number game."""
    return render_template(
        "roulette.html", unplayed=True, in_run=bool(session.get("run_id"))
    )


@app.route("/lucky_number/result", methods=["POST"])
def lucky_number_result():
    """Get results for lucky number."""
    lucky_choice = int(request.form.get("choice"))
    result, run = _play_choice("lucky_number", lucky_choice)
    return render_template(
        "roulette.html",
        unplayed=False,
        in_run=bool(run),
        run=run,
        player_choice=result["player_choice"],
        actual_choice=result["result"],
        won=result["win"],
    )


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
