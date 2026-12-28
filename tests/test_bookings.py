from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.constants.user import UserRole
from app.models.availability import Availability
from app.models.booking import Booking
from app.models.user import User
from tests.test_services import api, create_service


def slot(hours=2, duration=1):
    start = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0) + timedelta(hours=hours)
    return {"start_time": start.isoformat(), "end_time": (start + timedelta(hours=duration)).isoformat()}


def create_slot(client, headers, **changes):
    return client.post("/availabilities", headers=headers, json={**slot(), **changes})


def extra_account(client, email):
    response = client.post("/users", json={"full_name": "Extra Account", "email": email, "password": "example passphrase"})
    assert response.status_code == 201
    login = client.post("/auth/login", data={"username": email, "password": "example passphrase"})
    assert login.status_code == 200
    return response.json()["id"], {"Authorization": "Bearer " + login.json()["access_token"]}


def test_booking_lifecycle_and_permissions(api):
    client, engine, ids, headers = api
    service_id = create_service(client, headers["provider_a"]).json()["id"]
    slot_id = create_slot(client, headers["provider_a"]).json()["id"]
    customer_b_id, customer_b = extra_account(client, "second-customer@example.org")
    request = {"service_id": service_id, "availability_id": slot_id}
    assert client.post("/bookings", json=request).status_code == 401
    assert client.post("/bookings", json=request, headers=headers["provider_a"]).status_code == 403
    first = client.post("/bookings", json=request, headers=headers["customer"])
    assert first.status_code == 201 and first.json()["status"] == "Pending"
    booking_id = first.json()["id"]
    assert first.json()["customer_id"] == ids["customer"]
    assert client.post("/bookings", json=request, headers=customer_b).status_code == 409
    assert client.get("/availabilities", params={"provider_id": ids["provider_a"]}).json() == []
    assert client.get(f"/bookings/{booking_id}", headers=customer_b).status_code == 403
    assert client.get(f"/bookings/{booking_id}", headers=headers["provider_b"]).status_code == 403
    assert client.post(f"/bookings/{booking_id}/approve", headers=headers["customer"]).status_code == 403
    assert client.post(f"/bookings/{booking_id}/cancel", headers=customer_b).status_code == 403
    assert client.patch(f"/availabilities/{slot_id}", json={"is_available": True}, headers=headers["provider_a"]).status_code == 409
    assert client.delete(f"/availabilities/{slot_id}", headers=headers["provider_a"]).status_code == 409
    assert client.delete(f"/services/{service_id}", headers=headers["provider_a"]).status_code == 409
    assert [item["id"] for item in client.get("/bookings/me", headers=headers["customer"]).json()] == [booking_id]
    assert [item["id"] for item in client.get("/bookings/provider", headers=headers["provider_a"]).json()] == [booking_id]
    assert client.get("/bookings/provider", headers=headers["customer"]).status_code == 403
    approved = client.post(f"/bookings/{booking_id}/approve", headers=headers["provider_a"])
    assert approved.status_code == 200 and approved.json()["status"] == "Confirmed"
    assert client.post(f"/bookings/{booking_id}/complete", headers=headers["provider_a"]).status_code == 409
    assert client.post(f"/bookings/{booking_id}/reject", headers=headers["provider_a"]).status_code == 409
    cancelled = client.post(f"/bookings/{booking_id}/cancel", headers=headers["customer"])
    assert cancelled.status_code == 200 and cancelled.json()["status"] == "Cancelled"
    assert client.post(f"/bookings/{booking_id}/cancel", headers=headers["customer"]).status_code == 409
    assert [item["id"] for item in client.get("/availabilities", params={"provider_id": ids["provider_a"]}).json()] == [slot_id]
    second = client.post("/bookings", json=request, headers=customer_b)
    assert second.status_code == 201 and second.json()["status"] == "Pending"
    rejected = client.post(f"/bookings/{second.json()['id']}/reject", headers=headers["provider_a"])
    assert rejected.status_code == 200 and rejected.json()["status"] == "Rejected"
    third = client.post("/bookings", json=request, headers=headers["customer"])
    assert third.status_code == 201
    third_id = third.json()["id"]
    with Session(engine) as session:
        assert len(session.query(Booking).filter_by(availability_id=slot_id).all()) == 3
        assert session.get(Availability, slot_id).is_available is False
        assert [item.id for item in session.get(User, customer_b_id).bookings] == [second.json()["id"]]
    assert client.post(f"/bookings/{third_id}/complete", headers=headers["provider_a"]).status_code == 409
    assert client.post(f"/bookings/{third_id}/approve", headers=headers["provider_a"]).status_code == 200
    with Session(engine) as session:
        availability = session.get(Availability, slot_id)
        availability.start_time = datetime.now(timezone.utc) - timedelta(hours=2)
        availability.end_time = datetime.now(timezone.utc) - timedelta(hours=1)
        session.commit()
    completed = client.post(f"/bookings/{third_id}/complete", headers=headers["provider_a"])
    assert completed.status_code == 200 and completed.json()["status"] == "Completed"
    assert client.post(f"/bookings/{third_id}/cancel", headers=headers["customer"]).status_code == 409
    with Session(engine) as session:
        session.get(User, ids["customer"]).is_active = False
        session.commit()
    assert client.get("/bookings/me", headers=headers["customer"]).status_code == 403


