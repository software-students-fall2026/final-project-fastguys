"""Tests for the Flask application's routes."""

# pylint: disable=redefined-outer-name

import pytest
import app as flask_app


@pytest.fixture
def client():
    """Create a Flask test client for making HTTP requests."""
    flask_app.app.config["TESTING"] = True
    with flask_app.app.test_client() as client:
        yield client


@pytest.fixture
def active_run():
    """Provide sample data for an active game run."""
    return {
        "run_id": "run123",
        "player_name": "James",
        "current_game": "coinflip",
        "current_stage": 1,
        "status": "active",
        "games": [],
    }


@pytest.fixture
def finished_run():
    """Provide sample data for a completed game run."""
    return {
        "run_id": "run123",
        "player_name": "James",
        "current_stage": 5,
        "status": "won",
        "games": [],
    }


def test_index(client):
    """Home page loads successfully."""
    response = client.get("/")
    assert response.status_code == 200


def test_start_run(client, monkeypatch, active_run):
    """Starting a run saves the player and creates a run."""
    monkeypatch.setattr(flask_app, "save_player", lambda db, name: True)
    monkeypatch.setattr(flask_app.engine, "start_run", lambda name: active_run)

    response = client.post("/api/runs", json={"player_name": "James"})

    assert response.status_code == 201
    assert response.json["run_id"] == "run123"


def test_start_run_invalid_name(client):
    """An invalid player name is rejected."""
    response = client.post("/api/runs", json={"player_name": ""})

    assert response.status_code == 400


def test_play_round(client, monkeypatch, active_run):
    """Playing a round returns the updated run."""
    monkeypatch.setattr(
        flask_app.engine, "play_round", lambda run_id, choice: active_run
    )

    response = client.post("/api/runs/run123/play", json={"choice": "heads"})

    assert response.status_code == 200
    assert response.json["status"] == "active"


def test_play_round_missing_choice(client):
    """A round cannot be played without a choice."""
    response = client.post("/api/runs/run123/play", json={})

    assert response.status_code == 400


def test_finished_run_saved(client, monkeypatch, finished_run):
    """A finished run is saved to MongoDB."""
    saved = []

    monkeypatch.setattr(
        flask_app.engine, "play_round", lambda run_id, choice: finished_run
    )
    monkeypatch.setattr(
        flask_app, "save_run", lambda db, run: saved.append(run) or True
    )

    response = client.post("/api/runs/run123/play", json={"choice": "heads"})

    assert response.status_code == 200
    assert response.json["saved"] is True
    assert len(saved) == 1


def test_blackjack(client, monkeypatch, active_run):
    """Blackjack actions are sent to the game engine."""
    monkeypatch.setattr(
        flask_app.engine, "blackjack_move", lambda run_id, action: active_run
    )

    response = client.post("/api/runs/run123/blackjack", json={"action": "hit"})

    assert response.status_code == 200


def test_leaderboard(client, monkeypatch):
    """Leaderboard displays the top players."""
    monkeypatch.setattr(flask_app, "top_players", lambda db: [])

    response = client.get("/leaderboard")

    assert response.status_code == 200


def test_play_round_engine_error(client, monkeypatch):
    """An engine error is returned as a JSON error."""

    def raise_error(run_id, choice):
        raise flask_app.GameEngineError("Invalid game choice", status=400)

    monkeypatch.setattr(flask_app.engine, "play_round", raise_error)

    response = client.post(
        "/api/runs/run123/play",
        json={"choice": "invalid"},
    )

    assert response.status_code == 400
    assert response.json["error"] == "Invalid game choice"
