from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.sql import func
from app.core.database import Base


class SmsVerifyCode(Base):
    __tablename__ = "sms_verify_code"

    id = Column(Integer, primary_key=True, autoincrement=True)
    mobile = Column(String(128), nullable=False, comment="手机号(加密)")
    code = Column(String(6), nullable=False, comment="验证码")
    expired_time = Column(DateTime, nullable=False, comment="过期时间")
    used = Column(Integer, default=0, comment="0-未使用 1-已使用")
    create_time = Column(DateTime, server_default=func.now())
