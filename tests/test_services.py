from secrets import token_urlsafe

import pytest
from fastapi.testclient import TestClient
from pydantic import SecretStr
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.constants.user import UserRole
from app.database import Base, get_db, settings
from app.main import create_app
from app.models.service import Service
from app.models.user import User

SERVICE = {"name": "  Dental Checkup  ", "description": "Routine visit", "price": "75.50", "duration": 30}


@pytest.fixture
def api(monkeypatch):
    monkeypatch.setattr(settings, "jwt_secret_key", SecretStr(token_urlsafe(48)))
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    application = create_app()

    def test_db():
        with Session(engine) as session:
            yield session

    application.dependency_overrides[get_db] = test_db
    with TestClient(application) as client:
        ids = {}
        for name in ("provider_a", "provider_b", "customer"):
            response = client.post("/users", json={
                "full_name": name.replace("_", " ").title(),
                "email": f"{name}@example.org",
                "password": "example passphrase",
            })
            assert response.status_code == 201
            ids[name] = response.json()["id"]
        with Session(engine) as session:
            for name in ("provider_a", "provider_b"):
                session.get(User, ids[name]).role = UserRole.Provider
            session.commit()
        headers = {}
        for name in ids:
            response = client.post("/auth/login", data={
                "username": f"{name}@example.org", "password": "example passphrase",
            })
            assert response.status_code == 200
            headers[name] = {"Authorization": "Bearer " + response.json()["access_token"]}
        yield client, engine, ids, headers
    engine.dispose()


def create_service(client, headers, **changes):
    return client.post("/services", headers=headers, json={**SERVICE, **changes})


def test_service_management_and_public_filters(api):
    client, engine, ids, headers = api
    first = create_service(client, headers["provider_a"])
    assert first.status_code == 201
    assert first.json()["name"] == "Dental Checkup"
    assert first.json()["provider_id"] == ids["provider_a"]
    assert first.json()["price"] == "75.50"
    assert first.json()["is_active"] is True
    first_id = first.json()["id"]
    with Session(engine) as session:
        assert session.get(Service, first_id).provider.id == ids["provider_a"]
        assert [item.id for item in session.get(User, ids["provider_a"]).services] == [first_id]
    second = create_service(client, headers["provider_a"], name="Eye Exam", price="40.00")
    third = create_service(client, headers["provider_b"], name="Dental Cleaning", price="90.00")
    second_id = second.json()["id"]
    third_id = third.json()["id"]

    assert [item["id"] for item in client.get("/services").json()] == [first_id, second_id, third_id]
    assert [item["id"] for item in client.get("/services", params={"name": "dental"}).json()] == [first_id, third_id]
    assert client.get("/services", params={"name": "%"}).json() == []
    assert [item["id"] for item in client.get("/services", params={
        "provider_id": ids["provider_a"], "min_price": "50", "max_price": "80",
    }).json()] == [first_id]
    assert [item["id"] for item in client.get("/services", params={"limit": 1, "offset": 1}).json()] == [second_id]
    assert client.get("/services", params={"min_price": "90", "max_price": "10"}).status_code == 422
    assert client.get(f"/services/{first_id}").status_code == 200

    assert client.patch(f"/services/{first_id}", headers=headers["provider_b"],
                        json={"name": "Changed"}).status_code == 403
    assert client.delete(f"/services/{first_id}", headers=headers["provider_b"]).status_code == 403
    disabled = client.patch(f"/services/{first_id}", headers=headers["provider_a"],
                            json={"is_active": False})
    assert disabled.status_code == 200 and disabled.json()["is_active"] is False
    assert client.get(f"/services/{first_id}").status_code == 404
    assert first_id not in [item["id"] for item in client.get("/services").json()]
    mine = client.get("/services/me", headers=headers["provider_a"])
    assert mine.status_code == 200
    assert [item["id"] for item in mine.json()] == [first_id, second_id]
    assert mine.json()[0]["is_active"] is False
    assert [item["id"] for item in client.get("/services/me", headers=headers["provider_a"],
                                               params={"limit": 1, "offset": 1}).json()] == [second_id]
    restored = client.patch(f"/services/{first_id}", headers=headers["provider_a"],
                            json={"is_active": True, "price": "80.00"})
    assert restored.status_code == 200 and restored.json()["price"] == "80.00"
    assert client.get(f"/services/{first_id}").status_code == 200
    assert client.delete(f"/services/{first_id}", headers=headers["provider_a"]).status_code == 204
    assert client.get(f"/services/{first_id}").status_code == 404


