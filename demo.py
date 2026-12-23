"""Fills an empty database with a made-up bike so the page has something to show."""

import os
from pathlib import Path

from app.database import connect
from app.importer import import_rides

db = connect(os.environ.get("BIKE_LOG_DB", "bike.db"))
if db.execute("SELECT 1 FROM bikes").fetchone():
    raise SystemExit("There are already bikes in this database, so nothing was added.")

with db:
    bike = db.execute("INSERT INTO bikes (name) VALUES ('Trail bike')").lastrowid
    for name, hours in [("Fork lowers", 50), ("Chain", 15), ("Brake pads", 12), ("Tire sealant", 25)]:
        db.execute(
            "INSERT INTO parts (bike_id, name, installed_on, service_hours) VALUES (?, ?, '2026-09-01', ?)",
            (bike, name, hours),
        )
added, _ = import_rides(db, Path(__file__).with_name("sample-rides.csv").read_text())
print(f"Added 1 bike, 4 parts and {added} rides.")
