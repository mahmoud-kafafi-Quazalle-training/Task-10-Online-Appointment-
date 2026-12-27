from argon2 import PasswordHasher
from sqlalchemy.exc import IntegrityError

from app.constants.user import UserRole
from app.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.models.user import User
from app.repositories.user import UserRepository
from app.schemas.user import UserAdminUpdate, UserCreate, UserUpdate


class UserService:
    def __init__(self, repository: UserRepository):
        self._repository = repository

    @staticmethod
    def _require_active(actor: User):
        if not actor.is_active:
            raise ForbiddenError("Account is disabled.")

    @classmethod
    def _require_admin(cls, actor: User):
        cls._require_active(actor)
        if actor.role != UserRole.Admin:
            raise ForbiddenError("Admin role required.")

    def _get_by_id(self, user_id: int):
        user = self._repository.get_by_id(user_id)
        if user is None:
            raise NotFoundError("User not found.")
        return user

    def get_me(self, actor: User):
        self._require_active(actor)
        return actor

    def update_me(self, actor: User, request: UserUpdate):
        self._require_active(actor)
        if request.email is not None:
            actor.email = self._available_email(request.email, actor.id)
        if request.full_name is not None:
            actor.full_name = request.full_name
        try:
            return self._repository.update(actor)
        except IntegrityError as error:
            self._raise_if_email_conflict(error, actor.email, actor.id)
            raise

    def get_by_id(self, actor: User, user_id: int):
        self._require_admin(actor)
        return self._get_by_id(user_id)

    def get_all(self, actor: User, limit: int, offset: int):
        self._require_admin(actor)
        return self._repository.get_all(limit, offset)

    def admin_update(self, actor: User, user_id: int, request: UserAdminUpdate):
        self._require_admin(actor)
        user = self._get_by_id(user_id)
        if request.role is not None:
            user.role = request.role
        if request.is_active is not None:
            user.is_active = request.is_active
        return self._repository.update(user)

    def _available_email(self, email: str, user_id: int | None = None):
        email = email.lower()
        owner = self._repository.get_by_email(email)
        if owner is not None and owner.id != user_id:
            raise ConflictError("Email already registered.")
        return email

    def _raise_if_email_conflict(self, error: IntegrityError, email: str, user_id: int | None = None):
        constraint = str(error.orig).lower()
        if "uq_users_email" in constraint or "users.email" in constraint:
            raise ConflictError("Email already registered.") from error
        self._available_email(email, user_id)

    def register(self, request: UserCreate):
        email = self._available_email(request.email)
        user = User(
            full_name=request.full_name,
            email=email,
            hashed_password=PasswordHasher().hash(request.password.get_secret_value()),
            role=UserRole.Customer,
        )
        try:
            return self._repository.create(user)
        except IntegrityError as error:
            self._raise_if_email_conflict(error, email)
            raise
