from datetime import timedelta
from secrets import token_urlsafe

import jwt
import pytest
from argon2 import PasswordHasher
from fastapi import Depends, HTTPException
from fastapi.testclient import TestClient
from pydantic import SecretStr, ValidationError
from sqlalchemy import create_engine
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.constants.user import UserRole
from app.database import Base, get_db, settings
from app.dependencies import get_current_user
from app.exceptions import ConflictError
from app.main import create_app
from app.models.user import User
from app.repositories.user import UserRepository
from app.schemas.user import UserAdminUpdate, UserCreate, UserResponse, UserUpdate
from app.utils.authUtiles import issue_token
from app.services.user import UserService


@pytest.fixture
def api():
    engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
    Base.metadata.create_all(engine)
    actor = {"id": None}
    application = create_app()

    def test_db():
        with Session(engine) as session:
            yield session

    def test_current_user(db: Session = Depends(get_db)):
        user = db.get(User, actor["id"]) if actor["id"] is not None else None
        if user is None:
            raise HTTPException(status_code=401, detail="No test identity.")
        return user

    application.dependency_overrides[get_db] = test_db
    application.dependency_overrides[get_current_user] = test_current_user
    with TestClient(application) as client:
        yield client, actor, engine
    engine.dispose()


def register(client, email="user@example.org", **extra):
    return client.post("/users", json={
        "full_name": "Test User", "email": email, "password": "example passphrase", **extra,
    })


def assert_safe(response):
    assert "password" not in response.text.lower()
    assert "hashed_password" not in response.text


def test_registration_duplicate_and_password(api):
    client, _, engine = api
    response = register(client, "USER@example.org")
    assert response.status_code == 201
    assert response.json()["email"] == "user@example.org"
    assert response.json()["role"] == "Customer"
    assert response.json()["is_active"] is True
    assert_safe(response)
    with Session(engine) as session:
        user = session.get(User, response.json()["id"])
        assert PasswordHasher().verify(user.hashed_password, "example passphrase")
        assert user.hashed_password != "example passphrase"
        assert "hashed_password" not in UserResponse.model_validate(user).model_dump()
    assert register(client, "user@example.org").status_code == 409
    assert register(client, "new@example.org", role="Admin").status_code == 422
    assert register(client, "new@example.org", is_active=False).status_code == 422
    invalid_password = register(client, "new@example.org", password="Hidden7!")
    assert invalid_password.status_code == 422
    assert "Hidden7!" not in invalid_password.text
    assert invalid_password.json()["detail"][0]["loc"] == ["body", "password"]


def test_profile_and_customer_permissions(api):
    client, actor, _ = api
    user_id = register(client).json()["id"]
    actor["id"] = user_id
    response = client.get("/users/me")
    assert response.status_code == 200 and response.json()["id"] == user_id
    assert_safe(response)
    response = client.patch("/users/me", json={"full_name": " Updated User ", "email": "UPDATED@example.org"})
    assert response.status_code == 200
    assert response.json()["full_name"] == "Updated User"
    assert response.json()["email"] == "updated@example.org"
    assert_safe(response)
    assert client.patch("/users/me", json={"role": "Admin"}).status_code == 422
    assert client.patch("/users/me", json={"is_active": False}).status_code == 422
    assert client.patch(f"/api/admin/users/{user_id}", json={"role": "Admin"}).status_code == 403
    assert client.get("/api/admin/users").status_code == 403
    assert client.get(f"/api/admin/users/{user_id}").status_code == 403
    assert client.get("/users/me").json()["role"] == "Customer"


def test_admin_operations_pagination_and_disabled_account(api):
    client, actor, engine = api
    admin_id = register(client, "admin@example.org").json()["id"]
    other_id = register(client, "other@example.org").json()["id"]
    with Session(engine) as session:
        admin = session.get(User, admin_id)
        admin.role = UserRole.Admin
        session.commit()
    actor["id"] = admin_id
    response = client.get("/api/admin/users", params={"limit": 1, "offset": 1})
    assert response.status_code == 200 and [u["id"] for u in response.json()] == [other_id]
    assert_safe(response)
    response = client.get(f"/api/admin/users/{other_id}")
    assert response.status_code == 200 and response.json()["id"] == other_id
    assert_safe(response)
    response = client.patch(f"/api/admin/users/{other_id}", json={"role": "Provider", "is_active": False})
    assert response.status_code == 200
    assert response.json()["role"] == "Provider" and response.json()["is_active"] is False
    assert_safe(response)
    actor["id"] = other_id
    assert client.get("/users/me").status_code == 403
    assert client.patch("/users/me", json={"full_name": "Blocked"}).status_code == 403
    assert client.get("/api/admin/users").status_code == 403
    assert client.get(f"/api/admin/users/{admin_id}").status_code == 403
    assert client.patch(f"/api/admin/users/{admin_id}", json={"role": "Customer"}).status_code == 403