def test_service_roles_and_validation(api):
    client, engine, ids, headers = api
    assert client.post("/services", json=SERVICE).status_code == 401
    assert create_service(client, headers["customer"]).status_code == 403
    with Session(engine) as session:
        session.get(User, ids["customer"]).role = UserRole.Admin
        session.commit()
    assert create_service(client, headers["customer"]).status_code == 403
    assert client.get("/services/me").status_code == 401
    assert client.get("/services/me", headers=headers["customer"]).status_code == 403
    assert create_service(client, headers["provider_a"], provider_id=ids["provider_b"]).status_code == 422
    assert create_service(client, headers["provider_a"], id=99).status_code == 422
    assert create_service(client, headers["provider_a"], created_at="2025-01-01T00:00:00Z").status_code == 422
    for changes in ({"name": "   "}, {"price": "0"}, {"price": "-1"},
                    {"price": "0.001"}, {"duration": 0}, {"duration": -1}):
        assert create_service(client, headers["provider_a"], **changes).status_code == 422

    service_id = create_service(client, headers["provider_a"]).json()["id"]
    assert client.patch(f"/services/{service_id}", json={"name": "Changed"}).status_code == 401
    assert client.patch(f"/services/{service_id}", headers=headers["customer"],
                        json={"name": "Changed"}).status_code == 403
    assert client.delete(f"/services/{service_id}", headers=headers["customer"]).status_code == 403
    for changes in ({}, {"provider_id": ids["provider_b"]}, {"id": 99},
                    {"created_at": "2025-01-01T00:00:00Z"}, {"is_active": None},
                    {"price": "-1"}, {"duration": 0}):
        assert client.patch(f"/services/{service_id}", headers=headers["provider_a"],
                            json=changes).status_code == 422
    assert client.get("/services/9999").status_code == 404
    assert client.patch("/services/9999", headers=headers["provider_a"],
                        json={"name": "Unknown"}).status_code == 404
    assert client.delete("/services/9999", headers=headers["provider_a"]).status_code == 404
    assert client.get("/services", params={"limit": 0}).status_code == 422

    login = client.post("/auth/login", data={
        "username": "provider_a@example.org", "password": "example passphrase",
    })
    refresh_headers = {"Authorization": "Bearer " + login.json()["refresh_token"]}
    assert create_service(client, refresh_headers).status_code == 401


def test_public_service_provider_details_and_disabled_account(api):
    client, engine, ids, headers = api
    service_id = create_service(client, headers["provider_a"]).json()["id"]
    create_service(client, headers["provider_b"])
    params = {"provider_id": ids["provider_a"]}
    response = client.get("/services", headers=headers["customer"], params=params)
    assert response.status_code == 200
    assert len(response.json()) == 1
    item = response.json()[0]
    assert item["id"] == service_id
    assert item["provider_id"] == ids["provider_a"]
    assert item["provider_name"] == "Provider A"
    assert set(item) == {
        "id", "name", "description", "price", "duration", "provider_id",
        "provider_name", "is_active", "created_at",
    }
    with Session(engine) as session:
        session.get(User, ids["provider_a"]).is_active = False
        session.commit()
    assert [item["provider_id"] for item in client.get("/services").json()] == [ids["provider_b"]]
    assert client.get("/services", params=params).json() == []
    assert client.get(f"/services/{service_id}").status_code == 404
    assert create_service(client, headers["provider_a"]).status_code == 403
    assert client.get("/services/me", headers=headers["provider_a"]).status_code == 403
    assert client.patch(f"/services/{service_id}", headers=headers["provider_a"],
                        json={"name": "Changed"}).status_code == 403
    assert client.delete(f"/services/{service_id}", headers=headers["provider_a"]).status_code == 403
    with Session(engine) as session:
        provider = session.get(User, ids["provider_a"])
        provider.is_active = True
        provider.role = UserRole.Customer
        session.commit()
    assert client.get("/services", params=params).json() == []
    assert client.get(f"/services/{service_id}").status_code == 404
    assert create_service(client, headers["provider_a"]).status_code == 403


def test_service_database_constraints(api):
    _, engine, ids, _ = api
    for fields in ({"name": "   "}, {"price": "0"}, {"duration": 0}):
        with Session(engine) as session:
            values = {"name": "Valid", "description": "", "price": "10.00",
                      "duration": 30, "provider_id": ids["provider_a"], **fields}
            session.add(Service(**values))
            with pytest.raises(IntegrityError):
                session.commit()
            session.rollback()


def test_service_openapi(api):
    client, _, _, _ = api
    response = client.get("/openapi.json")
    assert response.status_code == 200
    paths = response.json()["paths"]
    assert set(paths["/services"]) == {"get", "post"}
    assert set(paths["/services/me"]) == {"get"}
    assert set(paths["/services/{service_id}"]) == {"get", "patch", "delete"}
    assert "/providers" not in paths
    assert client.get("/providers").status_code == 404
    assert client.get("/docs").status_code == 200
