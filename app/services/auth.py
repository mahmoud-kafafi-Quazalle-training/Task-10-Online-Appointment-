from datetime import datetime, timedelta, timezone
from functools import lru_cache
from uuid import uuid4

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import HTTPException

from app.database import settings
from app.repositories.user import UserRepository

hasher = PasswordHasher()


@lru_cache
def dummy_hash():
    return hasher.hash(uuid4().hex)


def unauthorized():
    return HTTPException(401, "Invalid credentials.", headers={"WWW-Authenticate": "Bearer"})


def signing_key():
    key = settings.jwt_secret_key.get_secret_value() if settings.jwt_secret_key else ""
    if len(key.encode()) < 32 or settings.jwt_algorithm != "HS256":
        raise HTTPException(503, "Token signing is not configured.")
    return key


def issue_token(user_id, purpose, lifetime):
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {"sub": str(user_id), "type": purpose, "iat": now, "exp": now + lifetime,
         "jti": uuid4().hex, "iss": "appointment-api"},
        signing_key(), algorithm="HS256",
    )


def tokens_for(user):
    return {
        "access_token": issue_token(user.id, "access", timedelta(minutes=settings.access_token_minutes)),
        "refresh_token": issue_token(user.id, "refresh", timedelta(days=settings.refresh_token_days)),
        "token_type": "bearer",
    }


class AuthService:
    def __init__(self, repository: UserRepository):
        self.repository = repository

    def login(self, email: str, password: str):
        user = self.repository.get_by_email(email.strip().lower())
        try:
            hasher.verify(user.hashed_password if user else dummy_hash(), password)
        except VerifyMismatchError:
            raise unauthorized() from None
        if user is None:
            raise unauthorized()
        self.require_active(user)
        return tokens_for(user)

    def refresh(self, token: str):
        user = self.token_user(token, "refresh")
        return {
            "access_token": issue_token(user.id, "access", timedelta(minutes=settings.access_token_minutes)),
            "token_type": "bearer",
        }

    @staticmethod
    def require_active(user):
        if not user.is_active:
            raise HTTPException(403, "Account is disabled.")

    def token_user(self, token: str, purpose: str):
        try:
            claims = jwt.decode(
                token, signing_key(), algorithms=["HS256"], issuer="appointment-api",
                options={"require": ["sub", "exp", "iat", "type", "jti"]},
            )
            if claims["type"] != purpose:
                raise unauthorized()
            user_id = int(claims["sub"])
        except (jwt.InvalidTokenError, ValueError, TypeError):
            raise unauthorized() from None
        user = self.repository.get_by_id(user_id)
        if user is None:
            raise unauthorized()
        self.require_active(user)
        return user
