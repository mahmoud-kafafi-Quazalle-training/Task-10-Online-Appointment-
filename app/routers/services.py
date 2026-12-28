from decimal import Decimal

from fastapi import APIRouter, Depends, Path, Query, Response, status

from app.controllers.service import ServiceController
from app.dependencies import get_active_user, get_service_controller
from app.models.service import Service
from app.models.user import User
from app.schemas.service import ServiceCreate, ServiceResponse, ServiceUpdate

router = APIRouter(prefix="/services", tags=["Services"])


@router.post("", response_model=ServiceResponse, status_code=status.HTTP_201_CREATED)
def create_service(
    request: ServiceCreate,
    actor: User = Depends(get_active_user),
    controller: ServiceController = Depends(get_service_controller),
) -> Service:
    return controller.create(actor, request)


@router.get("", response_model=list[ServiceResponse])
def get_services(
    limit: int = Query(10, ge=1, le=100),
    offset: int = Query(0, ge=0),
    name: str | None = Query(None),
    provider_id: int | None = Query(None, gt=0),
    min_price: Decimal | None = Query(None, ge=0),
    max_price: Decimal | None = Query(None, ge=0),
    controller: ServiceController = Depends(get_service_controller),
) -> list[Service]:
    return controller.get_public(limit, offset, name, provider_id, min_price, max_price)


@router.get("/me", response_model=list[ServiceResponse])
def get_my_services(
    limit: int = Query(10, ge=1, le=100),
    offset: int = Query(0, ge=0),
    actor: User = Depends(get_active_user),
    controller: ServiceController = Depends(get_service_controller),
) -> list[Service]:
    return controller.get_mine(actor, limit, offset)


@router.get("/{service_id}", response_model=ServiceResponse)
def get_service(
    service_id: int = Path(..., gt=0),
    controller: ServiceController = Depends(get_service_controller),
) -> Service:
    return controller.get_public_by_id(service_id)


@router.patch("/{service_id}", response_model=ServiceResponse)
def update_service(
    request: ServiceUpdate,
    service_id: int = Path(..., gt=0),
    actor: User = Depends(get_active_user),
    controller: ServiceController = Depends(get_service_controller),
) -> Service:
    return controller.update(actor, service_id, request)


@router.delete("/{service_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_service(
    service_id: int = Path(..., gt=0),
    actor: User = Depends(get_active_user),
    controller: ServiceController = Depends(get_service_controller),
) -> Response:
    controller.delete(actor, service_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
