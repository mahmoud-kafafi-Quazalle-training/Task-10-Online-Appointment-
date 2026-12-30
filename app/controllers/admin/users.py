from app.constants.user import UserRole
from app.exceptions import ForbiddenError
from app.models.user import User
from app.schemas.user import UserAdminUpdate
from app.services.user import UserService


class AdminUserController:
    def __init__(self, service: UserService):
        self._service = service

    @staticmethod
    def _require_admin(actor: User) -> None:
        if not actor.is_active:
            raise ForbiddenError("Account is disabled.")
        if actor.role != UserRole.Admin:
            raise ForbiddenError("Admin role required.")

    def get_all(self, actor: User, limit: int, offset: int):
        self._require_admin(actor)
        return self._service.get_all(limit, offset)

    def get_by_id(self, actor: User, user_id: int):
        self._require_admin(actor)
        return self._service.get_by_id(user_id)

    def update(self, actor: User, user_id: int, request: UserAdminUpdate):
        self._require_admin(actor)
        return self._service.admin_update(user_id, request)
