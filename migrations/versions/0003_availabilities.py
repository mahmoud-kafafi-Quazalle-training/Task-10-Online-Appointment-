import sqlalchemy as sa
from alembic import op

revision = "0003_availabilities"
down_revision = "0002_services"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("CREATE EXTENSION IF NOT EXISTS btree_gist")
    op.create_table(
        "availabilities",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("provider_id", sa.Integer(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("start_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("end_time", sa.DateTime(timezone=True), nullable=False),
        sa.Column("is_available", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.CheckConstraint("end_time > start_time", name="ck_availabilities_time_order"),
    )
    op.create_index("ix_availabilities_provider_id", "availabilities", ["provider_id"])
    op.execute(
        "ALTER TABLE availabilities ADD CONSTRAINT ex_availabilities_provider_time "
        "EXCLUDE USING gist (provider_id WITH =, tstzrange(start_time, end_time, '[)') WITH &&)"
    )


def downgrade():
    op.drop_index("ix_availabilities_provider_id", table_name="availabilities")
    op.drop_table("availabilities")
