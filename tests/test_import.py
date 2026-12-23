def test_the_same_file_twice_adds_nothing_the_second_time(bike, upload):
    rows = ["a,Trail bike,2026-02-01,60", "b,Trail bike,2026-02-02,30"]
    assert upload(*rows).json() == {"added": 2, "already_there": 0}
    assert upload(*rows).json() == {"added": 0, "already_there": 2}


def test_one_bad_row_saves_nothing(client, add_part, upload):
    add_part()
    response = upload("a,Trail bike,2026-02-01,60", "b,Trail bike,yesterday,-5")
    assert response.status_code == 422
    assert response.json()["detail"] == [
        "Line 3: date must look like 2026-05-31, minutes must be a whole number above 0"
    ]
    assert client.get("/parts/status").json()[0]["hours_since_service"] == 0


def test_a_changed_ride_is_reported_and_new_rows_are_rolled_back(client, add_part, upload):
    add_part()
    upload("a,Trail bike,2026-02-01,60")
    response = upload("b,Trail bike,2026-02-02,60", "a,Trail bike,2026-02-01,90")
    assert response.status_code == 422
    assert response.json()["detail"] == ["Ride a is already saved with different details"]
    assert client.get("/parts/status").json()[0]["hours_since_service"] == 1


def test_unknown_bike(bike, upload):
    assert "no bike called 'Road bike'" in upload("a,Road bike,2026-02-01,60").json()["detail"][0]


def test_short_row_is_an_error_not_a_crash(bike, upload):
    assert upload("a,Trail bike").status_code == 422


def test_missing_column(client):
    response = client.post("/rides/import", content="ride_id,bike\n", headers={"Content-Type": "text/csv"})
    assert response.json()["detail"] == ["Missing columns: date, minutes"]
