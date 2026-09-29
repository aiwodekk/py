"""Widen course.name to varchar(100)

Revision ID: 004
Revises: 003
Create Date: 2026-09-28
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "004"
down_revision: Union[str, None] = "003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.alter_column(
        "course",
        "name",
        existing_type=sa.String(40),
        type_=sa.String(100),
        existing_nullable=False,
    )


def downgrade() -> None:
    op.execute("UPDATE course SET name = LEFT(name, 40) WHERE CHAR_LENGTH(name) > 40")
    op.alter_column(
        "course",
        "name",
        existing_type=sa.String(100),
        type_=sa.String(40),
        existing_nullable=False,
    )
