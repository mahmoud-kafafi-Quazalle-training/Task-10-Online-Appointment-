from fastapi import APIRouter, Depends, Query

from app.controllers.service import ServiceController
from app.dependencies import get_service_controller
from app.models.user import User
from app.schemas.service import ProviderResponse

router = APIRouter(prefix="/providers", tags=["Providers"])


@router.get("", response_model=list[ProviderResponse])
def get_providers(
    limit: int = Query(10, ge=1, le=100),
    offset: int = Query(0, ge=0),
    controller: ServiceController = Depends(get_service_controller),
) -> list[User]:
    return controller.get_providers(limit, offset)
