from fastapi import APIRouter, Depends

from app.controllers.user import UserController
from app.dependencies import get_active_user, get_user_controller
from app.models.user import User
from app.schemas.user import UserCreate, UserResponse, UserUpdate

router = APIRouter(prefix="/users", tags=["Users"])


@router.post("", response_model=UserResponse, status_code=201)
def register_user(request: UserCreate, controller: UserController = Depends(get_user_controller)):
    return controller.register(request)


@router.get("/me", response_model=UserResponse)
def get_me(actor: User = Depends(get_active_user), controller: UserController = Depends(get_user_controller)):
    return controller.get_me(actor)


@router.patch("/me", response_model=UserResponse)
def update_me(request: UserUpdate, actor: User = Depends(get_active_user),
              controller: UserController = Depends(get_user_controller)):
    return controller.update_me(actor, request)
