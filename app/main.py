import sqlite3
from pathlib import Path
from typing import Annotated

from fastapi import Body, Depends, FastAPI, HTTPException, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from .database import get_db
from .importer import ImportProblem, import_rides
from .maintenance import part_statuses
from .schemas import (
    Bike,
    BikeIn,
    ImportResult,
    MonthHours,
    Part,
    PartIn,
    PartStatus,
    Ride,
    ServiceIn,
)

STATIC = Path(__file__).parent / "static"

app = FastAPI(title="Bike Service Log")
app.mount("/static", StaticFiles(directory=STATIC), name="static")
Database = Annotated[sqlite3.Connection, Depends(get_db)]


def require_bike(db: sqlite3.Connection, bike_id: int) -> None:
    if not db.execute("SELECT 1 FROM bikes WHERE id = ?", (bike_id,)).fetchone():
        raise HTTPException(404, "Bike not found")


@app.get("/", include_in_schema=False)
def home() -> FileResponse:
    return FileResponse(STATIC / "index.html")


@app.get("/bikes")
def list_bikes(db: Database) -> list[Bike]:
    return [Bike(**row) for row in db.execute("SELECT id, name FROM bikes ORDER BY name")]


@app.post("/bikes", status_code=201)
def add_bike(bike: BikeIn, db: Database) -> Bike:
    try:
        with db:
            cursor = db.execute("INSERT INTO bikes (name) VALUES (?)", (bike.name,))
    except sqlite3.IntegrityError:
        raise HTTPException(409, f"There is already a bike called '{bike.name}'")
    return Bike(id=cursor.lastrowid, name=bike.name)


@app.get("/bikes/{bike_id}/hours")
def hours_by_month(bike_id: int, db: Database) -> list[MonthHours]:
    require_bike(db, bike_id)
    rows = db.execute(
        # Dates are saved as 2026-05-31, so the first 7 characters are the month.
        "SELECT substr(ridden_on, 1, 7) AS month, ROUND(SUM(minutes) / 60.0, 1) AS hours"
        " FROM rides WHERE bike_id = ? GROUP BY month ORDER BY month",
        (bike_id,),
    )
    return [MonthHours(**row) for row in rows]


@app.post("/bikes/{bike_id}/parts", status_code=201)
def add_part(bike_id: int, part: PartIn, db: Database) -> Part:
    require_bike(db, bike_id)
    with db:
        cursor = db.execute(
            "INSERT INTO parts (bike_id, name, installed_on, service_hours) VALUES (?, ?, ?, ?)",
            (bike_id, part.name, part.installed_on.isoformat(), part.service_hours),
        )
    return Part(id=cursor.lastrowid, bike_id=bike_id, **part.model_dump())


@app.post("/parts/{part_id}/services", status_code=204)
def record_service(part_id: int, service: ServiceIn, db: Database) -> None:
    part = db.execute("SELECT installed_on FROM parts WHERE id = ?", (part_id,)).fetchone()
    if not part:
        raise HTTPException(404, "Part not found")
    serviced_on = service.serviced_on.isoformat()
    if serviced_on < part["installed_on"]:
        raise HTTPException(422, "A part can't be serviced before it was installed")
    with db:
        db.execute(
            "INSERT INTO services (part_id, serviced_on) VALUES (?, ?) ON CONFLICT DO NOTHING",
            (part_id, serviced_on),
        )


@app.get("/rides")
def list_rides(
    db: Database,
    bike_id: int | None = None,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> list[Ride]:
    rows = db.execute(
        "SELECT external_id AS ride_id, bike_id, ridden_on, minutes FROM rides"
        " WHERE :bike_id IS NULL OR bike_id = :bike_id"
        " ORDER BY ridden_on DESC, id DESC LIMIT :limit",
        {"bike_id": bike_id, "limit": limit},
    )
    return [Ride(**row) for row in rows]


@app.post("/rides/import")
def upload_rides(
    csv_text: Annotated[str, Body(media_type="text/csv", max_length=1_000_000)], db: Database
) -> ImportResult:
    try:
        added, already_there = import_rides(db, csv_text)
    except ImportProblem as problem:
        raise HTTPException(422, problem.errors)
    return ImportResult(added=added, already_there=already_there)


@app.get("/parts/status")
def status(db: Database) -> list[PartStatus]:
    return [PartStatus(**row) for row in part_statuses(db)]
