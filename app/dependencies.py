from fastapi import Depends, HTTPException
from sqlalchemy.orm import Session

from app.controllers.user import UserController
from app.database import get_db
from app.repositories.user import UserRepository
from app.services.user import UserService
from app.models.user import User


def get_current_user() -> User:
    """Authentication integration point: load the user from a verified credential.

    Until an authentication module exists, protected routes fail closed. Tests
    override this dependency with a database-backed user.
    """
    raise HTTPException(status_code=401, detail="Authentication is not configured.")


def get_active_user(user: User = Depends(get_current_user)) -> User:
    if not user.is_active:
        raise HTTPException(status_code=403, detail="Account is disabled.")
    return user


def get_user_controller(db: Session = Depends(get_db)):
    return UserController(UserService(UserRepository(db)))
