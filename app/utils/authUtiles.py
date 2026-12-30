from datetime import datetime, timedelta, timezone
from functools import lru_cache
from uuid import uuid4

import jwt
from argon2 import PasswordHasher

from app.database import settings
from app.exceptions import TokenConfigurationError
from app.models.user import User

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
