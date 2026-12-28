from app.models.booking import Booking
from app.models.user import User
from app.services.booking import BookingService


class AdminBookingController:
    def __init__(self, service: BookingService) -> None:
        self.service = service

    def list_all(self, actor: User, limit: int, offset: int) -> list[Booking]:
        return self.service.admin_list(actor, limit, offset)

    def get(self, actor: User, booking_id: int) -> Booking:
        return self.service.admin_get(actor, booking_id)
