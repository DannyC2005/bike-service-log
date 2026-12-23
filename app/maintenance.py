import sqlite3

SOON = 0.8  # warn once a part has used 80% of its hours

# A ride counts toward a part if it happened on or after the day the part went on
# the bike, and after the day it was last serviced. The LEFT JOINs keep parts that
# have no rides or no services yet.
STATUS_QUERY = """
SELECT parts.id, parts.name AS part, bikes.name AS bike, parts.service_hours,
       COALESCE(SUM(rides.minutes), 0) AS minutes
FROM parts
JOIN bikes ON bikes.id = parts.bike_id
LEFT JOIN (
    SELECT part_id, MAX(serviced_on) AS last_service FROM services GROUP BY part_id
) latest ON latest.part_id = parts.id
LEFT JOIN rides ON rides.bike_id = parts.bike_id
    AND rides.ridden_on >= parts.installed_on
    AND (latest.last_service IS NULL OR rides.ridden_on > latest.last_service)
GROUP BY parts.id
"""


def label(minutes: int, service_hours: int) -> str:
    used = minutes / (service_hours * 60)
    if used >= 1:
        return "due"
    return "soon" if used >= SOON else "ok"


def part_statuses(db: sqlite3.Connection) -> list[dict]:
    rows = db.execute(STATUS_QUERY).fetchall()
    # Most worn first
    rows.sort(key=lambda row: row["minutes"] / row["service_hours"], reverse=True)
    return [
        {
            "part_id": row["id"],
            "part": row["part"],
            "bike": row["bike"],
            "hours_since_service": round(row["minutes"] / 60, 1),
            "service_hours": row["service_hours"],
            "status": label(row["minutes"], row["service_hours"]),
        }
        for row in rows
    ]
