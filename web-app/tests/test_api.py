"""Tests for the web app's game routes."""

from types import SimpleNamespace

import mongomock
import pytest
from pymongo.errors import ServerSelectionTimeoutError

import app as web_app
from game_client import GameEngineError
from store import get_player, runs_for_player


class FakeEngine:
    """Stands in for the game engine with set answers."""

    def __init__(self):
        self.answers = {}
        self.error = None
        self.calls = []

    def _answer(self, name, *args):
        self.calls.append((name, *args))

        if self.error:
            raise self.error

        return self.answers.get(name, {})

    def start_run(self, player_name):
        """Pretend to start a run."""
        return self._answer("start_run", player_name)

    def get_run(self, run_id):
        """Return the current stage for the browser."""
        return self._answer("get_run", run_id)

    def play_round(self, run_id, choice):
        """Pretend to play a round."""
        return self._answer("play_round", run_id, choice)

    def blackjack_move(self, run_id, action):
        """Pretend to hit or stand."""
        return self._answer("blackjack_move", run_id, action)

    def play_single(self, game, choice):
        """Pretend to play one game."""
        return self._answer("play_single", game, choice)


def run_state(status, rounds=2, run_id="r1"):
    """A run as the game engine describes it."""
    return {
        "run_id": run_id,
        "player_name": "Jay",
        "rounds_cleared": rounds,
        "status": status,
    }


def fail(*_args, **_kwargs):
    """Act like the database is down."""
    raise ServerSelectionTimeoutError("database is down")


@pytest.fixture(name="setup")
def fixture_setup(monkeypatch):
    """A test client with a fake engine and an empty database."""

    engine = FakeEngine()
    database = mongomock.MongoClient().one_in_a_million

    monkeypatch.setattr(web_app, "engine", engine)
    monkeypatch.setattr(web_app, "db", database)
    web_app.app.config["TESTING"] = True

    return SimpleNamespace(http=web_app.app.test_client(), engine=engine, db=database)


def test_start_run_saves_player_and_returns_run(setup):
    """Starting a run saves the player and passes on the engine's run."""

    setup.engine.answers["start_run"] = run_state("active", rounds=0)

    response = setup.http.post("/api/runs", json={"player_name": "  Jay "})

    assert response.status_code == 201
    assert response.get_json()["run_id"] == "r1"
    assert setup.engine.calls == [("start_run", "Jay")]
    assert get_player(setup.db, "Jay")["runs_played"] == 0


def test_start_run_rejects_bad_names(setup):
    """A missing or bad name is rejected before the engine is called."""

    for body in ({}, {"player_name": ""}, {"player_name": "x" * 21}, ["Jay"]):
        response = setup.http.post("/api/runs", json=body)
        assert response.status_code == 400

    assert not setup.engine.calls
    assert setup.db.players.count_documents({}) == 0


def test_start_run_works_when_database_is_down(setup, monkeypatch):
    """A database problem does not stop the game from starting."""

    monkeypatch.setattr(setup.db.players, "update_one", fail)
    setup.engine.answers["start_run"] = run_state("active", rounds=0)

    response = setup.http.post("/api/runs", json={"player_name": "Jay"})

    assert response.status_code == 201
    assert response.get_json()["status"] == "active"
    assert setup.engine.calls == [("start_run", "Jay")]


def test_play_round_mid_run_does_not_save(setup):
    """A round that keeps the run going saves nothing."""

    setup.engine.answers["play_round"] = {
        "result": {"won": True},
        "run": run_state("active"),
    }

    response = setup.http.post("/api/runs/r1/play", json={"choice": "heads"})

    assert response.status_code == 200
    assert "saved" not in response.get_json()
    assert setup.engine.calls == [("play_round", "r1", "heads")]
    assert setup.db.runs.count_documents({}) == 0


def test_losing_round_saves_the_run(setup):
    """When a run ends, it is saved to the leaderboard."""

    setup.engine.answers["play_round"] = {
        "result": {"won": False},
        "run": run_state("lost", rounds=3),
    }

    response = setup.http.post("/api/runs/r1/play", json={"choice": "rock"})

    assert response.status_code == 200
    assert response.get_json()["saved"] is True
    assert runs_for_player(setup.db, "Jay")[0]["rounds_cleared"] == 3
    assert get_player(setup.db, "Jay")["best_rounds"] == 3


def test_engine_answer_without_wrapper_is_also_saved(setup):
    """A bare run in the answer is understood too."""

    setup.engine.answers["play_round"] = run_state("won", rounds=5)

    response = setup.http.post("/api/runs/r1/play", json={"choice": 7})

    assert response.get_json()["saved"] is True
    assert response.get_json()["status"] == "won"
    assert get_player(setup.db, "Jay")["best_rounds"] == 5


def test_save_problem_is_reported_not_crashed(setup, monkeypatch):
    """If saving fails, the player still gets their result."""

    monkeypatch.setattr(setup.db.players, "update_one", fail)
    setup.engine.answers["play_round"] = {"run": run_state("lost")}

    response = setup.http.post("/api/runs/r1/play", json={"choice": "heads"})

    assert response.status_code == 200
    assert response.get_json()["saved"] is False
    assert response.get_json()["run"]["status"] == "lost"


