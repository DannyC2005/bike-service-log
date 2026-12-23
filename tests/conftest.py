import pytest
from fastapi.testclient import TestClient

from app.main import app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("BIKE_LOG_DB", str(tmp_path / "test.db"))
    return TestClient(app)


@pytest.fixture
def bike(client):
    return client.post("/bikes", json={"name": "Trail bike"}).json()


@pytest.fixture
def add_part(client, bike):
    def add(name="Chain", installed_on="2026-01-01", service_hours=10):
        body = {"name": name, "installed_on": installed_on, "service_hours": service_hours}
        return client.post(f"/bikes/{bike['id']}/parts", json=body).json()

    return add


@pytest.fixture
def upload(client):
    def send(*rows):
        text = "\n".join(["ride_id,bike,date,minutes", *rows])
        return client.post("/rides/import", content=text, headers={"Content-Type": "text/csv"})

    return send
