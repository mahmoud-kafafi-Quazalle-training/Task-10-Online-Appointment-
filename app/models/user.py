from datetime import datetime
from typing import TYPE_CHECKING

import sqlalchemy as sa
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.constants.user import UserRole
from app.database import Base

if TYPE_CHECKING:
    from app.models.service import Service
    from app.models.availability import Availability
    from app.models.booking import Booking


class User(Base):
    __tablename__ = "users"
    __table_args__ = (sa.UniqueConstraint("email", name="uq_users_email"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(sa.String(150))
    email: Mapped[str] = mapped_column(sa.String(254))
    hashed_password: Mapped[str] = mapped_column(sa.String(255))
    role: Mapped[UserRole] = mapped_column(sa.Enum(UserRole, name="user_role"), server_default="Customer")
    is_active: Mapped[bool] = mapped_column(server_default=sa.true())
    created_at: Mapped[datetime] = mapped_column(sa.DateTime(timezone=True), server_default=sa.func.now())
    services: Mapped[list["Service"]] = relationship(back_populates="provider")
    availabilities: Mapped[list["Availability"]] = relationship(back_populates="provider")
    bookings: Mapped[list["Booking"]] = relationship(back_populates="customer")
