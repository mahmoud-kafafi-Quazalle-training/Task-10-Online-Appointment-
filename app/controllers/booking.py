from app.models.booking import Booking
from app.models.user import User
from app.schemas.booking import BookingCreate
from app.services.booking import BookingService


class BookingController:
    def __init__(self, service: BookingService) -> None:
        self.service = service

    def create(self, actor: User, request: BookingCreate) -> Booking:
        return self.service.create(actor, request)

    def get(self, actor: User, booking_id: int) -> Booking:
        return self.service.get(actor, booking_id)

    def mine(self, actor: User, limit: int, offset: int) -> list[Booking]:
        return self.service.mine(actor, limit, offset)

    def provider_list(self, actor: User, limit: int, offset: int) -> list[Booking]:
        return self.service.provider_list(actor, limit, offset)

    def cancel(self, actor: User, booking_id: int) -> Booking:
        return self.service.cancel(actor, booking_id)

    def approve(self, actor: User, booking_id: int) -> Booking:
        return self.service.decide(actor, booking_id, True)

    def reject(self, actor: User, booking_id: int) -> Booking:
        return self.service.decide(actor, booking_id, False)

    def complete(self, actor: User, booking_id: int) -> Booking:
        return self.service.complete(actor, booking_id)
