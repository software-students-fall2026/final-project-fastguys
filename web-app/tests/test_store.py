"""Tests for saving players and runs."""

from datetime import datetime

import mongomock
import pytest

from store import (
    MAX_NAME_LENGTH,
    clean_name,
    get_player,
    runs_for_player,
    save_player,
    save_run,
)

EARLY = datetime(2026, 12, 14, 12, 0)
LATE = datetime(2026, 12, 14, 13, 0)


def fresh_database():
    """A new in-memory database."""
    return mongomock.MongoClient().one_in_a_million


def finished_run(run_id="r1", name="Jay", rounds=3, status="lost"):
    """A run shaped like the game engine's runs."""
    return {
        "run_id": run_id,
        "player_name": name,
        "stage_index": rounds,
        "current_game": None,
        "rounds_cleared": rounds,
        "status": status,
        "blackjack_state": None,
    }


def test_clean_name_tidies_spaces():
    """Extra spaces are removed from names."""

    assert clean_name("  Jay  ") == "Jay"
    assert clean_name("Lucky   Jay") == "Lucky Jay"
    assert clean_name("x" * MAX_NAME_LENGTH) == "x" * MAX_NAME_LENGTH


def test_clean_name_rejects_bad_names():
    """Empty, too long or non-text names are rejected."""

    for bad in ("", "   ", None, 42, "x" * (MAX_NAME_LENGTH + 1)):
        assert clean_name(bad) is None


def test_save_player_adds_a_new_player():
    """A new player starts with no runs."""

    database = fresh_database()

    assert save_player(database, " Jay ", now=EARLY) == "Jay"
    assert get_player(database, "Jay") == {
        "name": "Jay",
        "joined_at": EARLY,
        "runs_played": 0,
        "best_rounds": 0,
    }
    assert database.players.count_documents({}) == 1


def test_save_player_twice_keeps_one_record():
    """Saving the same name again does not make a duplicate."""

    database = fresh_database()

    save_player(database, "Jay", now=EARLY)
    save_player(database, "Jay", now=LATE)

    assert database.players.count_documents({}) == 1
    assert get_player(database, "Jay")["joined_at"] == EARLY
    assert get_player(database, "Nobody") is None


def test_save_player_rejects_bad_names():
    """A bad name raises an error and saves nothing."""

    database = fresh_database()

    with pytest.raises(ValueError):
        save_player(database, "")

    with pytest.raises(ValueError):
        save_player(database, None)

    assert database.players.count_documents({}) == 0


def test_save_run_stores_a_finished_run():
    """A finished run is saved with the player's details."""

    database = fresh_database()

    assert save_run(database, finished_run(rounds=3), now=EARLY) is True

    runs = runs_for_player(database, "Jay")

    assert runs == [
        {
            "run_id": "r1",
            "player_name": "Jay",
            "rounds_cleared": 3,
            "status": "lost",
            "finished_at": EARLY,
        }
    ]
    assert get_player(database, "Jay")["runs_played"] == 1
    assert get_player(database, "Jay")["best_rounds"] == 3


def test_save_run_only_once():
    """Saving the same run twice does not count it twice."""

    database = fresh_database()

    assert save_run(database, finished_run()) is True
    assert save_run(database, finished_run()) is False
    assert database.runs.count_documents({}) == 1
    assert get_player(database, "Jay")["runs_played"] == 1


def test_best_rounds_keeps_the_highest():
    """A worse run does not lower the player's best."""

    database = fresh_database()

    save_run(database, finished_run("r1", rounds=4))
    save_run(database, finished_run("r2", rounds=1))
    save_run(database, finished_run("r3", rounds=5, status="won"))

    player = get_player(database, "Jay")

    assert player["runs_played"] == 3
    assert player["best_rounds"] == 5
    assert runs_for_player(database, "Jay")[0]["status"] in ("won", "lost")


def test_runs_come_back_newest_first():
    """A player's runs are listed newest first, and only theirs."""

    database = fresh_database()

    save_run(database, finished_run("old", rounds=1), now=EARLY)
    save_run(database, finished_run("new", rounds=2), now=LATE)
    save_run(database, finished_run("other", name="Sam"), now=LATE)

    runs = runs_for_player(database, "Jay")

    assert [run["run_id"] for run in runs] == ["new", "old"]
    assert all(run["player_name"] == "Jay" for run in runs)
    assert not runs_for_player(database, "Nobody")


def test_save_run_rejects_unfinished_runs():
    """Active runs and bad input are not saved."""

    database = fresh_database()

    for bad in (finished_run(status="active"), None, {"run_id": "x"}):
        with pytest.raises(ValueError):
            save_run(database, bad)

    assert database.runs.count_documents({}) == 0
    assert database.players.count_documents({}) == 0
