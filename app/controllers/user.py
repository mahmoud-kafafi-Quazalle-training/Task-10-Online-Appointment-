from app.models.user import User
from app.schemas.user import UserAdminUpdate, UserCreate, UserUpdate
from app.services.user import UserService


class UserController:
    def __init__(self, service: UserService):
        self._service = service

    def get_me(self, actor: User):
        return self._service.get_me(actor)

    def update_me(self, actor: User, request: UserUpdate):
        return self._service.update_me(actor, request)

    def get_by_id(self, actor: User, user_id: int):
        return self._service.get_by_id(actor, user_id)

    def get_all(self, actor: User, limit: int, offset: int):
        return self._service.get_all(actor, limit, offset)

    def admin_update(self, actor: User, user_id: int, request: UserAdminUpdate):
        return self._service.admin_update(actor, user_id, request)

    def register(self, request: UserCreate):
        return self._service.register(request)
