from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.constants.booking import BookingStatus


class BookingCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")
    service_id: int = Field(gt=0)
    availability_id: int = Field(gt=0)


class BookingResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    customer_id: int
    service_id: int
    availability_id: int
    status: BookingStatus
    created_at: datetime