def test_profile_duplicate_email(api):
    client, actor, _ = api
    first_id = register(client).json()["id"]
    register(client, "other@example.org")
    actor["id"] = first_id
    assert client.patch("/users/me", json={"email": "OTHER@example.org"}).status_code == 409


def test_database_constraint_rolls_back():
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        repository = UserRepository(session)
        repository.create(User(full_name="One", email="same@example.org", hashed_password="hash"))
        with pytest.raises(IntegrityError):
            repository.create(User(full_name="Two", email="same@example.org", hashed_password="hash"))
        assert repository.create(User(full_name="Three", email="new@example.org", hashed_password="hash")).id
    engine.dispose()


def test_integrity_race_becomes_conflict(monkeypatch):
    engine = create_engine("sqlite://")
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        repository = UserRepository(session)

        def collision(user):
            raise IntegrityError("insert", {}, Exception("UNIQUE constraint failed: users.email"))

        monkeypatch.setattr(repository, "create", collision)
        with pytest.raises(ConflictError):
            UserService(repository).register(UserCreate(
                full_name="Test", email="race@example.org", password="example passphrase",
            ))
    engine.dispose()


@pytest.mark.parametrize("fields", [
    {"role": "Admin"}, {"is_active": False}, {"email": "bad"},
    {"full_name": " "}, {"email": None}, {},
])
def test_invalid_profile_update(fields):
    with pytest.raises(ValidationError):
        UserUpdate(**fields)


@pytest.mark.parametrize("fields", [{"role": "Root"}, {"is_active": None}, {"full_name": "Bad"}, {}])
def test_invalid_admin_update(fields):
    with pytest.raises(ValidationError):
        UserAdminUpdate(**fields)


def test_docs_and_auth_boundary():
    application = create_app()
    with TestClient(application) as client:
        assert client.get("/docs").status_code == 200
        assert client.get("/users/me").status_code == 401
        assert client.get("/api/admin/users").status_code == 401
        assert client.get("/users/me?user_id=1&role=Admin", headers={"X-Role": "Admin"}).status_code == 401
        openapi = client.get("/openapi.json")
        assert openapi.status_code == 200
        assert set(openapi.json()["paths"]) == {
            "/users", "/users/me", "/api/admin/users", "/api/admin/users/{user_id}",
            "/auth/login", "/auth/refresh",
            "/services", "/services/me", "/services/{service_id}",
        }
        assert set(openapi.json()["paths"]["/users"]) == {"post"}
        assert openapi.json()["components"]["securitySchemes"]["OAuth2PasswordBearer"]["flows"]["password"]["tokenUrl"] == "auth/login"
        assert client.get("/users/1").status_code == 404
        assert client.patch("/users/1", json={"role": "Admin"}).status_code == 404


