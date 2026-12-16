"""Tests for the leaderboard."""

from datetime import datetime
from types import SimpleNamespace

import mongomock
import pytest
from pymongo.errors import ServerSelectionTimeoutError

import app as web_app
from store import save_player, save_run, top_players


def fresh_database():
    """A new in-memory database."""
    return mongomock.MongoClient().one_in_a_million


def add_run(database, run_id, name, rounds, joined=None):
    """Save one finished run for a player."""
    if joined:
        save_player(database, name, now=joined)
    save_run(
        database,
        {
            "run_id": run_id,
            "player_name": name,
            "rounds_cleared": rounds,
            "status": "won" if rounds == 6 else "lost",
        },
    )


def broken_find(*_args, **_kwargs):
    """Act like the database is down."""
    raise ServerSelectionTimeoutError("database is down")


@pytest.fixture(name="client")
def fixture_client(monkeypatch):
    """A test client whose database starts empty."""

    database = fresh_database()
    monkeypatch.setattr(web_app, "db", database)
    web_app.app.config["TESTING"] = True

    return SimpleNamespace(http=web_app.app.test_client(), db=database)


def test_ranks_by_best_run():
    """Players who got further rank higher."""

    database = fresh_database()

    add_run(database, "r1", "Ava", 2)
    add_run(database, "r2", "Ben", 5)
    add_run(database, "r3", "Cam", 3)

    board = top_players(database)

    assert [player["name"] for player in board] == ["Ben", "Cam", "Ava"]
    assert [player["rank"] for player in board] == [1, 2, 3]
    assert board[0]["best_rounds"] == 5


def test_ties_go_to_fewer_runs_then_earlier_join():
    """With the same best, fewer runs wins, then joining first."""

    database = fresh_database()

    add_run(database, "a1", "Ava", 4, joined=datetime(2026, 12, 1))
    add_run(database, "a2", "Ava", 1)
    add_run(database, "b1", "Ben", 4, joined=datetime(2026, 12, 2))
    add_run(database, "c1", "Cam", 4, joined=datetime(2026, 12, 3))

    names = [player["name"] for player in top_players(database)]

    assert names == ["Ben", "Cam", "Ava"]
    assert len(names) == 3
    assert top_players(database)[2]["runs_played"] == 2


def test_limit_and_players_without_runs():
    """Only players with runs show up, and only up to the limit."""

    database = fresh_database()

    save_player(database, "Lurker")
    for number in range(12):
        add_run(database, f"r{number}", f"Player {number}", number % 7)

    assert len(top_players(database)) == 10
    assert len(top_players(database, limit=3)) == 3
    assert "Lurker" not in [player["name"] for player in top_players(database, 50)]


def test_bad_limit_is_rejected():
    """The limit must be a positive whole number."""

    database = fresh_database()

    for bad in (0, -1, 2.5, "5", True):
        with pytest.raises(ValueError):
            top_players(database, limit=bad)

    assert not top_players(database)


def test_page_shows_ranked_players(client):
    """The leaderboard page lists players in order."""

    add_run(client.db, "r1", "Ava", 2)
    add_run(client.db, "r2", "Ben", 6)

    response = client.http.get("/leaderboard")
    page = response.get_data(as_text=True)

    assert response.status_code == 200
    assert page.index("Ben") < page.index("Ava")
    assert "6 of 6 rounds" in page
    assert "2 of 6 rounds" in page


def test_page_with_no_runs_yet(client):
    """An empty leaderboard invites the first player."""

    response = client.http.get("/leaderboard")
    page = response.get_data(as_text=True)

    assert response.status_code == 200
    assert "No runs yet" in page
    assert "<table" not in page


def test_page_when_database_is_down(client, monkeypatch):
    """A database problem shows a message instead of crashing."""

    monkeypatch.setattr(client.db.players, "find", broken_find)

    response = client.http.get("/leaderboard")
    page = response.get_data(as_text=True)

    assert response.status_code == 503
    assert "not available right now" in page
    assert "Back to home" in page


def test_player_names_are_escaped(client):
    """A name with HTML in it is shown as text, not run as code."""

    add_run(client.db, "r1", "<b>Hacker</b>", 3)

    page = client.http.get("/leaderboard").get_data(as_text=True)

    assert "&lt;b&gt;Hacker&lt;/b&gt;" in page
    assert "<b>Hacker</b>" not in page
    assert "3 of 6 rounds" in page
