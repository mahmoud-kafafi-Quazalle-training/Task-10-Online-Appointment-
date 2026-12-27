from fastapi import APIRouter, Depends, Query

from app.controllers.user import UserController
from app.dependencies import get_active_user, get_user_controller
from app.models.user import User
from app.schemas.user import UserAdminUpdate, UserCreate, UserResponse, UserUpdate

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


@router.get("", response_model=list[UserResponse])
def get_users(limit: int = Query(10, ge=1, le=100), offset: int = Query(0, ge=0),
              actor: User = Depends(get_active_user), controller: UserController = Depends(get_user_controller)):
    return controller.get_all(actor, limit, offset)


@router.get("/{user_id}", response_model=UserResponse)
def get_user(user_id: int, actor: User = Depends(get_active_user),
             controller: UserController = Depends(get_user_controller)):
    return controller.get_by_id(actor, user_id)


@router.patch("/{user_id}", response_model=UserResponse)
def admin_update_user(user_id: int, request: UserAdminUpdate, actor: User = Depends(get_active_user),
                      controller: UserController = Depends(get_user_controller)):
    return controller.admin_update(actor, user_id, request)
