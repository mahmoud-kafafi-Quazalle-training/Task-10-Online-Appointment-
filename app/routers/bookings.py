from fastapi import APIRouter, Depends, Path, Query, status

from app.controllers.booking import BookingController
from app.dependencies import get_active_user, get_booking_controller
from app.models.booking import Booking
from app.models.user import User
from app.schemas.booking import BookingCreate, BookingResponse

router = APIRouter(prefix="/bookings", tags=["Bookings"])


@router.post("", response_model=BookingResponse, status_code=status.HTTP_201_CREATED)
def create_booking(
    request: BookingCreate,
    actor: User = Depends(get_active_user),
    controller: BookingController = Depends(get_booking_controller),
) -> Booking:
    return controller.create(actor, request)


@router.get("/me", response_model=list[BookingResponse])
def get_my_bookings(
    limit: int = Query(10, ge=1, le=100),
    offset: int = Query(0, ge=0),
    actor: User = Depends(get_active_user),
    controller: BookingController = Depends(get_booking_controller),
) -> list[Booking]:
    return controller.mine(actor, limit, offset)


@router.get("/provider", response_model=list[BookingResponse])
def get_provider_bookings(
    limit: int = Query(10, ge=1, le=100),
    offset: int = Query(0, ge=0),
    actor: User = Depends(get_active_user),
    controller: BookingController = Depends(get_booking_controller),
) -> list[Booking]:
    return controller.provider_list(actor, limit, offset)


@router.get("/{booking_id}", response_model=BookingResponse)
def get_booking(
    booking_id: int = Path(..., gt=0),
    actor: User = Depends(get_active_user),
    controller: BookingController = Depends(get_booking_controller),
) -> Booking:
    return controller.get(actor, booking_id)


@router.post("/{booking_id}/cancel", response_model=BookingResponse)
def cancel_booking(
    booking_id: int = Path(..., gt=0),
    actor: User = Depends(get_active_user),
    controller: BookingController = Depends(get_booking_controller),
) -> Booking:
    return controller.cancel(actor, booking_id)


@router.post("/{booking_id}/approve", response_model=BookingResponse)
def approve_booking(
    booking_id: int = Path(..., gt=0),
    actor: User = Depends(get_active_user),
    controller: BookingController = Depends(get_booking_controller),
) -> Booking:
    return controller.approve(actor, booking_id)


@router.post("/{booking_id}/reject", response_model=BookingResponse)
def reject_booking(
    booking_id: int = Path(..., gt=0),
    actor: User = Depends(get_active_user),
    controller: BookingController = Depends(get_booking_controller),
) -> Booking:
    return controller.reject(actor, booking_id)


@router.post("/{booking_id}/complete", response_model=BookingResponse)
def complete_booking(
    booking_id: int = Path(..., gt=0),
    actor: User = Depends(get_active_user),
    controller: BookingController = Depends(get_booking_controller),
) -> Booking:
    return controller.complete(actor, booking_id)
