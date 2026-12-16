"""Tests for the game engine client."""

from types import SimpleNamespace

import pytest
import requests

from game_client import DEFAULT_URL, GameEngineClient, GameEngineError


class FakeSession:
    """Records requests and answers with a set status and body."""

    def __init__(self, status=200, body=None, error=None):
        self.status = status
        self.body = {"ok": True} if body is None else body
        self.error = error
        self.calls = []

    def request(self, method, url, json=None, timeout=None):
        """Pretend to send a request."""

        self.calls.append(
            {"method": method, "url": url, "json": json, "timeout": timeout}
        )

        if self.error:
            raise self.error

        return SimpleNamespace(status_code=self.status, json=self.read_body)

    def read_body(self):
        """Return the body, or fail like a page that is not JSON."""

        if isinstance(self.body, Exception):
            raise self.body

        return self.body


def make_client(**kwargs):
    """A client pointed at a fake game engine."""

    session = FakeSession(**kwargs)
    return GameEngineClient("http://engine:5001/", session=session), session


def test_url_comes_from_setting_or_environment(monkeypatch):
    """The address is taken from the argument, the environment, or the default."""

    monkeypatch.delenv("GAME_ENGINE_URL", raising=False)
    assert GameEngineClient(session=FakeSession()).base_url == DEFAULT_URL

    monkeypatch.setenv("GAME_ENGINE_URL", "http://game-engine:5001")
    assert GameEngineClient(session=FakeSession()).base_url == (
        "http://game-engine:5001"
    )
    assert GameEngineClient("http://x/", session=FakeSession()).base_url == "http://x"


def test_real_session_by_default():
    """Without a session passed in, a real requests session is used."""

    client = GameEngineClient("http://engine")

    assert isinstance(client.session, requests.Session)
    assert client.base_url == "http://engine"
    assert client.session is not None


def test_start_run_sends_the_name():
    """Starting a run posts the player's name."""

    client, session = make_client(body={"run_id": "r1", "status": "active"})

    assert client.start_run("Jay") == {"run_id": "r1", "status": "active"}
    assert session.calls[0]["method"] == "POST"
    assert session.calls[0]["url"] == "http://engine:5001/runs"
    assert session.calls[0]["json"] == {"player_name": "Jay"}
    assert session.calls[0]["timeout"] == 5


def test_each_route_uses_the_right_address():
    """Every call goes to its own game engine route."""

    client, session = make_client()

    client.get_run("r1")
    client.play_round("r1", "heads")
    client.blackjack_move("r1", "hit")
    client.play_single("dice_roll", 4)

    sent = [(call["method"], call["url"], call["json"]) for call in session.calls]

    assert sent == [
        ("GET", "http://engine:5001/runs/r1", None),
        ("POST", "http://engine:5001/runs/r1/play", {"choice": "heads"}),
        ("POST", "http://engine:5001/runs/r1/blackjack", {"action": "hit"}),
        ("POST", "http://engine:5001/games/dice_roll", {"choice": 4}),
    ]


def test_bad_blackjack_action_and_unknown_game():
    """Bad input is stopped before anything is sent."""

    client, session = make_client()

    with pytest.raises(GameEngineError) as action_error:
        client.blackjack_move("r1", "double")

    with pytest.raises(GameEngineError) as game_error:
        client.play_single("poker", "x")

    assert action_error.value.status == 400
    assert game_error.value.status == 404
    assert not session.calls


def test_engine_down():
    """A connection problem becomes a 503 error."""

    client, _ = make_client(error=requests.ConnectionError("refused"))

    with pytest.raises(GameEngineError) as error:
        client.start_run("Jay")

    assert error.value.status == 503
    assert "not reachable" in str(error.value)
    assert client.is_up() is False


def test_engine_errors_are_passed_on():
    """A 4xx keeps its status and message; a 5xx becomes 502."""

    client, _ = make_client(status=404, body={"error": "run not found"})

    with pytest.raises(GameEngineError) as missing:
        client.get_run("nope")

    client_500, _ = make_client(status=500, body={"error": "boom"})

    with pytest.raises(GameEngineError) as broken:
        client_500.get_run("r1")

    assert missing.value.status == 404
    assert str(missing.value) == "run not found"
    assert broken.value.status == 502


def test_odd_answers_from_the_engine():
    """Non-JSON answers and errors without a message are handled."""

    client, _ = make_client(body=ValueError("not json"))

    with pytest.raises(GameEngineError) as not_json:
        client.get_run("r1")

    client_list, _ = make_client(status=400, body=["weird"])

    with pytest.raises(GameEngineError) as no_message:
        client_list.get_run("r1")

    assert not_json.value.status == 502
    assert no_message.value.status == 400
    assert str(no_message.value) == "bad request"


def test_is_up_when_engine_answers():
    """The health check passes when the engine answers."""

    client, session = make_client(body={"status": "good"})

    assert client.is_up() is True
    assert session.calls[0]["url"] == "http://engine:5001/health"
    assert session.calls[0]["method"] == "GET"
