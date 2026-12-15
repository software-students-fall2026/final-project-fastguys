"""Probability calculations of winning each game"""

BLACKJACK_ODDS = 0.48


def game_odds(game):
    """Return the odds of winning a game."""

    odds = {
        "coin_flip": 1 / 2,
        "rps": 1 / 2,
        "dice_roll": 1 / 6,
        "blackjack": BLACKJACK_ODDS,
        "lucky_number": 1 / 100,
    }
    if not isinstance(game, str) or game not in odds:
        raise ValueError("Unknown game")

    return odds[game]
