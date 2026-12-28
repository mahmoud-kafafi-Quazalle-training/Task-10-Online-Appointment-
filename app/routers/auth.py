from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm

from app.controllers.auth import AuthController
from app.dependencies import get_auth_controller
from app.schemas.auth import AccessToken, LoginTokens, RefreshRequest

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", response_model=LoginTokens)
def login(
    form: OAuth2PasswordRequestForm = Depends(),
    controller: AuthController = Depends(get_auth_controller),
) -> dict[str, str]:
    # OAuth2 uses the username field for the account email.
    return controller.login(form.username, form.password)


@router.post("/refresh", response_model=AccessToken)
def refresh(
    request: RefreshRequest,
    controller: AuthController = Depends(get_auth_controller),
) -> dict[str, str]:
    return controller.refresh(request)
