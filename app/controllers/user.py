from app.models.user import User
from app.schemas.user import UserCreate, UserUpdate
from app.services.user import UserService


class UserController:
    def __init__(self, service: UserService):
        self._service = service

    def get_me(self, actor: User):
        return self._service.get_me(actor)

    def update_me(self, actor: User, request: UserUpdate):
        return self._service.update_me(actor, request)

    def register(self, request: UserCreate):
        return self._service.register(request)
