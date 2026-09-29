"""Add order_signature history table

Revision ID: 005
Revises: 004
Create Date: 2026-09-29
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "005"
down_revision: Union[str, None] = "004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "order_signature",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("order_id", sa.Integer(), nullable=False, comment="订单id"),
        sa.Column("version", sa.Integer(), nullable=False, comment="签名版本号,从1开始递增"),
        sa.Column("signature_url", sa.String(2083), nullable=False, comment="行前告知书电子签名图片URL"),
        sa.Column("create_time", sa.DateTime(), server_default=sa.func.now(), comment="签署时间"),
        sa.ForeignKeyConstraint(["order_id"], ["orders.id"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("order_id", "version", name="uq_order_signature_order_version"),
    )

    # 历史数据回填: orders.signature_url 非空的订单各补一条 version=1
    connection = op.get_bind()
    rows = connection.execute(
        sa.text(
            "SELECT id, signature_url FROM orders "
            "WHERE signature_url IS NOT NULL AND signature_url <> ''"
        )
    ).fetchall()
    for order_id, signature_url in rows:
        connection.execute(
            sa.text(
                "INSERT INTO order_signature (order_id, version, signature_url) "
                "VALUES (:order_id, 1, :signature_url)"
            ),
            {"order_id": order_id, "signature_url": signature_url},
        )


def downgrade() -> None:
    op.drop_table("order_signature")
