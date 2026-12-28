from datetime import datetime

from pydantic import AwareDatetime, BaseModel, ConfigDict, model_validator


class AvailabilityCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    start_time: AwareDatetime
    end_time: AwareDatetime


class AvailabilityUpdate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    start_time: AwareDatetime | None = None
    end_time: AwareDatetime | None = None
    is_available: bool | None = None

    @model_validator(mode="after")
    def validate_changes(self) -> "AvailabilityUpdate":
        if not self.model_fields_set or any(getattr(self, key) is None for key in self.model_fields_set):
            raise ValueError("Supply at least one non-null availability field.")
        return self


class AvailabilityResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    provider_id: int
    start_time: datetime
    end_time: datetime
    is_available: bool
