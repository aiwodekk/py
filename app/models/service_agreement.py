from sqlalchemy import Column, Integer, Text, DateTime
from sqlalchemy.sql import func
from app.core.database import Base


class ServiceAgreement(Base):
    __tablename__ = "service_agreement"

    id = Column(Integer, primary_key=True, autoincrement=True)
    content = Column(Text, nullable=False, comment="服务协议正文")
    update_time = Column(DateTime, onupdate=func.now())
    create_time = Column(DateTime, server_default=func.now())