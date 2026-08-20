from sqlalchemy import Column, Integer, String, DateTime, Text
from sqlalchemy.sql import func
from app.core.database import Base


class Information(Base):
    __tablename__ = "information"

    id = Column(Integer, primary_key=True, autoincrement=True)
    title = Column(String(100), nullable=False, comment="资讯标题")
    content = Column(Text, nullable=False, comment="资讯内容")
    cover_url = Column(String(2083), comment="封面图")
    create_time = Column(DateTime, server_default=func.now())
    publish_time = Column(DateTime, comment="发布时间")
