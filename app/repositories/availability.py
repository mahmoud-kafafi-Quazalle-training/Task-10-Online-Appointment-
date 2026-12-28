from datetime import datetime

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.constants.user import UserRole
from app.models.availability import Availability
from app.models.user import User


class AvailabilityRepository:
    def __init__(self, session: Session) -> None:
        self.session = session

    def get(self, availability_id: int) -> Availability | None:
        return self.session.get(Availability, availability_id)

    def lock_provider(self, provider_id: int) -> None:
        self.session.scalar(select(User.id).where(User.id == provider_id).with_for_update())

    def overlaps(self, provider_id: int, start: datetime, end: datetime, exclude_id: int | None = None) -> bool:
        query = select(Availability.id).where(
            Availability.provider_id == provider_id,
            Availability.start_time < end,
            Availability.end_time > start,
        )
        if exclude_id is not None:
            query = query.where(Availability.id != exclude_id)
        return self.session.scalar(query.limit(1)) is not None

    def mine(self, provider_id: int, limit: int, offset: int) -> list[Availability]:
        query = select(Availability).where(Availability.provider_id == provider_id)
        return list(self.session.scalars(query.order_by(Availability.start_time, Availability.id).limit(limit).offset(offset)))

    def public(self, provider_id: int, start: datetime, end: datetime | None, limit: int, offset: int) -> list[Availability]:
        query = select(Availability).join(User).where(
            Availability.provider_id == provider_id,
            Availability.is_available.is_(True),
            Availability.start_time >= start,
            User.is_active.is_(True),
            User.role == UserRole.Provider,
        )
        if end is not None:
            query = query.where(Availability.start_time < end)
        return list(self.session.scalars(query.order_by(Availability.start_time, Availability.id).limit(limit).offset(offset)))

    def save(self, availability: Availability) -> Availability:
        self.session.add(availability)
        try:
            self.session.commit()
            self.session.refresh(availability)
        except SQLAlchemyError:
            self.session.rollback()
            raise
        return availability

    def delete(self, availability: Availability) -> None:
        try:
            self.session.delete(availability)
            self.session.commit()
        except SQLAlchemyError:
            self.session.rollback()
            raise
