def test_bike_names_are_unique(client, bike):
    assert client.get("/bikes").json() == [bike]
    assert client.post("/bikes", json={"name": " Trail bike "}).status_code == 409


def test_blank_bike_name(client):
    assert client.post("/bikes", json={"name": "  "}).status_code == 422


def test_part_needs_a_real_bike(client):
    body = {"name": "Chain", "installed_on": "2026-01-01", "service_hours": 10}
    assert client.post("/bikes/99/parts", json=body).status_code == 404


def test_service_checks(client, add_part):
    part = add_part(installed_on="2026-02-01")
    early = client.post(f"/parts/{part['id']}/services", json={"serviced_on": "2026-01-01"})
    assert early.status_code == 422
    assert client.post("/parts/99/services", json={"serviced_on": "2026-03-01"}).status_code == 404


def test_home_page(client):
    assert "Bike service log" in client.get("/").text
    assert client.get("/static/app.js").status_code == 200
