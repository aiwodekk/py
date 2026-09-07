from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from sqlalchemy.sql import func
from app.core.database import Base


class ClothSize(Base):
    __tablename__ = "cloth_size"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(10), nullable=False, comment="尺码名称")
    sort_order = Column(Integer, nullable=False, default=0, comment="排序")
    create_time = Column(DateTime, server_default=func.now())


class ClothSizePicture(Base):
    __tablename__ = "cloth_size_picture"

    id = Column(Integer, primary_key=True, autoincrement=True)
    cloth_size_id = Column(Integer, ForeignKey("cloth_size.id", ondelete="CASCADE"), nullable=False)
    url = Column(String(2083), nullable=False, comment="图片URL")
    sort_order = Column(Integer, nullable=False, default=0, comment="排序")
