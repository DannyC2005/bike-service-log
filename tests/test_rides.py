import pytest


@pytest.fixture
def two_bikes(client, bike, upload):
    other = client.post("/bikes", json={"name": "Road bike"}).json()
    upload(
        "a,Trail bike,2026-01-10,60",
        "b,Road bike,2026-01-20,45",
        "c,Trail bike,2026-02-01,90",
        "d,Trail bike,2026-02-15,30",
    )
    return bike, other


def ride_ids(response):
    assert response.status_code == 200
    return [ride["ride_id"] for ride in response.json()]


def test_rides_are_newest_first(client, two_bikes):
    assert ride_ids(client.get("/rides")) == ["d", "c", "b", "a"]


def test_rides_for_one_bike(client, two_bikes):
    trail, _ = two_bikes
    assert ride_ids(client.get("/rides", params={"bike_id": trail["id"]})) == ["d", "c", "a"]


def test_ride_limit(client, two_bikes):
    assert ride_ids(client.get("/rides", params={"limit": 2})) == ["d", "c"]
    assert client.get("/rides", params={"limit": 0}).status_code == 422
    assert client.get("/rides", params={"limit": 101}).status_code == 422


def test_hours_by_month(client, two_bikes):
    trail, _ = two_bikes
    assert client.get(f"/bikes/{trail['id']}/hours").json() == [
        {"month": "2026-01", "hours": 1.0},
        {"month": "2026-02", "hours": 2.0},
    ]


def test_hours_for_a_missing_bike(client):
    assert client.get("/bikes/99/hours").status_code == 404
