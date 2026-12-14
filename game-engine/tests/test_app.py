"""Tests for the game engine Flask application."""

from app import app


def test_health():
    """Verify that the health endpoint returns a successful response."""
    client = app.test_client()
    response = client.get("/health")

    assert response.status_code == 200
    assert response.get_json() == {"status": "good"}
