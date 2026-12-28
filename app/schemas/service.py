from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=150)]
Price = Annotated[Decimal, Field(gt=0, max_digits=10, decimal_places=2)]
Duration = Annotated[int, Field(gt=0, strict=True)]
Description = Annotated[str, Field(max_length=2000)]


class ServiceCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: Name
    description: Description = ""
    price: Price
    duration: Duration


class ServiceUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: Name | None = None
    description: Description | None = None
    price: Price | None = None
    duration: Duration | None = None
    is_active: bool | None = None

    @model_validator(mode="after")
    def validate_changes(self) -> "ServiceUpdate":
        if not self.model_fields_set or any(getattr(self, key) is None for key in self.model_fields_set):
            raise ValueError("Supply at least one non-null service field.")
        return self


class ServiceResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str
    description: str
    price: Decimal
    duration: int
    provider_id: int
    is_active: bool
    created_at: datetime


class ProviderResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    full_name: str
