from flask import Flask, jsonify, render_template, url_for, request, redirect
from pymongo import MongoClient
import os
import uuid
from datetime import datetime, timezone

import requests

app = Flask(__name__)

MONGO_URI = os.getenv("MONGO_URI")
DB_NAME = os.getenv("DB_NAME")
GAME_ENGINE_URL = os.getenv("GAME_ENGINE_URL")
client = MongoClient(MONGO_URI)
db = client[DB_NAME] if DB_NAME else client["gamble"]

@app.route("/")
def index():
    """Render the home page."""
    return render_template("index.html")

@app.route("/blackjack")
def blackjack():
    """Render the blackjack game."""
    return render_template("blackjack.html")

@app.route("/coinflip")
def coinflip():
    """Render the coinflip game."""
    return render_template("coinflip.html")

@app.route("/diceroll")
def diceroll():
    """Render the dice roll game."""
    return render_template("diceroll.html")

@app.route("/rockpaperscissors")
def rockpaperscissors():
    """Render the rock,paper,scissors game."""
    return render_template("rockpaperscissors.html")

@app.route("/roulette")
def roulette():
    """Render the roulette game."""
    return render_template("roulette.html")

@app.route("/leaderboard")
def leaderboard():
    """Render the leaderboard page."""
    return render_template("leaderboard.html")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
