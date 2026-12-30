from fastapi import APIRouter, Depends, Query

from app.controllers.admin.users import AdminUserController
from app.dependencies import get_active_user, get_admin_user_controller
from app.models.user import User
from app.schemas.user import UserAdminUpdate, UserResponse

router = APIRouter(prefix="/api/admin/users", tags=["Admin Users"])


@router.get("", response_model=list[UserResponse])
def get_users(limit: int = Query(10, ge=1, le=100), offset: int = Query(0, ge=0),
              actor: User = Depends(get_active_user),
              controller: AdminUserController = Depends(get_admin_user_controller)):
    return controller.get_all(actor, limit, offset)


@router.get("/{user_id}", response_model=UserResponse)
def get_user(user_id: int, actor: User = Depends(get_active_user),
             controller: AdminUserController = Depends(get_admin_user_controller)):
    return controller.get_by_id(actor, user_id)


@router.patch("/{user_id}", response_model=UserResponse)
def update_user(user_id: int, request: UserAdminUpdate,
                actor: User = Depends(get_active_user),
                controller: AdminUserController = Depends(get_admin_user_controller)):
    return controller.update(actor, user_id, request)
