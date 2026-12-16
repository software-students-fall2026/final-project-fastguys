"""Flask API for the 1 in a Million game engine."""

from flask import Flask, jsonify, request
from games import coin_flip, dice_roll, lucky_number, rps
from runs import advance_run, get_run, play_blackjack_action, start_run

app = Flask(__name__)

SINGLE_GAMES = {
    "coin_flip": coin_flip,
    "rps": rps,
    "dice_roll": dice_roll,
    "lucky_number": lucky_number,
}


def _sanitize_run(run):
    """Remove the remaining card deck before returning run state over HTTP."""
    clean = dict(run)
    if clean.get("blackjack_state"):
        bj = dict(clean["blackjack_state"])
        bj.pop("deck", None)
        clean["blackjack_state"] = bj
    return clean


@app.route("/health", methods=["GET"])
def health():
    """Health check endpoint."""
    return jsonify({"status": "good"}), 200


@app.route("/runs", methods=["POST"])
@app.route("/api/run/start", methods=["POST"])
def api_start_run():
    """Start a new roguelike run."""
    data = request.get_json(silent=True) or {}
    player_name = data.get("player_name", "Player")
    run = start_run(player_name)
    return jsonify(_sanitize_run(run)), 201


@app.route("/runs/<run_id>", methods=["GET"])
@app.route("/api/run/<run_id>", methods=["GET"])
def api_get_run(run_id):
    """Fetch the current state of an active or finished run."""
    run = get_run(run_id)
    if not run:
        return jsonify({"error": "Run not found"}), 404
    return jsonify(_sanitize_run(run)), 200


@app.route("/api/run/<run_id>/result", methods=["POST"])
def api_record_result(run_id):
    """Record a win or loss for the current stage and advance the run."""
    run = get_run(run_id)
    if not run:
        return jsonify({"error": "Run not found"}), 404

    data = request.get_json(silent=True) or {}
    if "won" not in data:
        return jsonify({"error": "Missing 'won' boolean"}), 400

    updated = advance_run(run_id, bool(data["won"]))
    return jsonify(_sanitize_run(updated)), 200


def _validate_round_request(run_id):
    """Validate run state and choice payload for a round, returning (run, game_fn, choice, err)."""
    run = get_run(run_id)
    if not run:
        return None, None, None, (jsonify({"error": "Run not found"}), 404)
    if run.get("status") != "active":
        return None, None, None, (jsonify({"error": "Run is already finished"}), 400)

    game_fn = SINGLE_GAMES.get(run.get("current_game"))
    if not game_fn:
        err = (jsonify({"error": "Current stage does not accept a single choice"}), 400)
        return None, None, None, err

    data = request.get_json(silent=True) or {}
    if "choice" not in data:
        return None, None, None, (jsonify({"error": "Missing 'choice'"}), 400)

    return run, game_fn, data["choice"], None


@app.route("/runs/<run_id>/play", methods=["POST"])
def api_play_round(run_id):
    """Play the current stage of a run with a player choice."""
    run = get_run(run_id)
    if not run:
        return jsonify({"error": "Run not found"}), 404
    if run.get("status") != "active":
        return jsonify({"error": "Run is already finished"}), 400

    current_game = run.get("current_game")
    game_fn = SINGLE_GAMES.get(current_game)
    if not game_fn:
        return jsonify({"error": "Current stage does not accept a single choice"}), 400

    data = request.get_json(silent=True) or {}
    if "choice" not in data:
        return jsonify({"error": "Missing 'choice'"}), 400

    try:
        outcome = game_fn(data["choice"])
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400

    if outcome.get("tie"):
        return jsonify({"outcome": outcome, "run": _sanitize_run(run)}), 200

    updated = advance_run(run_id, bool(outcome["win"]))
    return jsonify({"outcome": outcome, "run": _sanitize_run(updated)}), 200


@app.route("/runs/<run_id>/blackjack", methods=["POST"])
@app.route("/api/run/<run_id>/blackjack", methods=["POST"])
def api_blackjack_action(run_id):
    """Execute a 'hit' or 'stand' action during the Blackjack stage."""
    data = request.get_json(silent=True) or {}
    action = data.get("action")
    if action not in ("hit", "stand"):
        return jsonify({"error": "Action must be 'hit' or 'stand'"}), 400

    updated = play_blackjack_action(run_id, action)
    if not updated:
        return jsonify({"error": "Run not active or not on Blackjack stage"}), 400

    return jsonify(_sanitize_run(updated)), 200


@app.route("/games/<game>", methods=["POST"])
def api_play_single(game):
    """Play one standalone game outside of a run."""
    game_fn = SINGLE_GAMES.get(game)
    if not game_fn:
        return jsonify({"error": "Unknown game"}), 404

    data = request.get_json(silent=True) or {}
    if "choice" not in data:
        return jsonify({"error": "Missing 'choice'"}), 400

    try:
        return jsonify(game_fn(data["choice"])), 200
    except ValueError as exc:
        return jsonify({"error": str(exc)}), 400


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001)
