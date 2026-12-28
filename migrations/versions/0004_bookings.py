import sqlalchemy as sa
from alembic import op

revision = "0004_bookings"
down_revision = "0003_availabilities"
branch_labels = None
depends_on = None


def upgrade():
    booking_status = sa.Enum("Pending", "Confirmed", "Rejected", "Cancelled", "Completed", name="booking_status")
    op.create_table(
        "bookings",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("customer_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("service_id", sa.Integer(), sa.ForeignKey("services.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("availability_id", sa.Integer(), sa.ForeignKey("availabilities.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("status", booking_status, nullable=False, server_default="Pending"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
    )
    op.create_index("ix_bookings_customer_id", "bookings", ["customer_id"])
    op.create_index("ix_bookings_service_id", "bookings", ["service_id"])
    op.create_index("ix_bookings_availability_id", "bookings", ["availability_id"])
    op.create_index("uq_bookings_active_availability", "bookings", ["availability_id"], unique=True,
                    postgresql_where=sa.text("status IN ('Pending', 'Confirmed')"))


def downgrade():
    op.drop_index("uq_bookings_active_availability", table_name="bookings")
    op.drop_index("ix_bookings_availability_id", table_name="bookings")
    op.drop_index("ix_bookings_service_id", table_name="bookings")
    op.drop_index("ix_bookings_customer_id", table_name="bookings")
    op.drop_table("bookings")
    sa.Enum(name="booking_status").drop(op.get_bind(), checkfirst=True)
