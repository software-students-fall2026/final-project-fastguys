"""Tests for the probability of winning games"""

import pytest
from odds import game_odds


@pytest.mark.parametrize(
    "game, expected_odds",
    [
        ("coin_flip", 1 / 2),
        ("rps", 1 / 2),
        ("dice_roll", 1 / 6),
        ("blackjack", 0.48),
        ("lucky_number", 1 / 100),
    ],
)
def test_game_odds(game, expected_odds):
    """Check the odds of winning each game"""
    assert game_odds(game) == pytest.approx(expected_odds)


@pytest.mark.parametrize("game", ["unknown", "", None])
def test_unknown_game(game):
    """Reject unknown games"""
    with pytest.raises(ValueError):
        game_odds(game)
