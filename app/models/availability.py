from datetime import datetime
from typing import TYPE_CHECKING

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base

if TYPE_CHECKING:
    from app.models.user import User
    from app.models.booking import Booking


class Availability(Base):
    __tablename__ = "availabilities"
    __table_args__ = (
        sa.CheckConstraint("end_time > start_time", name="ck_availabilities_time_order"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    provider_id: Mapped[int] = mapped_column(sa.ForeignKey("users.id", ondelete="RESTRICT"), index=True)
    start_time: Mapped[datetime] = mapped_column(sa.DateTime(timezone=True))
    end_time: Mapped[datetime] = mapped_column(sa.DateTime(timezone=True))
    is_available: Mapped[bool] = mapped_column(server_default=sa.true())

    provider: Mapped["User"] = relationship(back_populates="availabilities")
    bookings: Mapped[list["Booking"]] = relationship(back_populates="availability")
