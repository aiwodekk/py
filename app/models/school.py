from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.sql import func
from app.core.database import Base


class School(Base):
    __tablename__ = "school"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(100), nullable=False, comment="学校名称")
    address = Column(String(200), comment="学校地址")
    contact = Column(String(30), comment="联系人")
    mobile = Column(String(128), comment="联系电话(AES加密)")
    create_time = Column(DateTime, server_default=func.now())
