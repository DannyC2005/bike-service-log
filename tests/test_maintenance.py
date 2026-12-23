import pytest

from app.maintenance import label


@pytest.mark.parametrize(
    ("minutes", "expected"), [(0, "ok"), (479, "ok"), (480, "soon"), (599, "soon"), (600, "due"), (900, "due")]
)
def test_label_changes_at_80_and_100_percent(minutes, expected):
    assert label(minutes, service_hours=10) == expected


def test_part_with_no_rides_is_listed(client, add_part):
    add_part()
    assert client.get("/parts/status").json() == [
        {
            "part_id": 1,
            "part": "Chain",
            "bike": "Trail bike",
            "hours_since_service": 0,
            "service_hours": 10,
            "status": "ok",
        }
    ]


def test_rides_before_the_part_was_installed_do_not_count(client, add_part, upload):
    add_part(installed_on="2026-02-01")
    upload("before,Trail bike,2026-01-31,600", "same-day,Trail bike,2026-02-01,60")
    assert client.get("/parts/status").json()[0]["hours_since_service"] == 1


def test_a_service_resets_the_hours(client, add_part, upload):
    part = add_part()
    upload("a,Trail bike,2026-02-01,600", "b,Trail bike,2026-02-10,60")
    assert client.get("/parts/status").json()[0]["status"] == "due"

    client.post(f"/parts/{part['id']}/services", json={"serviced_on": "2026-02-01"})
    assert client.get("/parts/status").json()[0]["hours_since_service"] == 1


def test_several_services_do_not_count_rides_twice(client, add_part, upload):
    part = add_part()
    upload("a,Trail bike,2026-02-10,60")
    for day in ("2026-01-05", "2026-01-20", "2026-01-20"):
        client.post(f"/parts/{part['id']}/services", json={"serviced_on": day})
    assert client.get("/parts/status").json()[0]["hours_since_service"] == 1


def test_most_worn_part_comes_first(client, add_part, upload):
    add_part("Fork", service_hours=50)
    add_part("Brake pads", service_hours=5)
    upload("a,Trail bike,2026-02-01,240")
    assert [part["part"] for part in client.get("/parts/status").json()] == ["Brake pads", "Fork"]
