from app.models.user import User
from app.schemas.user import UserAdminUpdate
from app.services.user import UserService


class AdminUserController:
    def __init__(self, service: UserService):
        self._service = service

    def get_all(self, actor: User, limit: int, offset: int):
        return self._service.get_all(actor, limit, offset)

    def get_by_id(self, actor: User, user_id: int):
        return self._service.get_by_id(actor, user_id)

    def update(self, actor: User, user_id: int, request: UserAdminUpdate):
        return self._service.admin_update(actor, user_id, request)
