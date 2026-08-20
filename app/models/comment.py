from sqlalchemy import Column, Integer, String, DateTime, Text, ForeignKey
from sqlalchemy.sql import func
from app.core.database import Base


class Comment(Base):
    __tablename__ = "comment"

    id = Column(Integer, primary_key=True, autoincrement=True)
    post_id = Column(Integer, ForeignKey("post.id"), nullable=False, comment="帖子id")
    user_id = Column(Integer, ForeignKey("user.id"), nullable=False, comment="评论者id")
    content = Column(Text, nullable=False, comment="评论内容")
    parent_id = Column(Integer, default=0, comment="父评论id(0为顶级评论)")
    create_time = Column(DateTime, server_default=func.now())
