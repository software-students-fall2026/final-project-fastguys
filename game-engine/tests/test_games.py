"""Tests for the games"""

from unittest.mock import patch
import pytest
from games import coin_flip, rps, dice_roll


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


@pytest.mark.parametrize(
    "player, computer, expected",
    [
        ("rock", "paper", "lose"),
        ("rock", "rock", "tie"),
        ("rock", "scissors", "win"),
        ("paper", "rock", "win"),
        ("paper", "paper", "tie"),
        ("paper", "scissors", "lose"),
        ("scissors", "rock", "lose"),
        ("scissors", "paper", "win"),
        ("scissors", "scissors", "tie"),
    ],
)
def test_rps(player, computer, expected):
    """Checking all possible outcomes for rock-paper-scissors"""

    with patch("random.choice", return_value=computer):
        outcome = rps(player)

    assert outcome == {
        "player_choice": player,
        "result": computer,
        "win": expected == "win",
        "tie": expected == "tie",
    }


@pytest.mark.parametrize("choice", ["test", "", None, 123])
def test_rps_invalid(choice):
    """Reject invalid moves."""

    with pytest.raises(ValueError):
        rps(choice)


@pytest.mark.parametrize("choice", range(1, 7))
@pytest.mark.parametrize("result", range(1, 7))
def test_dice_roll(choice, result):
    """Checking all possible outcomes for dice roll"""

    with patch("random.randint", return_value=result):
        outcome = dice_roll(choice)

    assert outcome == {
        "player_choice": choice,
        "result": result,
        "win": choice == result,
    }


@pytest.mark.parametrize("choice", [0, 7, -1, "four", 3.14, None, True])
def test_dice_roll_invalid(choice):
    """Reject invalid guesses."""

    with patch("games.random.randint"):
        with pytest.raises(ValueError):
            dice_roll(choice)
