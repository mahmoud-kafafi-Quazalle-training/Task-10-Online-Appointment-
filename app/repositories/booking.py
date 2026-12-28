from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.constants.booking import BookingStatus
from app.models.availability import Availability
from app.models.booking import Booking
from app.models.service import Service


ACTIVE = (BookingStatus.Pending, BookingStatus.Confirmed)


class BookingRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get(self, booking_id: int) -> Booking | None:
        return self.session.get(Booking, booking_id)

    def refresh(self, booking: Booking) -> None:
        self.session.refresh(booking)

    def lock_availability(self, availability_id: int) -> Availability | None:
        query = select(Availability).where(Availability.id == availability_id).with_for_update()
        return self.session.scalar(query)

    def has_active_for_availability(self, availability_id: int) -> bool:
        query = select(Booking.id).where(Booking.availability_id == availability_id, Booking.status.in_(ACTIVE))
        return self.session.scalar(query.limit(1)) is not None

    def has_any_for_availability(self, availability_id: int) -> bool:
        query = select(Booking.id).where(Booking.availability_id == availability_id)
        return self.session.scalar(query.limit(1)) is not None

    def customer_bookings(self, customer_id: int, limit: int, offset: int) -> list[Booking]:
        query = select(Booking).where(Booking.customer_id == customer_id)
        return list(self.session.scalars(query.order_by(Booking.id).limit(limit).offset(offset)))

    def provider_bookings(self, provider_id: int, limit: int, offset: int) -> list[Booking]:
        query = select(Booking).join(Service).where(Service.provider_id == provider_id)
        return list(self.session.scalars(query.order_by(Booking.id).limit(limit).offset(offset)))

    def all(self, limit: int, offset: int) -> list[Booking]:
        return list(self.session.scalars(select(Booking).order_by(Booking.id).limit(limit).offset(offset)))

    def save(self, booking: Booking, availability: Availability) -> Booking:
        self.session.add(booking)
        self.session.add(availability)
        try:
            self.session.commit()
            self.session.refresh(booking)
        except SQLAlchemyError:
            self.session.rollback()
            raise
        return booking
