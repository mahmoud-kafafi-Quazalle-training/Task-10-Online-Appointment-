from decimal import Decimal

from sqlalchemy.exc import IntegrityError

from app.constants.user import UserRole
from app.exceptions import ConflictError, ForbiddenError, InvalidInputError, NotFoundError
from app.models.service import Service
from app.models.user import User
from app.repositories.service import ServiceRepository
from app.repositories.user import UserRepository
from app.schemas.service import ServiceCreate, ServiceUpdate


class ServiceManagementService:
    def __init__(self, repository: ServiceRepository, user_repository: UserRepository) -> None:
        self._repository = repository
        self._user_repository = user_repository

    @staticmethod
    def _require_provider(actor: User) -> None:
        if not actor.is_active:
            raise ForbiddenError("Account is disabled.")
        if actor.role != UserRole.Provider:
            raise ForbiddenError("Provider role required.")

    def _owned_service(self, actor: User, service_id: int) -> Service:
        self._require_provider(actor)
        service = self._repository.get_by_id(service_id)
        if service is None:
            raise NotFoundError("Service not found.")
        if service.provider_id != actor.id:
            raise ForbiddenError("Service belongs to another provider.")
        return service

    def create(self, actor: User, request: ServiceCreate) -> Service:
        self._require_provider(actor)
        service = Service(provider_id=actor.id, **request.model_dump())
        return self._repository.create(service)

    def get_public_by_id(self, service_id: int) -> Service:
        service = self._repository.get_public_by_id(service_id)
        if service is None:
            raise NotFoundError("Service not found.")
        return service

    def get_public(
        self,
        limit: int,
        offset: int,
        name: str | None,
        provider_id: int | None,
        min_price: Decimal | None,
        max_price: Decimal | None,
    ) -> list[Service]:
        if min_price is not None and max_price is not None and min_price > max_price:
            raise InvalidInputError("min_price cannot exceed max_price.")
        if name is not None:
            name = name.strip()
        return self._repository.get_public(limit, offset, name, provider_id, min_price, max_price)

    def get_mine(self, actor: User, limit: int, offset: int) -> list[Service]:
        self._require_provider(actor)
        return self._repository.get_by_provider(actor.id, limit, offset)

    def get_providers(self, limit: int, offset: int) -> list[User]:
        return self._user_repository.get_active_providers(limit, offset)

    def update(self, actor: User, service_id: int, request: ServiceUpdate) -> Service:
        service = self._owned_service(actor, service_id)
        for field, value in request.model_dump(exclude_unset=True).items():
            setattr(service, field, value)
        return self._repository.update(service)

    def delete(self, actor: User, service_id: int) -> None:
        service = self._owned_service(actor, service_id)
        if self._repository.has_bookings(service_id):
            raise ConflictError("Service has bookings; deactivate it instead.")
        try:
            self._repository.delete(service)
        except IntegrityError as error:
            raise ConflictError("Service has related records; deactivate it instead.") from error
