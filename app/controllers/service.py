from decimal import Decimal

from app.models.service import Service
from app.models.user import User
from app.schemas.service import ServiceCreate, ServiceUpdate
from app.services.service import ServiceManagementService


class ServiceController:
    def __init__(self, service: ServiceManagementService) -> None:
        self._service = service

    def create(self, actor: User, request: ServiceCreate) -> Service:
        return self._service.create(actor, request)

    def get_public_by_id(self, service_id: int) -> Service:
        return self._service.get_public_by_id(service_id)

    def get_public(
        self,
        limit: int,
        offset: int,
        name: str | None,
        provider_id: int | None,
        min_price: Decimal | None,
        max_price: Decimal | None,
    ) -> list[Service]:
        return self._service.get_public(limit, offset, name, provider_id, min_price, max_price)

    def get_mine(self, actor: User, limit: int, offset: int) -> list[Service]:
        return self._service.get_mine(actor, limit, offset)

    def get_providers(self, limit: int, offset: int) -> list[User]:
        return self._service.get_providers(limit, offset)

    def update(self, actor: User, service_id: int, request: ServiceUpdate) -> Service:
        return self._service.update(actor, service_id, request)

    def delete(self, actor: User, service_id: int) -> None:
        self._service.delete(actor, service_id)
