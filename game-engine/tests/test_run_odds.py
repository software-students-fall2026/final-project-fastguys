"""Tests for cumulative odds and the chance of reaching each game"""

import pytest
from run_odds import cumulative_odds, reach_odds


@pytest.mark.parametrize(
    "rounds_cleared, expected",
    [
        (0, 1),
        (1, 1 / 2),
        (2, 1 / 4),
        (3, 1 / 24),
        (4, 1 / 50),
        (5, 1 / 5000),
    ],
)
def test_cumulative_odds(rounds_cleared, expected):
    """Check the probability of winning N consecutive games"""
    assert cumulative_odds(rounds_cleared) == pytest.approx(expected)


@pytest.mark.parametrize(
    "game, expected_odds",
    [
        ("coin_flip", 1),
        ("rps", 1 / 2),
        ("dice_roll", 1 / 4),
        ("blackjack", 1 / 24),
        ("lucky_number", 1 / 50),
    ],
)
def test_reach_odds(game, expected_odds):
    """Check the probability of reaching each game"""
    assert reach_odds(game) == pytest.approx(expected_odds)


@pytest.mark.parametrize("rounds_cleared", [-1, 6, "three", 1.5, True, None])
def test_invalid_rounds(rounds_cleared):
    """Reject invalid rounds"""
    with pytest.raises(ValueError):
        cumulative_odds(rounds_cleared)


@pytest.mark.parametrize("game", ["", "unknown", None])
def test_invalid_game(game):
    """Reject games that are not in the run"""
    with pytest.raises(ValueError):
        reach_odds(game)