def test_play_round_needs_a_choice(setup):
    """A round with no choice is rejected."""

    for body in ({}, ["heads"]):
        response = setup.http.post("/api/runs/r1/play", json=body)
        assert response.status_code == 400
        assert "choice" in response.get_json()["error"]

    assert not setup.engine.calls


def test_blackjack_moves_and_saves_at_the_end(setup):
    """Blackjack moves go to the engine, and a finished run is saved."""

    setup.engine.answers["blackjack_move"] = {"run": run_state("lost", rounds=3)}

    response = setup.http.post("/api/runs/r1/blackjack", json={"action": "stand"})

    assert response.status_code == 200
    assert response.get_json()["saved"] is True
    assert setup.engine.calls == [("blackjack_move", "r1", "stand")]
    assert setup.db.runs.count_documents({}) == 1


def test_play_single_game(setup):
    """A single game is passed to the engine and nothing is saved."""

    setup.engine.answers["play_single"] = {"won": True, "outcome": "heads"}

    response = setup.http.post("/api/games/coin_flip", json={"choice": "heads"})

    assert response.status_code == 200
    assert response.get_json() == {"won": True, "outcome": "heads"}
    assert setup.engine.calls == [("play_single", "coin_flip", "heads")]
    assert setup.db.runs.count_documents({}) == 0


def test_play_single_needs_a_choice(setup):
    """A single game with no choice is rejected."""

    response = setup.http.post("/api/games/coin_flip", json={})

    assert response.status_code == 400
    assert "choice" in response.get_json()["error"]
    assert not setup.engine.calls


def test_engine_errors_reach_the_page(setup):
    """Every route passes engine problems on with the right status."""

    setup.engine.error = GameEngineError("game engine is not reachable")

    responses = [
        setup.http.post("/api/runs", json={"player_name": "Jay"}),
        setup.http.post("/api/runs/r1/play", json={"choice": "heads"}),
        setup.http.post("/api/runs/r1/blackjack", json={"action": "hit"}),
        setup.http.post("/api/games/coin_flip", json={"choice": "heads"}),
    ]

    assert [response.status_code for response in responses] == [503] * 4
    assert all("not reachable" in r.get_json()["error"] for r in responses)
    assert len(setup.engine.calls) == 4


def test_browser_loss_shows_saved_score(setup):
    """End a run, open the scoreboard and count the result only once."""
    start = run_state("active", rounds=0)
    start["current_game"] = "coin_flip"
    setup.engine.answers["start_run"] = start
    page = setup.http.post("/start", data={"player_name": "Jay"}, follow_redirects=True)
    assert b"Choose heads or tails" in page.data

    lost = run_state("lost", rounds=0)
    setup.engine.answers["play_round"] = {
        "outcome": {"player_choice": "heads", "result": "tails", "win": False},
        "run": lost,
    }
    page = setup.http.post("/coinflip/result", data={"choice": "heads"})
    assert b'href="/game_over"' in page.data
    assert b'href="/"' in page.data

    setup.engine.answers["get_run"] = lost
    board = setup.http.get("/game_over")
    assert b"Jay cleared 0 of 5 rounds" in board.data
    assert get_player(setup.db, "Jay")["runs_played"] == 1


def test_browser_blackjack_and_final_round(setup):
    """Play a hand and follow the winning run through Lucky Number."""
    with setup.http.session_transaction() as session:
        session["run_id"] = "r1"

    hand = run_state("active", rounds=3)
    hand["current_game"] = "blackjack"
    hand["blackjack_state"] = {
        "player_hand": [
            {"rank": "K", "suit": "Hearts"},
            {"rank": "9", "suit": "Clubs"},
        ],
        "player_total": 19,
        "dealer_hand": [{"rank": "7", "suit": "Diamonds"}],
        "status": "playing",
    }
    setup.engine.answers["get_run"] = hand
    page = setup.http.get("/blackjack")
    assert b"K of Hearts" in page.data
    assert b'value="hit"' in page.data
    assert b'value="stand"' in page.data

    final = run_state("active", rounds=4)
    final["current_game"] = "lucky_number"
    setup.engine.answers["blackjack_move"] = final
    page = setup.http.post("/blackjack", data={"action": "stand"})
    assert setup.engine.calls[-1] == ("blackjack_move", "r1", "stand")
    assert b'href="/next"' in page.data

    setup.engine.answers["get_run"] = final
    page = setup.http.get("/next", follow_redirects=True)
    assert b"Choose a number between 1 and 100" in page.data
    won = run_state("won", rounds=5)
    setup.engine.answers["play_round"] = {
        "outcome": {"player_choice": 42, "result": 42, "win": True},
        "run": won,
    }
    page = setup.http.post("/lucky_number/result", data={"choice": "42"})
    assert setup.engine.calls[-1] == ("play_round", "r1", 42)
    assert b'href="/game_over"' in page.data
    setup.engine.answers["get_run"] = won
    assert b"5 of 5 rounds" in setup.http.get("/game_over").data
