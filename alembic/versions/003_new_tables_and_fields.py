"""Add cloth_size, pre_trip_notice, service_agreement tables and new fields

Revision ID: 003
Revises: 002
Create Date: 2026-09-09
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa

revision: str = "003"
down_revision: Union[str, None] = "002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "cloth_size",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(10), nullable=False, comment="尺码名称"),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0", comment="排序"),
        sa.Column("create_time", sa.DateTime(), server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "cloth_size_picture",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("cloth_size_id", sa.Integer(), nullable=False, comment="尺码id"),
        sa.Column("url", sa.String(2083), nullable=False, comment="图片URL"),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0", comment="排序"),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["cloth_size_id"], ["cloth_size.id"], ondelete="CASCADE"),
    )
    op.create_table(
        "pre_trip_notice",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("content", sa.Text(), nullable=False, comment="行前告知书正文"),
        sa.Column("update_time", sa.DateTime(), nullable=True),
        sa.Column("create_time", sa.DateTime(), server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "service_agreement",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("content", sa.Text(), nullable=False, comment="服务协议正文"),
        sa.Column("update_time", sa.DateTime(), nullable=True),
        sa.Column("create_time", sa.DateTime(), server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
    )
    op.add_column(
        "orders",
        sa.Column("signature_url", sa.String(2083), nullable=True, comment="行前告知书电子签名图片URL"),
    )
    op.add_column(
        "students",
        sa.Column("weight", sa.Numeric(5, 2), nullable=True, comment="体重kg"),
    )
    op.add_column(
        "students",
        sa.Column("health_desc", sa.String(500), nullable=True, comment="健康情况说明"),
    )
    op.alter_column("course", "introduction", type_=sa.Text(), existing_type=sa.String(2000), comment="课程介绍")
    op.alter_column("course", "feature", type_=sa.Text(), existing_type=sa.String(2000), comment="课程特色")


def downgrade() -> None:
    op.alter_column("course", "feature", type_=sa.String(2000), existing_type=sa.Text(), comment="课程特色")
    op.alter_column("course", "introduction", type_=sa.String(2000), existing_type=sa.Text(), comment="课程介绍")
    op.drop_column("students", "health_desc")
    op.drop_column("students", "weight")
    op.drop_column("orders", "signature_url")
    op.drop_table("service_agreement")
    op.drop_table("pre_trip_notice")
    op.drop_table("cloth_size_picture")
    op.drop_table("cloth_size")