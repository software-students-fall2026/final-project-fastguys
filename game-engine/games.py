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


def rps(player_choice):
    """Play rock-paper-scissors and check the player's outcome"""
    choices = ("rock", "paper", "scissors")
    if player_choice not in choices:
        raise ValueError("Choose 'rock', 'paper' or 'scissors'")
    result = random.choice(choices)
    beats = {"rock": "scissors", "paper": "rock", "scissors": "paper"}
    return {
        "player_choice": player_choice,
        "result": result,
        "win": beats[player_choice] == result,
        "tie": player_choice == result,
    }
