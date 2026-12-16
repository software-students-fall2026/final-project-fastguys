"""Talks to the game engine service."""

import os

import requests

DEFAULT_URL = "http://localhost:5001"
TIMEOUT_SECONDS = 5
GAMES = ("coin_flip", "rps", "dice_roll", "roulette", "lucky_number")
BLACKJACK_ACTIONS = ("hit", "stand")


class GameEngineError(Exception):
    """The game engine could not be reached or sent back an error."""

    def __init__(self, message, status=503):
        super().__init__(message)
        self.status = status


class GameEngineClient:
    """Sends requests to the game engine and returns its JSON answers."""

    def __init__(self, base_url=None, session=None):
        url = base_url or os.environ.get("GAME_ENGINE_URL") or DEFAULT_URL
        self.base_url = url.rstrip("/")
        self.session = session or requests.Session()

    def _send(self, method, path, body=None):
        """Make one request and return the JSON answer."""

        try:
            response = self.session.request(
                method,
                f"{self.base_url}{path}",
                json=body,
                timeout=TIMEOUT_SECONDS,
            )
        except requests.RequestException as exc:
            raise GameEngineError("game engine is not reachable") from exc

        try:
            data = response.json()
        except ValueError as exc:
            raise GameEngineError("game engine sent back bad data", 502) from exc

        if response.status_code >= 500:
            raise GameEngineError("game engine had a problem", 502)

        if response.status_code >= 400:
            message = data.get("error", "bad request") if isinstance(data, dict) else ""
            raise GameEngineError(message or "bad request", response.status_code)

        return data

    def is_up(self):
        """Return True if the game engine answers its health check."""

        try:
            self._send("GET", "/health")
        except GameEngineError:
            return False

        return True

    def start_run(self, player_name):
        """Start a new run for a player."""
        return self._send("POST", "/runs", {"player_name": player_name})

    def get_run(self, run_id):
        """Look up a run."""
        return self._send("GET", f"/runs/{run_id}")

    def play_round(self, run_id, choice):
        """Play the current round of a run with the player's choice."""
        return self._send("POST", f"/runs/{run_id}/play", {"choice": choice})

    def blackjack_move(self, run_id, action):
        """Hit or stand during the blackjack round of a run."""

        if action not in BLACKJACK_ACTIONS:
            raise GameEngineError("action must be hit or stand", 400)

        return self._send("POST", f"/runs/{run_id}/blackjack", {"action": action})

    def play_single(self, game, choice):
        """Play one game on its own, outside of a run."""

        if game not in GAMES:
            raise GameEngineError("unknown game", 404)

        return self._send("POST", f"/games/{game}", {"choice": choice})
