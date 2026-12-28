from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm
from pydantic import BaseModel, SecretStr

from app.dependencies import get_auth_service
from app.services.auth import AuthService

router = APIRouter(prefix="/auth", tags=["Authentication"])


class AccessToken(BaseModel):
    access_token: str
    token_type: str


class LoginTokens(AccessToken):
    refresh_token: str


class RefreshRequest(BaseModel):
    refresh_token: SecretStr


@router.post("/login", response_model=LoginTokens)
def login(form: OAuth2PasswordRequestForm = Depends(), auth: AuthService = Depends(get_auth_service)):
    return auth.login(form.username, form.password)


@router.post("/refresh", response_model=AccessToken)
def refresh(request: RefreshRequest, auth: AuthService = Depends(get_auth_service)):
    return auth.refresh(request.refresh_token.get_secret_value())
