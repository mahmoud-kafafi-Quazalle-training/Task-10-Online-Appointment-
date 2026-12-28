from datetime import date

from fastapi import APIRouter, Depends, Path, Query, Response, status

from app.controllers.availability import AvailabilityController
from app.dependencies import get_active_user, get_availability_controller
from app.models.availability import Availability
from app.models.user import User
from app.schemas.availability import AvailabilityCreate, AvailabilityResponse, AvailabilityUpdate

router = APIRouter(prefix="/availabilities", tags=["Availability"])


@router.post("", response_model=AvailabilityResponse, status_code=status.HTTP_201_CREATED)
def create_availability(
    request: AvailabilityCreate,
    actor: User = Depends(get_active_user),
    controller: AvailabilityController = Depends(get_availability_controller),
) -> Availability:
    return controller.create(actor, request)


@router.get("", response_model=list[AvailabilityResponse])
def get_availabilities(
    provider_id: int = Query(..., gt=0),
    date: date | None = Query(None),
    limit: int = Query(10, ge=1, le=100),
    offset: int = Query(0, ge=0),
    controller: AvailabilityController = Depends(get_availability_controller),
) -> list[Availability]:
    return controller.public(provider_id, date, limit, offset)


@router.get("/me", response_model=list[AvailabilityResponse])
def get_my_availabilities(
    limit: int = Query(10, ge=1, le=100),
    offset: int = Query(0, ge=0),
    actor: User = Depends(get_active_user),
    controller: AvailabilityController = Depends(get_availability_controller),
) -> list[Availability]:
    return controller.mine(actor, limit, offset)


@router.patch("/{availability_id}", response_model=AvailabilityResponse)
def update_availability(
    request: AvailabilityUpdate,
    availability_id: int = Path(..., gt=0),
    actor: User = Depends(get_active_user),
    controller: AvailabilityController = Depends(get_availability_controller),
) -> Availability:
    return controller.update(actor, availability_id, request)


@router.delete("/{availability_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_availability(
    availability_id: int = Path(..., gt=0),
    actor: User = Depends(get_active_user),
    controller: AvailabilityController = Depends(get_availability_controller),
) -> Response:
    controller.delete(actor, availability_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
