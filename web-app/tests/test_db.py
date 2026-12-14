"""Tests for the MongoDB connection."""

import importlib
from types import SimpleNamespace

import mongomock
from pymongo.errors import ServerSelectionTimeoutError

import app as web_app
from db import DEFAULT_DB_NAME, DEFAULT_URI, connect, get_settings, is_connected


def fail_ping(name):
    """Act like the server cannot be reached."""
    raise ServerSelectionTimeoutError(f"no answer to {name}")


def failing_database():
    """A database whose server is down."""
    admin = SimpleNamespace(command=fail_ping)
    return SimpleNamespace(client=SimpleNamespace(admin=admin))


def test_settings_come_from_environment():
    """MONGO_URI and DB_NAME are read from the environment."""

    env = {"MONGO_URI": "mongodb://mongodb:27017", "DB_NAME": "games"}
    uri, db_name = get_settings(env)

    assert uri == "mongodb://mongodb:27017"
    assert db_name == "games"
    assert get_settings(env) == (uri, db_name)


def test_settings_fall_back_to_defaults():
    """Missing or blank settings use the defaults."""

    assert get_settings({}) == (DEFAULT_URI, DEFAULT_DB_NAME)
    assert get_settings({"MONGO_URI": "", "DB_NAME": ""}) == (
        DEFAULT_URI,
        DEFAULT_DB_NAME,
    )
    assert get_settings({"DB_NAME": "games"}) == (DEFAULT_URI, "games")


def test_settings_read_real_environment(monkeypatch):
    """With nothing passed in, the real environment is used."""

    monkeypatch.setenv("MONGO_URI", "mongodb://example:27017")
    monkeypatch.setenv("DB_NAME", "from_env")

    assert get_settings() == ("mongodb://example:27017", "from_env")

    monkeypatch.delenv("DB_NAME")

    assert get_settings()[1] == DEFAULT_DB_NAME


def test_connect_returns_named_database():
    """connect opens the database named in the settings."""

    env = {"MONGO_URI": "mongodb://mongodb:27017", "DB_NAME": "games"}
    database = connect(env, client_class=mongomock.MongoClient)

    assert database.name == "games"
    assert isinstance(database, mongomock.Database)

    database.players.insert_one({"name": "Jay"})

    assert database.players.find_one({}, {"_id": 0}) == {"name": "Jay"}


def test_is_connected():
    """Only a database that answers a ping counts as connected."""

    database = mongomock.MongoClient().one_in_a_million

    assert is_connected(database) is True
    assert is_connected(None) is False
    assert is_connected(failing_database()) is False


def test_app_uses_the_shared_connection(monkeypatch):
    """The web app opens the database named in DB_NAME."""

    monkeypatch.setenv("DB_NAME", "from_app")

    importlib.reload(web_app)

    assert web_app.db.name == "from_app"
    assert web_app.app.name == "app"
    assert web_app.app.test_client().get("/").status_code == 200
