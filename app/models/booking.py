from datetime import datetime
from typing import TYPE_CHECKING

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.constants.booking import BookingStatus
from app.database import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.service import Service
    from app.models.availability import Availability


class Booking(Base):
    __tablename__ = "bookings"

    id: Mapped[int] = mapped_column(primary_key=True)
    customer_id: Mapped[int] = mapped_column(sa.ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    service_id: Mapped[int] = mapped_column(sa.ForeignKey("services.id", ondelete="RESTRICT"), index=True)
    availability_id: Mapped[int] = mapped_column(sa.ForeignKey("availabilities.id", ondelete="RESTRICT"), index=True)
    status: Mapped[BookingStatus] = mapped_column(
        sa.Enum(BookingStatus, name="booking_status"), server_default=BookingStatus.Pending.value,
    )
    created_at: Mapped[datetime] = mapped_column(sa.DateTime(timezone=True), server_default=sa.func.now())

    customer: Mapped["User"] = relationship(back_populates="bookings")
    service: Mapped["Service"] = relationship(back_populates="bookings")
    availability: Mapped["Availability"] = relationship(back_populates="bookings")
