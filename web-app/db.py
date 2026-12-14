"""Connects the web app to MongoDB."""

import os

from pymongo import MongoClient
from pymongo.errors import PyMongoError

DEFAULT_URI = "mongodb://localhost:27017"
DEFAULT_DB_NAME = "one_in_a_million"


def get_settings(env=None):
    """Read the database address and name from environment variables."""

    env = os.environ if env is None else env

    uri = env.get("MONGO_URI") or DEFAULT_URI
    db_name = env.get("DB_NAME") or DEFAULT_DB_NAME

    return uri, db_name


def connect(env=None, client_class=MongoClient):
    """Open a connection and return the database."""

    uri, db_name = get_settings(env)
    client = client_class(uri, serverSelectionTimeoutMS=3000)

    return client[db_name]


def is_connected(database):
    """Return True if the database answers a ping."""

    if database is None:
        return False

    try:
        database.client.admin.command("ping")
    except PyMongoError:
        return False

    return True
