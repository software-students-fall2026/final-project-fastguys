"""Exercise the game routes used by the web app."""

from unittest.mock import patch

import pytest
from app import app


@pytest.fixture(name="client")
def client_fixture(monkeypatch):
    """Give each test an empty set of runs."""
    monkeypatch.setattr("runs.ACTIVE_RUNS", {})
    return app.test_client()


def test_win_tie_and_loss(client):
    """A win advances the run, a tie repeats the stage, and a loss ends it."""
    run_id = client.post("/runs").get_json()["run_id"]
    path = f"/runs/{run_id}/play"

    with patch("games.random.choice", side_effect=["heads", "rock", "rock"]):
        win = client.post(path, json={"choice": "heads"}).get_json()
        assert win["run"]["current_game"] == "rps"
        assert win["run"]["rounds_cleared"] == 1

        tie = client.post(path, json={"choice": "rock"}).get_json()
        assert tie["outcome"]["tie"] is True
        assert tie["run"] == win["run"]

        loss = client.post(path, json={"choice": "scissors"}).get_json()
        assert loss["run"]["status"] == "lost"
        assert loss["run"]["rounds_cleared"] == 1

    assert client.post(path, json={"choice": "paper"}).status_code == 400
    assert client.get(f"/runs/{run_id}").get_json() == loss["run"]


def test_invalid_moves_preserve_run(client):
    """Reject missing choices, invalid guesses and premature Blackjack actions."""
    run = client.post("/runs").get_json()
    path = f"/runs/{run['run_id']}"

    assert client.post(f"{path}/play", json={}).status_code == 400
    assert client.post(f"{path}/play", json={"choice": "edge"}).status_code == 400
    assert client.post(f"{path}/blackjack", json={"action": "hit"}).status_code == 400
    assert client.get(path).get_json() == run


def test_play_missing_run(client):
    """An unknown run cannot accept a move."""
    response = client.post("/runs/missing/play", json={"choice": "heads"})
    assert response.status_code == 404


def test_standalone_dice_roll(client):
    """A player can roll the dice without starting a run."""
    with patch("games.random.randint", return_value=6):
        response = client.post("/games/dice_roll", json={"choice": 6})

    assert response.status_code == 200
    assert response.get_json() == {"player_choice": 6, "result": 6, "win": True}


def test_invalid_standalone_games(client):
    """Distinguish unknown games from missing or out-of-range choices."""
    assert client.post("/games/unknown", json={"choice": 1}).status_code == 404
    assert client.post("/games/dice_roll", json={}).status_code == 400
    assert client.post("/games/dice_roll", json={"choice": 7}).status_code == 400
