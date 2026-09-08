from sqlalchemy import Column, Integer, String, Text, DateTime
from sqlalchemy.sql import func
from app.core.database import Base


class PreTripNotice(Base):
    __tablename__ = "pre_trip_notice"

    id = Column(Integer, primary_key=True, autoincrement=True)
    content = Column(Text, nullable=False, comment="行前告知书正文")
    update_time = Column(DateTime, onupdate=func.now())
    create_time = Column(DateTime, server_default=func.now())