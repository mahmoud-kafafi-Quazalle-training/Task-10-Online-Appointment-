from pydantic import BaseModel, SecretStr


class AccessToken(BaseModel):
    access_token: str
    token_type: str


class LoginTokens(AccessToken):
    refresh_token: str


class RefreshRequest(BaseModel):
    refresh_token: SecretStr
