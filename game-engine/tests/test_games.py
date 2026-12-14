"""Tests for the games"""

from unittest.mock import patch
import pytest
from games import coin_flip


@pytest.mark.parametrize(
    "choice, result, expected_win",
    [
        ("heads", "heads", True),
        ("heads", "tails", False),
        ("tails", "heads", False),
        ("tails", "tails", True),
    ],
)
def test_coin_flip(choice, result, expected_win):
    """Checking all four possible outcomes"""
    with patch("random.choice", return_value=result):
        outcome = coin_flip(choice)
    assert outcome == {
        "player_choice": choice,
        "result": result,
        "win": expected_win,
    }


def test_coin_flip_invalid():
    """Reject an invalid choice"""
    with pytest.raises(ValueError):
        coin_flip("Brown")
