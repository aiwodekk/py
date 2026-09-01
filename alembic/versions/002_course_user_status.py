"""Add status column to course_user

Revision ID: 002
Revises: 001
Create Date: 2026-09-01
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "002"
down_revision: Union[str, None] = "001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "course_user",
        sa.Column(
            "status",
            sa.Integer(),
            nullable=False,
            server_default="0",
            comment="参加状态: 0-已报名 1-已完成 2-取消",
        ),
    )


def downgrade() -> None:
    op.drop_column("course_user", "status")
