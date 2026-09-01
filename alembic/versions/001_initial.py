"""Initial migration: create all tables

Revision ID: 001
Revises:
Create Date: 2026-07-08
"""
from typing import Sequence, Union
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql

revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "user",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("login_method", sa.Integer(), nullable=False, comment="登录方式: 1-微信 2-短信 3-密码"),
        sa.Column("openid", sa.String(64), nullable=True, comment="微信openid"),
        sa.Column("alipay_id", sa.String(64), nullable=True, comment="支付宝id"),
        sa.Column("mobile", sa.String(128), nullable=True, comment="手机号(AES加密)"),
        sa.Column("username", sa.String(30), nullable=True, comment="用户名"),
        sa.Column("password", sa.String(128), nullable=True, comment="密码(bcrypt)"),
        sa.Column("role", sa.Integer(), nullable=False, server_default="1", comment="角色: 1-用户 2-管理员 3-超级管理员"),
        sa.Column("status", sa.Integer(), nullable=False, server_default="0", comment="状态: -1-禁用 0-正常 1-待审核"),
        sa.Column("nick_name", sa.String(30), nullable=True, comment="昵称"),
        sa.Column("avatar_url", sa.String(2083), nullable=True, comment="头像URL"),
        sa.Column("personal_school", sa.Integer(), nullable=True, server_default="0", comment="报名方式: 0-个人 1-学校"),
        sa.Column("create_time", sa.DateTime(), server_default=sa.func.now()),
        sa.Column("last_login_time", sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("openid"),
        sa.UniqueConstraint("username"),
    )
    op.create_table(
        "course",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(40), nullable=False, comment="课程名称"),
        sa.Column("creator", sa.Integer(), nullable=False, comment="创建者id"),
        sa.Column("topic", sa.String(30), nullable=False, comment="课程主题"),
        sa.Column("student", sa.String(30), nullable=False, comment="面向人群"),
        sa.Column("duration_day", sa.Integer(), nullable=False, comment="持续天数"),
        sa.Column("duration_night", sa.Integer(), nullable=False, comment="持续夜晚数"),
        sa.Column("position", sa.String(20), nullable=False, comment="课程地点"),
        sa.Column("weight", sa.Integer(), nullable=False, server_default="0", comment="权重"),
        sa.Column("introduction", sa.String(2000), nullable=False, comment="课程介绍"),
        sa.Column("feature", sa.String(2000), nullable=False, comment="课程特色"),
        sa.Column("service", sa.String(2000), nullable=True, comment="课程服务/封面图片"),
        sa.Column("schedule", sa.String(2000), nullable=True, comment="课程安排/搜索关键词"),
        sa.Column("home_foreign", sa.Integer(), nullable=False, server_default="0", comment="0-国内 1-国外"),
        sa.Column("create_time", sa.DateTime(), server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "course_rule",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("course_id", sa.Integer(), nullable=False, comment="课程id"),
        sa.Column("departure_location", sa.String(50), nullable=False, comment="出发地"),
        sa.Column("departure_time", sa.DateTime(), nullable=False, comment="出发时间"),
        sa.Column("price", sa.Numeric(10, 2), nullable=False, comment="价格(元)"),
        sa.Column("original_price", sa.Numeric(10, 2), nullable=False, comment="原价(元)"),
        sa.Column("registration_deadline", sa.DateTime(), nullable=True, comment="报名截止时间"),
        sa.Column("start_time", sa.DateTime(), nullable=True, comment="课程开始时间"),
        sa.Column("end_time", sa.DateTime(), nullable=True, comment="课程结束时间"),
        sa.Column("create_time", sa.DateTime(), server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["course_id"], ["course.id"]),
    )
    op.create_table(
        "course_picture",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("course_id", sa.Integer(), nullable=False),
        sa.Column("url", sa.String(2083), nullable=False, comment="图片URL"),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["course_id"], ["course.id"]),
    )
    op.create_table(
        "course_rule_picture",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("course_rule_id", sa.Integer(), nullable=False),
        sa.Column("url", sa.String(2083), nullable=False, comment="图片URL"),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["course_rule_id"], ["course_rule.id"]),
    )
    op.create_table(
        "course_user",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("course_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["course_id"], ["course.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["user.id"]),
    )
    op.create_table(
        "students",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(30), nullable=False, comment="姓名"),
        sa.Column("gender", sa.Integer(), nullable=True, comment="性别"),
        sa.Column("height", sa.Integer(), nullable=True, comment="身高cm"),
        sa.Column("cloth", sa.String(30), nullable=True, comment="衣服尺码"),
        sa.Column("birthday", sa.DateTime(), nullable=True, comment="生日"),
        sa.Column("grade", sa.String(30), nullable=True, comment="年级"),
        sa.Column("classes", sa.String(30), nullable=True, comment="班级"),
        sa.Column("minzu", sa.String(30), nullable=True, comment="民族"),
        sa.Column("mobile", sa.String(128), nullable=True, comment="手机号(AES加密)"),
        sa.Column("id_type", sa.Integer(), nullable=True, comment="证件类型"),
        sa.Column("id_card", sa.String(256), nullable=True, comment="身份证号(AES加密)"),
        sa.Column("health_status", sa.Integer(), nullable=True, comment="健康状况"),
        sa.Column("education", sa.String(30), nullable=True, comment="学校/教育"),
        sa.Column("discount", sa.Integer(), nullable=True, comment="折扣"),
        sa.Column("allergy", sa.String(500), nullable=True, comment="过敏史"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "guardian",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("mobile", sa.String(128), nullable=True, comment="手机号(AES加密)"),
        sa.Column("name", sa.String(30), nullable=True, comment="姓名"),
        sa.Column("role", sa.Integer(), nullable=True, comment="角色: 1-父亲 2-母亲 3-其他"),
        sa.Column("id_type", sa.Integer(), nullable=True, comment="证件类型"),
        sa.Column("id_card", sa.String(256), nullable=True, comment="身份证号(AES加密)"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "orders",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("code", sa.String(64), nullable=False, comment="订单流水号"),
        sa.Column("course_id", sa.Integer(), nullable=False),
        sa.Column("course_rule_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("departure_time", sa.DateTime(), nullable=False, comment="用户出发时间"),
        sa.Column("original_price", sa.Numeric(10, 2), nullable=False, comment="原价(元)"),
        sa.Column("discount_price", sa.Numeric(10, 2), nullable=False, comment="折扣价(元)"),
        sa.Column("num", sa.Integer(), nullable=False, comment="购买数量"),
        sa.Column("status", sa.Integer(), nullable=False, comment="订单状态: 0-已取消 1-初始 2-未支付 3-成功 4-退款 5-其他"),
        sa.Column("pay_method", sa.Integer(), nullable=True, comment="支付方式: 1-微信 2-支付宝"),
        sa.Column("create_time", sa.DateTime(), server_default=sa.func.now()),
        sa.Column("pay_time", sa.DateTime(), nullable=True),
        sa.Column("comment", sa.Text(), nullable=True, comment="退款理由"),
        sa.Column("refund_time", sa.DateTime(), nullable=True),
        sa.Column("on_off", sa.Integer(), nullable=False, server_default="0", comment="0-线上 1-线下"),
        sa.Column("course_picture", sa.String(2083), nullable=True, comment="课程照片"),
        sa.Column("personal_school", sa.Integer(), nullable=False, server_default="0", comment="0-个人 1-学校"),
        sa.Column("updated", sa.Integer(), nullable=False, server_default="0", comment="0-未更新 1-已更新"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("code"),
        sa.ForeignKeyConstraint(["course_id"], ["course.id"]),
        sa.ForeignKeyConstraint(["course_rule_id"], ["course_rule.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["user.id"]),
    )
    op.create_table(
        "order_student",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("order_id", sa.Integer(), nullable=False),
        sa.Column("student_id", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["order_id"], ["orders.id"]),
        sa.ForeignKeyConstraint(["student_id"], ["students.id"]),
    )
    op.create_table(
        "order_guardian",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("order_id", sa.Integer(), nullable=False),
        sa.Column("guardian_id", sa.Integer(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["order_id"], ["orders.id"]),
        sa.ForeignKeyConstraint(["guardian_id"], ["guardian.id"]),
    )
    op.create_table(
        "post",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("content", sa.Text(), nullable=False, comment="帖子内容"),
        sa.Column("create_time", sa.DateTime(), server_default=sa.func.now()),
        sa.Column("like_count", sa.Integer(), server_default="0", comment="点赞数"),
        sa.Column("comment_count", sa.Integer(), server_default="0", comment="评论数"),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["user_id"], ["user.id"]),
    )
    op.create_table(
        "post_picture",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("post_id", sa.Integer(), nullable=False),
        sa.Column("url", sa.String(2083), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["post_id"], ["post.id"]),
    )
    op.create_table(
        "post_liker",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("post_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("create_time", sa.DateTime(), server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["post_id"], ["post.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["user.id"]),
    )
    op.create_table(
        "comment",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("post_id", sa.Integer(), nullable=False, comment="帖子id"),
        sa.Column("user_id", sa.Integer(), nullable=False, comment="评论者id"),
        sa.Column("content", sa.Text(), nullable=False, comment="评论内容"),
        sa.Column("parent_id", sa.Integer(), server_default="0", comment="父评论id"),
        sa.Column("create_time", sa.DateTime(), server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["post_id"], ["post.id"]),
        sa.ForeignKeyConstraint(["user_id"], ["user.id"]),
    )
    op.create_table(
        "school",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("name", sa.String(100), nullable=False, comment="学校名称"),
        sa.Column("address", sa.String(200), nullable=True, comment="学校地址"),
        sa.Column("contact", sa.String(30), nullable=True, comment="联系人"),
        sa.Column("mobile", sa.String(128), nullable=True, comment="联系电话(AES加密)"),
        sa.Column("create_time", sa.DateTime(), server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "information",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("title", sa.String(100), nullable=False, comment="资讯标题"),
        sa.Column("content", sa.Text(), nullable=False, comment="资讯内容"),
        sa.Column("cover_url", sa.String(2083), nullable=True, comment="封面图"),
        sa.Column("create_time", sa.DateTime(), server_default=sa.func.now()),
        sa.Column("publish_time", sa.DateTime(), nullable=True, comment="发布时间"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "sms_verify_code",
        sa.Column("id", sa.Integer(), autoincrement=True, nullable=False),
        sa.Column("mobile", sa.String(128), nullable=False, comment="手机号(加密)"),
        sa.Column("code", sa.String(6), nullable=False, comment="验证码"),
        sa.Column("expired_time", sa.DateTime(), nullable=False, comment="过期时间"),
        sa.Column("used", sa.Integer(), server_default="0", comment="0-未使用 1-已使用"),
        sa.Column("create_time", sa.DateTime(), server_default=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
    )


def downgrade() -> None:
    op.drop_table("sms_verify_code")
    op.drop_table("information")
    op.drop_table("school")
    op.drop_table("comment")
    op.drop_table("post_liker")
    op.drop_table("post_picture")
    op.drop_table("post")
    op.drop_table("order_guardian")
    op.drop_table("order_student")
    op.drop_table("orders")
    op.drop_table("guardian")
    op.drop_table("students")
    op.drop_table("course_user")
    op.drop_table("course_rule_picture")
    op.drop_table("course_picture")
    op.drop_table("course_rule")
    op.drop_table("course")
    op.drop_table("user")
