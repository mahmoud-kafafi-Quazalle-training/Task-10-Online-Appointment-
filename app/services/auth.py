from datetime import datetime, timedelta, timezone
from functools import lru_cache
from uuid import uuid4

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError

from app.database import settings
from app.exceptions import ForbiddenError, TokenConfigurationError, UnauthorizedError
from app.models.user import User
from app.repositories.user import UserRepository

hasher = PasswordHasher()


@lru_cache
def dummy_hash() -> str:
    # Verify a hash even when the email is unknown.
    return hasher.hash(uuid4().hex)


def signing_key() -> str:
    key = settings.jwt_secret_key.get_secret_value() if settings.jwt_secret_key else ""
    if len(key.encode()) < 32 or settings.jwt_algorithm != "HS256":
        raise TokenConfigurationError("Token signing is not configured.")
    return key


def issue_token(user_id: int, purpose: str, lifetime: timedelta) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode(
        {
            "sub": str(user_id),
            "type": purpose,
            "iat": now,
            "exp": now + lifetime,
            "jti": uuid4().hex,
            "iss": "appointment-api",
        },
        signing_key(),
        algorithm="HS256",
    )


def tokens_for(user: User) -> dict[str, str]:
    return {
        "access_token": issue_token(user.id, "access", timedelta(minutes=settings.access_token_minutes)),
        "refresh_token": issue_token(user.id, "refresh", timedelta(days=settings.refresh_token_days)),
        "token_type": "bearer",
    }


class AuthService:
    def __init__(self, repository: UserRepository) -> None:
        self._repository = repository

    def login(self, email: str, password: str) -> dict[str, str]:
        user = self._repository.get_by_email(email.strip().lower())
        try:
            hasher.verify(user.hashed_password if user else dummy_hash(), password)
        except VerifyMismatchError:
            raise UnauthorizedError("Invalid credentials.") from None
        if user is None:
            raise UnauthorizedError("Invalid credentials.")
        self.require_active(user)
        return tokens_for(user)

    def refresh(self, token: str) -> dict[str, str]:
        user = self.token_user(token, "refresh")
        return {
            "access_token": issue_token(user.id, "access", timedelta(minutes=settings.access_token_minutes)),
            "token_type": "bearer",
        }

    @staticmethod
    def require_active(user: User) -> None:
        if not user.is_active:
            raise ForbiddenError("Account is disabled.")

    def token_user(self, token: str, purpose: str) -> User:
        try:
            claims = jwt.decode(
                token,
                signing_key(),
                algorithms=["HS256"],
                issuer="appointment-api",
                options={"require": ["sub", "exp", "iat", "type", "jti"]},
            )
            if claims["type"] != purpose:
                raise UnauthorizedError("Invalid credentials.")
            user_id = int(claims["sub"])
        except (jwt.InvalidTokenError, ValueError, TypeError):
            raise UnauthorizedError("Invalid credentials.") from None
        user = self._repository.get_by_id(user_id)
        if user is None:
            raise UnauthorizedError("Invalid credentials.")
        self.require_active(user)
        return user
