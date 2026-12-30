from datetime import timedelta

import jwt
from argon2.exceptions import VerifyMismatchError

from app.database import settings
from app.exceptions import ForbiddenError, UnauthorizedError
from app.models.user import User
from app.repositories.user import UserRepository
from app.utils.authUtiles import dummy_hash, hasher, issue_token, signing_key, tokens_for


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