def test_real_login_profile_and_refresh(api, monkeypatch):
    monkeypatch.setattr(settings, "jwt_secret_key", SecretStr(token_urlsafe(48)))
    monkeypatch.setattr(settings, "access_token_minutes", 2)
    monkeypatch.setattr(settings, "refresh_token_days", 3)
    client, _, engine = api
    del client.app.dependency_overrides[get_current_user]
    user_id = register(client).json()["id"]
    form = {"username": "USER@example.org", "password": "example passphrase"}
    assert client.post("/auth/login", data={**form, "password": "wrong"}).status_code == 401
    login = client.post("/auth/login", data=form)
    assert login.status_code == 200
    tokens = login.json()
    assert_safe(login)
    access_claims = jwt.decode(tokens["access_token"], options={"verify_signature": False})
    refresh_claims = jwt.decode(tokens["refresh_token"], options={"verify_signature": False})
    assert access_claims["exp"] - access_claims["iat"] == 2 * 60
    assert refresh_claims["exp"] - refresh_claims["iat"] == 3 * 24 * 60 * 60
    headers = {"Authorization": "Bearer " + tokens["access_token"]}
    assert client.get("/users/me", headers=headers).json()["id"] == user_id
    assert client.patch("/users/me", headers=headers, json={"full_name": "Updated"}).status_code == 200
    assert client.get("/api/admin/users", headers=headers).status_code == 403
    payload = {"refresh_token": tokens["refresh_token"]}
    renewed = client.post("/auth/refresh", json=payload).json()["access_token"]
    assert client.get("/users/me", headers={"Authorization": "Bearer " + renewed}).status_code == 200
    assert client.post("/auth/refresh", json={"refresh_token": tokens["access_token"]}).status_code == 401
    assert client.get("/users/me", headers={"Authorization": "Bearer " + tokens["refresh_token"]}).status_code == 401
    expired = issue_token(user_id, "access", timedelta(seconds=-1))
    assert client.get("/users/me", headers={"Authorization": "Bearer " + expired}).status_code == 401
    expired_refresh = issue_token(user_id, "refresh", timedelta(seconds=-1))
    assert client.post("/auth/refresh", json={"refresh_token": expired_refresh}).status_code == 401
    assert client.get("/users/me", headers={"Authorization": "Bearer invalid"}).status_code == 401
    with Session(engine) as session:
        session.get(User, user_id).is_active = False
        session.commit()
    assert client.get("/users/me", headers=headers).status_code == 403
    assert client.post("/auth/refresh", json=payload).status_code == 403
    assert client.post("/auth/login", data=form).status_code == 403


def test_real_admin_role_and_revocation(api, monkeypatch):
    monkeypatch.setattr(settings, "jwt_secret_key", SecretStr(token_urlsafe(48)))
    client, _, engine = api
    del client.app.dependency_overrides[get_current_user]
    admin_id = register(client, "admin@example.org").json()["id"]
    customer_id = register(client, "customer@example.org").json()["id"]
    with Session(engine) as session:
        admin = session.get(User, admin_id)
        admin.role = UserRole.Admin
        session.commit()
    login = client.post("/auth/login", data={"username": "admin@example.org", "password": "example passphrase"})
    assert login.status_code == 200
    tokens = login.json()
    headers = {"Authorization": "Bearer " + tokens["access_token"]}
    response = client.get("/api/admin/users", headers=headers, params={"limit": 1, "offset": 1})
    assert response.status_code == 200 and response.json()[0]["id"] == customer_id
    assert client.get(f"/api/admin/users/{customer_id}", headers=headers).status_code == 200
    assert client.patch(f"/api/admin/users/{customer_id}", headers=headers,
                        json={"role": "Provider", "is_active": False}).status_code == 200
    assert client.patch(f"/api/admin/users/{admin_id}", headers=headers,
                        json={"role": "Customer"}).status_code == 200
    assert client.get("/api/admin/users", headers=headers).status_code == 403


def test_admin_access_with_bearer_token(api, monkeypatch):
    monkeypatch.setattr(settings, "jwt_secret_key", SecretStr(token_urlsafe(48)))
    client, _, engine = api
    del client.app.dependency_overrides[get_current_user]
    actor_id = register(client).json()["id"]
    target_id = register(client, "target@example.org").json()["id"]
    path = f"/api/admin/users/{target_id}"
    changes = {"role": "Provider", "is_active": False}

    def check_access(headers, expected):
        assert client.get("/api/admin/users", headers=headers).status_code == expected
        assert client.get(path, headers=headers).status_code == expected
        assert client.patch(path, headers=headers, json=changes).status_code == expected

    check_access({}, 401)
    token = issue_token(actor_id, "access", timedelta(minutes=5))
    headers = {"Authorization": "Bearer " + token}
    check_access(headers, 403)
    with Session(engine) as session:
        actor = session.get(User, actor_id)
        actor.role = UserRole.Provider
        session.commit()
        check_access(headers, 403)
        actor.role = UserRole.Admin
        actor.is_active = False
        session.commit()
        check_access(headers, 403)
        target = session.get(User, target_id)
        assert target.role == UserRole.Customer
        assert target.is_active is True
        actor.is_active = True
        session.commit()
    check_access(headers, 200)
