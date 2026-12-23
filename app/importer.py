"""Reads rides from a CSV file with the columns ride_id, bike, date, minutes.

The whole file is checked before anything is saved, so a bad row never leaves
half an import behind. Importing the same file twice adds nothing the second time.
"""

import csv
import io
import sqlite3
from datetime import date

COLUMNS = {"ride_id", "bike", "date", "minutes"}


class ImportProblem(Exception):
    def __init__(self, errors: list[str]):
        super().__init__("; ".join(errors))
        self.errors = errors


def parse(text: str, bike_ids: dict[str, int]) -> list[tuple[str, int, str, int]]:
    reader = csv.DictReader(io.StringIO(text))
    missing = COLUMNS - set(reader.fieldnames or [])
    if missing:
        raise ImportProblem([f"Missing columns: {', '.join(sorted(missing))}"])

    rides, errors = [], []
    for row in reader:
        line = reader.line_num
        ride_id = (row["ride_id"] or "").strip()
        bike = (row["bike"] or "").strip()
        problems = []

        if not ride_id:
            problems.append("ride_id is empty")
        if bike not in bike_ids:
            problems.append(f"no bike called '{bike}'")
        try:
            ridden_on = date.fromisoformat((row["date"] or "").strip())
        except ValueError:
            problems.append("date must look like 2026-05-31")
        try:
            minutes = int(row["minutes"] or "")
            if minutes <= 0:
                raise ValueError
        except ValueError:
            problems.append("minutes must be a whole number above 0")

        if problems:
            errors.append(f"Line {line}: {', '.join(problems)}")
        else:
            rides.append((ride_id, bike_ids[bike], ridden_on.isoformat(), minutes))

    if errors:
        raise ImportProblem(errors)
    return rides


def import_rides(db: sqlite3.Connection, text: str) -> tuple[int, int]:
    bike_ids = {row["name"]: row["id"] for row in db.execute("SELECT id, name FROM bikes")}
    rides = parse(text, bike_ids)
    added = already_there = 0
    conflicts = []

    with db:  # commits at the end, or rolls everything back on an error
        for ride in rides:
            cursor = db.execute(
                "INSERT INTO rides (external_id, bike_id, ridden_on, minutes) VALUES (?, ?, ?, ?)"
                " ON CONFLICT (external_id) DO NOTHING",
                ride,
            )
            if cursor.rowcount:
                added += 1
                continue
            saved = db.execute(
                "SELECT external_id, bike_id, ridden_on, minutes FROM rides WHERE external_id = ?",
                (ride[0],),
            ).fetchone()
            if tuple(saved) == ride:
                already_there += 1
            else:
                conflicts.append(f"Ride {ride[0]} is already saved with different details")
        if conflicts:
            raise ImportProblem(conflicts)

    return added, already_there
