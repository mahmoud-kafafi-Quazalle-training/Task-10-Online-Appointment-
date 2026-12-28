from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.constants.user import UserRole
from app.models.service import Service
from app.models.booking import Booking
from app.models.user import User


class ServiceRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_id(self, service_id: int) -> Service | None:
        return self._session.get(Service, service_id)

    def has_bookings(self, service_id: int) -> bool:
        query = select(Booking.id).where(Booking.service_id == service_id)
        return self._session.scalar(query.limit(1)) is not None

    def get_public_by_id(self, service_id: int) -> Service | None:
        query = select(Service).join(User).where(
            Service.id == service_id,
            Service.is_active.is_(True),
            User.is_active.is_(True),
            User.role == UserRole.Provider,
        )
        return self._session.scalar(query)

    def get_public(
        self,
        limit: int,
        offset: int,
        name: str | None,
        provider_id: int | None,
        min_price: Decimal | None,
        max_price: Decimal | None,
    ) -> list[Service]:
        query = select(Service).join(User).where(
            Service.is_active.is_(True),
            User.is_active.is_(True),
            User.role == UserRole.Provider,
        )
        if name:
            query = query.where(Service.name.icontains(name, autoescape=True))
        if provider_id is not None:
            query = query.where(Service.provider_id == provider_id)
        if min_price is not None:
            query = query.where(Service.price >= min_price)
        if max_price is not None:
            query = query.where(Service.price <= max_price)
        query = query.order_by(Service.id).limit(limit).offset(offset)
        return list(self._session.scalars(query))

    def get_by_provider(self, provider_id: int, limit: int, offset: int) -> list[Service]:
        query = select(Service).where(Service.provider_id == provider_id)
        query = query.order_by(Service.id).limit(limit).offset(offset)
        return list(self._session.scalars(query))

    def create(self, service: Service) -> Service:
        self._session.add(service)
        return self.update(service)

    def update(self, service: Service) -> Service:
        try:
            self._session.commit()
            self._session.refresh(service)
        except SQLAlchemyError:
            self._session.rollback()
            raise
        return service

    def delete(self, service: Service) -> None:
        try:
            self._session.delete(service)
            self._session.commit()
        except SQLAlchemyError:
            self._session.rollback()
            raise
