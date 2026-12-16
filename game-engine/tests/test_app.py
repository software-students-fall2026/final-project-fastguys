"""Tests for the game engine Flask API."""

import pytest
from app import app


@pytest.fixture(name="client")
def client_fixture():
    """Create a Flask test client."""
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


def test_health(client):
    """Health check returns status good."""
    res = client.get("/health")
    assert res.status_code == 200
    assert res.get_json() == {"status": "good"}


def test_start_and_get_run(client):
    """Starting a run returns 201 and allows fetching by run_id."""
    start_res = client.post("/api/run/start", json={"player_name": "Pranay"})
    assert start_res.status_code == 201
    data = start_res.get_json()
    assert data["player_name"] == "Pranay"
    assert data["current_game"] == "coin_flip"

    get_res = client.get(f"/api/run/{data['run_id']}")
    assert get_res.status_code == 200
    assert get_res.get_json()["run_id"] == data["run_id"]


def test_get_missing_run(client):
    """Fetching a nonexistent run returns 404."""
    res = client.get("/api/run/nonexistent-id")
    assert res.status_code == 404


def test_record_result_and_blackjack(client):
    """Advancing to Blackjack hides deck over HTTP and accepts hit/stand."""
    run_id = client.post("/api/run/start", json={"player_name": "Tester"}).get_json()[
        "run_id"
    ]

    # Missing 'won' returns 400
    bad_res = client.post(f"/api/run/{run_id}/result", json={})
    assert bad_res.status_code == 400

    # Missing run returns 404
    missing_res = client.post("/api/run/missing/result", json={"won": True})
    assert missing_res.status_code == 404

    # Advance through coin_flip, rps, and dice_roll to reach blackjack
    for _ in range(3):
        res = client.post(f"/api/run/{run_id}/result", json={"won": True})
        assert res.status_code == 200

    bj_run = res.get_json()
    assert bj_run["current_game"] == "blackjack"
    assert "deck" not in bj_run["blackjack_state"]

    # Invalid action returns 400
    invalid_action = client.post(
        f"/api/run/{run_id}/blackjack", json={"action": "fold"}
    )
    assert invalid_action.status_code == 400

    # Stand resolves the Blackjack stage
    stand_res = client.post(f"/api/run/{run_id}/blackjack", json={"action": "stand"})
    assert stand_res.status_code == 200
    assert stand_res.get_json()["status"] in ("active", "lost")
