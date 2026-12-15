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


def guess_number(player_choice, upper_bound):
    """Guess a number between from 1 to upper bound"""
    if isinstance(player_choice, bool) or not isinstance(player_choice, int):
        raise ValueError(f"Choose an integer from 1 to {upper_bound}")
    if not 1 <= player_choice <= upper_bound:
        raise ValueError(f"Choose an integer from 1 to {upper_bound}")

    result = random.randint(1, upper_bound)
    return {
        "player_choice": player_choice,
        "result": result,
        "win": player_choice == result,
    }


def dice_roll(player_choice):
    """Roll a dice and check the player's outcome"""
    return guess_number(player_choice, 6)


def lucky_number(player_choice):
    """Pick a lucky number between 1 and 100"""
    return guess_number(player_choice, 100)
