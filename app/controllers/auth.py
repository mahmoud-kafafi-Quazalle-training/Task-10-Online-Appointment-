from app.schemas.auth import RefreshRequest
from app.services.auth import AuthService


class AuthController:
    def __init__(self, service: AuthService) -> None:
        self._service = service

    def login(self, email: str, password: str) -> dict[str, str]:
        return self._service.login(email, password)

    def refresh(self, request: RefreshRequest) -> dict[str, str]:
        return self._service.refresh(request.refresh_token.get_secret_value())
