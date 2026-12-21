"""Durable object deletion queue."""

import sqlalchemy as sa

from alembic import op

revision = "a191f25dc724"
down_revision = "9e472d8cf0b1"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "object_cleanup",
        sa.Column("key", sa.String(255), primary_key=True),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
    )


def downgrade():
    op.drop_table("object_cleanup")
