"""Game Logic for the games"""

import random


def coin_flip(player_choice):
    """Flip a coin and check the player's outcome"""
    sides = ("heads", "tails")
    if player_choice not in sides:
        raise ValueError("Choose 'heads' or 'tails'")
    result = random.choice(sides)
    return {
        "player_choice": player_choice,
        "result": result,
        "win": player_choice == result,
    }
