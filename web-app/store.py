"""Saves players and finished runs to MongoDB."""

from datetime import datetime, timezone

PLAYERS = "players"
RUNS = "runs"
FINISHED = ("won", "lost")
ROUNDS_TOTAL = 6
MAX_NAME_LENGTH = 20


def clean_name(name):
    """Return a tidy player name, or None if it is not usable."""

    if not isinstance(name, str):
        return None

    name = " ".join(name.split())

    if not name or len(name) > MAX_NAME_LENGTH:
        return None

    return name


def save_player(database, name, now=None):
    """Add a player if they are new and return their cleaned name."""

    name = clean_name(name)

    if name is None:
        raise ValueError(f"name must be 1 to {MAX_NAME_LENGTH} characters")

    database[PLAYERS].update_one(
        {"name": name},
        {
            "$setOnInsert": {
                "name": name,
                "joined_at": now or datetime.now(timezone.utc),
                "runs_played": 0,
                "best_rounds": 0,
            }
        },
        upsert=True,
    )

    return name


def save_run(database, run, now=None):
    """Save a finished run once and update the player's stats.

    Returns True if the run was new, False if it was already saved.
    """

    if not isinstance(run, dict) or run.get("status") not in FINISHED:
        raise ValueError("only finished runs can be saved")

    name = save_player(database, run.get("player_name"), now=now)
    rounds = int(run.get("rounds_cleared", 0))

    result = database[RUNS].update_one(
        {"run_id": run["run_id"]},
        {
            "$setOnInsert": {
                "run_id": run["run_id"],
                "player_name": name,
                "rounds_cleared": rounds,
                "status": run["status"],
                "finished_at": now or datetime.now(timezone.utc),
            }
        },
        upsert=True,
    )

    if result.upserted_id is None:
        return False

    database[PLAYERS].update_one(
        {"name": name},
        {"$inc": {"runs_played": 1}, "$max": {"best_rounds": rounds}},
    )

    return True


def get_player(database, name):
    """Return a player's saved record, or None."""

    return database[PLAYERS].find_one({"name": clean_name(name)}, {"_id": 0})


def runs_for_player(database, name):
    """Return a player's finished runs, newest first."""

    cursor = database[RUNS].find({"player_name": clean_name(name)}, {"_id": 0})

    return list(cursor.sort("finished_at", -1))


def top_players(database, limit=10):
    """Return the best players, ranked by how far they got.

    Ties go to whoever needed fewer runs, then whoever joined first.
    """

    if not isinstance(limit, int) or isinstance(limit, bool) or limit < 1:
        raise ValueError("limit must be a positive whole number")

    cursor = (
        database[PLAYERS]
        .find({"runs_played": {"$gt": 0}}, {"_id": 0})
        .sort([("best_rounds", -1), ("runs_played", 1), ("joined_at", 1)])
        .limit(limit)
    )

    return [{"rank": rank, **player} for rank, player in enumerate(cursor, start=1)]
