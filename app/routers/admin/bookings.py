from fastapi import APIRouter, Depends, Path, Query

from app.controllers.admin.bookings import AdminBookingController
from app.dependencies import get_active_user, get_admin_booking_controller
from app.models.booking import Booking
from app.models.user import User
from app.schemas.booking import BookingResponse

router = APIRouter(prefix="/api/admin/bookings", tags=["Admin Bookings"])


@router.get("", response_model=list[BookingResponse])
def get_all_bookings(
    limit: int = Query(10, ge=1, le=100),
    offset: int = Query(0, ge=0),
    actor: User = Depends(get_active_user),
    controller: AdminBookingController = Depends(get_admin_booking_controller),
) -> list[Booking]:
    return controller.list_all(actor, limit, offset)


@router.get("/{booking_id}", response_model=BookingResponse)
def get_admin_booking(
    booking_id: int = Path(..., gt=0),
    actor: User = Depends(get_active_user),
    controller: AdminBookingController = Depends(get_admin_booking_controller),
) -> Booking:
    return controller.get(actor, booking_id)
