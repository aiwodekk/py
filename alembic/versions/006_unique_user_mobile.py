"""add unique index for user mobile

Revision ID: 006
Revises: 005
Create Date: 2026-12-09
"""
from typing import Sequence, Union
from alembic import op

revision: str = "006"
down_revision: Union[str, None] = "005"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_index("uq_user_mobile", "user", ["mobile"], unique=True)


def downgrade() -> None:
    op.drop_index("uq_user_mobile", table_name="user")
