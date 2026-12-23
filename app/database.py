import os
import sqlite3
from collections.abc import Iterator

SCHEMA = """
CREATE TABLE IF NOT EXISTS bikes (
    id   INTEGER PRIMARY KEY,
    name TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS rides (
    id          INTEGER PRIMARY KEY,
    external_id TEXT NOT NULL UNIQUE,
    bike_id     INTEGER NOT NULL REFERENCES bikes(id),
    ridden_on   TEXT NOT NULL,
    minutes     INTEGER NOT NULL CHECK (minutes > 0)
);
CREATE INDEX IF NOT EXISTS rides_by_bike_and_date ON rides (bike_id, ridden_on);
CREATE TABLE IF NOT EXISTS parts (
    id            INTEGER PRIMARY KEY,
    bike_id       INTEGER NOT NULL REFERENCES bikes(id),
    name          TEXT NOT NULL,
    installed_on  TEXT NOT NULL,
    service_hours INTEGER NOT NULL CHECK (service_hours > 0)
);
CREATE TABLE IF NOT EXISTS services (
    id          INTEGER PRIMARY KEY,
    part_id     INTEGER NOT NULL REFERENCES parts(id),
    serviced_on TEXT NOT NULL,
    UNIQUE (part_id, serviced_on)
);
"""


def connect(path: str) -> sqlite3.Connection:
    # FastAPI may open and close a request's connection on different threads.
    connection = sqlite3.connect(path, check_same_thread=False)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.executescript(SCHEMA)
    return connection


def get_db() -> Iterator[sqlite3.Connection]:
    connection = connect(os.environ.get("BIKE_LOG_DB", "bike.db"))
    try:
        yield connection
    finally:
        connection.close()