def test_booking_admin_filters_and_invalid_slots(api):
    client, engine, ids, headers = api
    admin_id, admin_headers = extra_account(client, "booking-admin@example.org")
    with Session(engine) as session:
        session.get(User, admin_id).role = UserRole.Admin
        session.commit()
    service_id = create_service(client, headers["provider_a"], duration=90).json()["id"]
    short_slot = create_slot(client, headers["provider_a"]).json()["id"]
    request = {"service_id": service_id, "availability_id": short_slot}
    assert client.post("/bookings", json=request, headers=headers["customer"]).status_code == 409
    assert client.post("/bookings", json={**request, "customer_id": ids["provider_a"]}, headers=headers["customer"]).status_code == 422
    other_slot = create_slot(client, headers["provider_b"]).json()["id"]
    assert client.post("/bookings", json={"service_id": service_id, "availability_id": other_slot}, headers=headers["customer"]).status_code == 409
    long_slot = create_slot(client, headers["provider_a"], **slot(3, 2)).json()["id"]
    valid = {"service_id": service_id, "availability_id": long_slot}
    assert client.get("/api/admin/bookings", headers=headers["customer"]).status_code == 403
    assert client.post("/bookings", json=valid, headers=admin_headers).status_code == 403
    booked = client.post("/bookings", json=valid, headers=headers["customer"])
    assert booked.status_code == 201
    assert [item["id"] for item in client.get("/api/admin/bookings", headers=admin_headers).json()] == [booked.json()["id"]]
    assert client.get("/api/admin/bookings", params={"limit": 1, "offset": 1}, headers=admin_headers).json() == []
    assert client.get(f"/api/admin/bookings/{booked.json()['id']}", headers=admin_headers).status_code == 200
    assert client.get(f"/bookings/{booked.json()['id']}", headers=admin_headers).status_code == 403
    with Session(engine) as session:
        session.get(User, ids["provider_a"]).is_active = False
        session.commit()
    assert client.post(f"/bookings/{booked.json()['id']}/approve", headers=headers["provider_a"]).status_code == 403
    assert client.post("/bookings", json={"service_id": service_id, "availability_id": short_slot}, headers=headers["customer"]).status_code == 409


def test_booking_openapi(api):
    client, _, _, _ = api
    paths = client.get("/openapi.json").json()["paths"]
    assert set(paths["/bookings"]) == {"post"}
    assert set(paths["/bookings/me"]) == {"get"}
    assert set(paths["/bookings/provider"]) == {"get"}
    assert set(paths["/api/admin/bookings"]) == {"get"}
    assert set(paths["/api/admin/bookings/{booking_id}"]) == {"get"}
    assert set(paths["/bookings/{booking_id}/complete"]) == {"post"}
