"""Cumulative odds calculator for a game engine"""

from math import prod

from odds import game_odds
from runs import STAGES


def cumulative_odds(rounds_cleared):
    """Calculate the probability of winning the first N games in a row"""
    if not isinstance(rounds_cleared, int) or rounds_cleared < 0:
        raise ValueError("rounds_cleared must be a non-negative integer")
    if isinstance(rounds_cleared, bool) or rounds_cleared > len(STAGES):
        raise ValueError("Invalid number of rounds")
    return prod(game_odds(game) for game in STAGES[:rounds_cleared])


def reach_odds(game):
    """Return the odds of reaching a specific game in the run"""
    if game not in STAGES:
        raise ValueError("Invalid game")
    return cumulative_odds(STAGES.index(game))
