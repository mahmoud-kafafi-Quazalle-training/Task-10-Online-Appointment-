from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.constants.user import UserRole
from app.models.availability import Availability
from app.models.user import User
from tests.test_services import api


def slot(hours=2, duration=1):
    start = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0) + timedelta(hours=hours)
    return {"start_time": start.isoformat(), "end_time": (start + timedelta(hours=duration)).isoformat()}


def test_availability_crud_roles_and_filters(api):
    client, engine, ids, headers = api
    body = slot()
    assert client.post("/providers/me/time-slots", json=body).status_code == 401
    assert client.post("/providers/me/time-slots", json=body, headers=headers["customer"]).status_code == 403
    assert client.post("/providers/me/time-slots", json={**body, "provider_id": ids["provider_b"]}, headers=headers["provider_a"]).status_code == 422
    first = client.post("/providers/me/time-slots", json=body, headers=headers["provider_a"])
    assert first.status_code == 201
    first_id = first.json()["id"]
    assert first.json()["provider_id"] == ids["provider_a"]
    with Session(engine) as session:
        assert session.get(Availability, first_id).provider.id == ids["provider_a"]
        assert [item.id for item in session.get(User, ids["provider_a"]).availabilities] == [first_id]
    assert client.post("/providers/me/time-slots", json=body, headers=headers["provider_b"]).status_code == 201
    assert client.post("/providers/me/time-slots", json=body, headers=headers["provider_a"]).status_code == 409
    assert client.post("/providers/me/time-slots", json=slot(2, 2), headers=headers["provider_a"]).status_code == 409
    adjacent = client.post("/providers/me/time-slots", json=slot(3), headers=headers["provider_a"])
    assert adjacent.status_code == 201
    assert [item["id"] for item in client.get(f"/providers/{ids['provider_a']}/time-slots").json()] == [first_id, adjacent.json()["id"]]
    assert [item["id"] for item in client.get(f"/providers/{ids['provider_a']}/time-slots", params={"limit": 1, "offset": 1}).json()] == [adjacent.json()["id"]]
    assert client.get(f"/providers/{ids['provider_a']}/time-slots", params={"date": "2000-01-01"}).json() == []
    assert client.patch(f"/time-slots/{first_id}", json={"is_available": False}, headers=headers["provider_b"]).status_code == 403
    assert client.delete(f"/time-slots/{first_id}", headers=headers["provider_b"]).status_code == 403
    assert client.patch(f"/time-slots/{first_id}", json={"end_time": slot(3)["end_time"]}, headers=headers["provider_a"]).status_code == 409
    changed = client.patch(f"/time-slots/{first_id}", json={"is_available": False}, headers=headers["provider_a"])
    assert changed.status_code == 200
    assert client.get(f"/providers/{ids['provider_a']}/time-slots").json()[0]["id"] == adjacent.json()["id"]
    assert [item["id"] for item in client.get("/providers/me/time-slots", headers=headers["provider_a"]).json()] == [first_id, adjacent.json()["id"]]
    assert client.delete(f"/time-slots/{first_id}", headers=headers["provider_a"]).status_code == 204
    assert client.delete(f"/time-slots/{first_id}", headers=headers["provider_a"]).status_code == 404


def test_availability_validation_and_disabled_provider(api):
    client, engine, ids, headers = api
    body = slot()
    for invalid in (
        {"start_time": body["end_time"], "end_time": body["start_time"]},
        {"start_time": "2000-01-01T00:00:00+00:00", "end_time": body["end_time"]},
        {"start_time": "2030-01-01T00:00:00", "end_time": "2030-01-01T01:00:00"},
    ):
        assert client.post("/providers/me/time-slots", json=invalid, headers=headers["provider_a"]).status_code == 422
    first_id = client.post("/providers/me/time-slots", json=body, headers=headers["provider_a"]).json()["id"]
    with Session(engine) as session:
        session.get(User, ids["provider_a"]).is_active = False
        session.commit()
    assert client.get(f"/providers/{ids['provider_a']}/time-slots").json() == []
    assert client.get("/providers/me/time-slots", headers=headers["provider_a"]).status_code == 403
    assert client.patch(f"/time-slots/{first_id}", json={"is_available": False}, headers=headers["provider_a"]).status_code == 403


def test_availability_openapi(api):
    client, _, _, _ = api
    paths = client.get("/openapi.json").json()["paths"]
    assert set(paths["/providers/me/time-slots"]) == {"get", "post"}
    assert set(paths["/providers/{provider_id}/time-slots"]) == {"get"}
    assert set(paths["/time-slots/{slot_id}"]) == {"patch", "delete"}
