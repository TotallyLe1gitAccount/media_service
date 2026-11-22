"""Rename video path columns to storage keys.

Revision ID: 9e472d8cf0b1
Revises: f517d604aebf
"""

from alembic import op


revision = "9e472d8cf0b1"
down_revision = "f517d604aebf"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column("videos", "raw_path", new_column_name="raw_key")
    op.alter_column("videos", "processed_path", new_column_name="processed_key")
    op.alter_column("videos", "thumbnail", new_column_name="thumbnail_key")


def downgrade() -> None:
    op.alter_column("videos", "thumbnail_key", new_column_name="thumbnail")
    op.alter_column("videos", "processed_key", new_column_name="processed_path")
    op.alter_column("videos", "raw_key", new_column_name="raw_path")
