from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy.exc import IntegrityError

from app.constants.user import UserRole
from app.exceptions import ConflictError, ForbiddenError, InvalidInputError, NotFoundError
from app.models.availability import Availability
from app.models.user import User
from app.repositories.availability import AvailabilityRepository
from app.schemas.availability import AvailabilityCreate, AvailabilityUpdate
from app.repositories.booking import BookingRepository


class AvailabilityService:
    def __init__(self, repository: AvailabilityRepository) -> None:
        self.repository = repository

    @staticmethod
    def require_provider(actor: User) -> None:
        if not actor.is_active or actor.role != UserRole.Provider:
            raise ForbiddenError("Active Provider role required.")

    @staticmethod
    def validate_times(start: datetime, end: datetime) -> None:
        if start <= datetime.now(timezone.utc):
            raise InvalidInputError("start_time must be in the future.")
        if end <= start:
            raise InvalidInputError("end_time must be after start_time.")

    def owned(self, actor: User, availability_id: int) -> Availability:
        self.require_provider(actor)
        availability = self.repository.get(availability_id)
        if availability is None:
            raise NotFoundError("Availability not found.")
        if availability.provider_id != actor.id:
            raise ForbiddenError("Availability belongs to another provider.")
        return availability

    def create(self, actor: User, request: AvailabilityCreate) -> Availability:
        self.require_provider(actor)
        self.validate_times(request.start_time, request.end_time)
        self.repository.lock_provider(actor.id)
        if self.repository.overlaps(actor.id, request.start_time, request.end_time):
            raise ConflictError("Availability overlaps another slot.")
        try:
            return self.repository.save(Availability(provider_id=actor.id, **request.model_dump()))
        except IntegrityError as error:
            raise ConflictError("Availability overlaps another slot.") from error

    def mine(self, actor: User, limit: int, offset: int) -> list[Availability]:
        self.require_provider(actor)
        return self.repository.mine(actor.id, limit, offset)

    def public(self, provider_id: int, day: date | None, limit: int, offset: int) -> list[Availability]:
        now = datetime.now(timezone.utc)
        start = max(now, datetime.combine(day, time.min, timezone.utc)) if day else now
        end = datetime.combine(day + timedelta(days=1), time.min, timezone.utc) if day else None
        return self.repository.public(provider_id, start, end, limit, offset)

    def update(self, actor: User, availability_id: int, request: AvailabilityUpdate) -> Availability:
        availability = self.owned(actor, availability_id)
        bookings = BookingRepository(self.repository.session)
        availability = bookings.lock_availability(availability.id)
        if bookings.has_active_for_availability(availability.id):
            raise ConflictError("Availability has an active booking.")
        values = request.model_dump(exclude_unset=True)
        start = values.get("start_time", availability.start_time)
        end = values.get("end_time", availability.end_time)
        if start.tzinfo is None:
            start = start.replace(tzinfo=timezone.utc)
        if end.tzinfo is None:
            end = end.replace(tzinfo=timezone.utc)
        self.validate_times(start, end)
        self.repository.lock_provider(actor.id)
        if self.repository.overlaps(actor.id, start, end, availability.id):
            raise ConflictError("Availability overlaps another slot.")
        for field, value in values.items():
            setattr(availability, field, value)
        try:
            return self.repository.save(availability)
        except IntegrityError as error:
            raise ConflictError("Availability overlaps another slot.") from error

    def delete(self, actor: User, availability_id: int) -> None:
        availability = self.owned(actor, availability_id)
        bookings = BookingRepository(self.repository.session)
        availability = bookings.lock_availability(availability.id)
        if bookings.has_any_for_availability(availability.id):
            raise ConflictError("Availability has bookings.")
        try:
            self.repository.delete(availability)
        except IntegrityError as error:
            raise ConflictError("Availability has bookings.") from error
