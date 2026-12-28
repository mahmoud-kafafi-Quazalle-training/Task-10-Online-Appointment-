import sqlalchemy as sa
from alembic import op

revision = "0002_services"
down_revision = "0001_users"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "services",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(150), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("price", sa.Numeric(10, 2), nullable=False),
        sa.Column("duration", sa.Integer(), nullable=False),
        sa.Column("provider_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False, server_default=sa.func.now()),
        sa.CheckConstraint("length(trim(name)) > 0", name="ck_services_name"),
        sa.CheckConstraint("price > 0", name="ck_services_price"),
        sa.CheckConstraint("duration > 0", name="ck_services_duration"),
    )
    op.create_index("ix_services_provider_id", "services", ["provider_id"])


def downgrade():
    op.drop_index("ix_services_provider_id", table_name="services")
    op.drop_table("services")
