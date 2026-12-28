from datetime import datetime, timezone

from sqlalchemy.exc import IntegrityError

from app.constants.booking import BookingStatus
from app.constants.user import UserRole
from app.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.models.availability import Availability
from app.models.booking import Booking
from app.models.service import Service
from app.models.user import User
from app.repositories.booking import BookingRepository
from app.repositories.service import ServiceRepository
from app.schemas.booking import BookingCreate


class BookingService:
    def __init__(self, bookings: BookingRepository, services: ServiceRepository) -> None:
        self.bookings = bookings
        self.services = services

    @staticmethod
    def require_role(actor: User, role: UserRole) -> None:
        if not actor.is_active or actor.role != role:
            raise ForbiddenError(f"Active {role.value} role required.")

    def get(self, actor: User, booking_id: int) -> Booking:
        if not actor.is_active:
            raise ForbiddenError("Account is disabled.")
        booking = self.bookings.get(booking_id)
        if booking is None:
            raise NotFoundError("Booking not found.")
        if actor.role == UserRole.Customer and booking.customer_id == actor.id:
            return booking
        if actor.role == UserRole.Provider and booking.service.provider_id == actor.id:
            return booking
        raise ForbiddenError("Booking belongs to another account.")

    def admin_get(self, actor: User, booking_id: int) -> Booking:
        self.require_role(actor, UserRole.Admin)
        booking = self.bookings.get(booking_id)
        if booking is None:
            raise NotFoundError("Booking not found.")
        return booking

    def create(self, actor: User, request: BookingCreate) -> Booking:
        self.require_role(actor, UserRole.Customer)
        availability = self.bookings.lock_availability(request.availability_id)
        if availability is None:
            raise NotFoundError("Availability not found.")
        service = self.services.get_by_id(request.service_id)
        if service is None:
            raise NotFoundError("Service not found.")
        self._validate_slot(availability, service)
        booking = Booking(
            customer_id=actor.id, service_id=service.id,
            availability_id=availability.id, status=BookingStatus.Pending,
        )
        availability.is_available = False
        try:
            return self.bookings.save(booking, availability)
        except IntegrityError as error:
            raise ConflictError("Availability is already booked.") from error

    def _validate_slot(self, availability: Availability, service: Service) -> None:
        start = availability.start_time
        end = availability.end_time
        if start.tzinfo is None:
            start = start.replace(tzinfo=timezone.utc)
        if end.tzinfo is None:
            end = end.replace(tzinfo=timezone.utc)
        if not availability.is_available or start <= datetime.now(timezone.utc):
            raise ConflictError("Availability is not open for booking.")
        if not service.is_active or not service.provider.is_active or service.provider.role != UserRole.Provider:
            raise ConflictError("Service is not available.")
        if availability.provider_id != service.provider_id:
            raise ConflictError("Service and availability belong to different Providers.")
        if (end - start).total_seconds() < service.duration * 60:
            raise ConflictError("Availability is shorter than the service duration.")
        if self.bookings.has_active_for_availability(availability.id):
            raise ConflictError("Availability is already booked.")

    def mine(self, actor: User, limit: int, offset: int) -> list[Booking]:
        self.require_role(actor, UserRole.Customer)
        return self.bookings.customer_bookings(actor.id, limit, offset)

    def provider_list(self, actor: User, limit: int, offset: int) -> list[Booking]:
        self.require_role(actor, UserRole.Provider)
        return self.bookings.provider_bookings(actor.id, limit, offset)

    def admin_list(self, actor: User, limit: int, offset: int) -> list[Booking]:
        self.require_role(actor, UserRole.Admin)
        return self.bookings.all(limit, offset)

    def cancel(self, actor: User, booking_id: int) -> Booking:
        self.require_role(actor, UserRole.Customer)
        booking = self.get(actor, booking_id)
        availability = self.bookings.lock_availability(booking.availability_id)
        self.bookings.refresh(booking)
        if booking.status not in (BookingStatus.Pending, BookingStatus.Confirmed):
            raise ConflictError("Booking cannot be cancelled.")
        if not self._is_future(availability):
            raise ConflictError("Past bookings cannot be cancelled.")
        booking.status = BookingStatus.Cancelled
        availability.is_available = True
        return self.bookings.save(booking, availability)

    def decide(self, actor: User, booking_id: int, approve: bool) -> Booking:
        self.require_role(actor, UserRole.Provider)
        booking = self.get(actor, booking_id)
        availability = self.bookings.lock_availability(booking.availability_id)
        self.bookings.refresh(booking)
        if booking.status != BookingStatus.Pending:
            raise ConflictError("Booking is no longer pending.")
        if approve and not self._is_future(availability):
            raise ConflictError("Past bookings cannot be approved.")
        booking.status = BookingStatus.Confirmed if approve else BookingStatus.Rejected
        if not approve and self._is_future(availability):
            availability.is_available = True
        return self.bookings.save(booking, availability)

    def complete(self, actor: User, booking_id: int) -> Booking:
        self.require_role(actor, UserRole.Provider)
        booking = self.get(actor, booking_id)
        availability = self.bookings.lock_availability(booking.availability_id)
        self.bookings.refresh(booking)
        if booking.status != BookingStatus.Confirmed:
            raise ConflictError("Only confirmed bookings can be completed.")
        end = availability.end_time
        if end.tzinfo is None:
            end = end.replace(tzinfo=timezone.utc)
        if end > datetime.now(timezone.utc):
            raise ConflictError("Booking slot has not ended.")
        booking.status = BookingStatus.Completed
        return self.bookings.save(booking, availability)

    @staticmethod
    def _is_future(availability: Availability) -> bool:
        start = availability.start_time
        if start.tzinfo is None:
            start = start.replace(tzinfo=timezone.utc)
        return start > datetime.now(timezone.utc)
