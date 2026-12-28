from datetime import date

from app.models.availability import Availability
from app.models.user import User
from app.schemas.availability import AvailabilityCreate, AvailabilityUpdate
from app.services.availability import AvailabilityService


class AvailabilityController:
    def __init__(self, service: AvailabilityService) -> None:
        self.service = service

    def create(self, actor: User, request: AvailabilityCreate) -> Availability:
        return self.service.create(actor, request)

    def mine(self, actor: User, limit: int, offset: int) -> list[Availability]:
        return self.service.mine(actor, limit, offset)

    def public(self, provider_id: int, day: date | None, limit: int, offset: int) -> list[Availability]:
        return self.service.public(provider_id, day, limit, offset)

    def update(self, actor: User, availability_id: int, request: AvailabilityUpdate) -> Availability:
        return self.service.update(actor, availability_id, request)

    def delete(self, actor: User, availability_id: int) -> None:
        self.service.delete(actor, availability_id)
