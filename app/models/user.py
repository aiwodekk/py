from sqlalchemy import Column, Integer, String, DateTime, Enum as SAEnum
from sqlalchemy.sql import func
from app.core.database import Base
import enum


class LoginMethod(enum.IntEnum):
    WX = 1
    SMS = 2
    PWD = 3


class UserRole(enum.IntEnum):
    USER = 1
    ADMIN = 2
    SUPER_ADMIN = 3


class UserStatus(enum.IntEnum):
    BANNED = -1
    NORMAL = 0
    PENDING = 1


class PersonalSchool(enum.IntEnum):
    PERSONAL = 0
    SCHOOL = 1


class User(Base):
    __tablename__ = "user"

    id = Column(Integer, primary_key=True, autoincrement=True)
    login_method = Column(Integer, nullable=False, comment="登录方式: 1-微信 2-短信 3-密码")
    openid = Column(String(64), unique=True, comment="微信openid")
    alipay_id = Column(String(64), comment="支付宝id")
    mobile = Column(String(128), comment="手机号(AES加密)")
    username = Column(String(30), unique=True, comment="用户名")
    password = Column(String(128), comment="密码(bcrypt)")
    role = Column(Integer, nullable=False, default=UserRole.USER.value, comment="角色: 1-用户 2-管理员 3-超级管理员")
    status = Column(Integer, nullable=False, default=UserStatus.NORMAL.value, comment="状态: -1-禁用 0-正常 1-待审核")
    nick_name = Column(String(30), comment="昵称")
    avatar_url = Column(String(2083), comment="头像URL")
    personal_school = Column(Integer, default=PersonalSchool.PERSONAL.value, comment="报名方式: 0-个人 1-学校")
    create_time = Column(DateTime, server_default=func.now())
    last_login_time = Column(DateTime, onupdate=func.now())
