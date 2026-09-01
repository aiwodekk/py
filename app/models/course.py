from sqlalchemy import Column, Integer, String, DateTime, Numeric, ForeignKey
from sqlalchemy.sql import func
from app.core.database import Base


class Course(Base):
    __tablename__ = "course"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(40), nullable=False, comment="课程名称")
    creator = Column(Integer, nullable=False, comment="创建者id")
    topic = Column(String(30), nullable=False, comment="课程主题")
    student = Column(String(30), nullable=False, comment="面向人群")
    duration_day = Column(Integer, nullable=False, comment="持续天数")
    duration_night = Column(Integer, nullable=False, comment="持续夜晚数")
    position = Column(String(20), nullable=False, comment="课程地点")
    weight = Column(Integer, nullable=False, default=0, comment="权重")
    introduction = Column(String(2000), nullable=False, comment="课程介绍")
    feature = Column(String(2000), nullable=False, comment="课程特色")
    service = Column(String(2000), comment="课程服务/封面图片")
    schedule = Column(String(2000), comment="课程安排/搜索关键词")
    home_foreign = Column(Integer, nullable=False, default=0, comment="0-国内 1-国外")
    create_time = Column(DateTime, server_default=func.now())


class CourseRule(Base):
    __tablename__ = "course_rule"

    id = Column(Integer, primary_key=True, autoincrement=True)
    course_id = Column(Integer, ForeignKey("course.id"), nullable=False, comment="课程id")
    departure_location = Column(String(50), nullable=False, comment="出发地")
    departure_time = Column(DateTime, nullable=False, comment="出发时间")
    price = Column(Numeric(10, 2), nullable=False, comment="价格(元)")
    original_price = Column(Numeric(10, 2), nullable=False, comment="原价(元)")
    registration_deadline = Column(DateTime, nullable=True, comment="报名截止时间")
    start_time = Column(DateTime, nullable=True, comment="课程开始时间")
    end_time = Column(DateTime, nullable=True, comment="课程结束时间")
    create_time = Column(DateTime, server_default=func.now())


class CoursePicture(Base):
    __tablename__ = "course_picture"

    id = Column(Integer, primary_key=True, autoincrement=True)
    course_id = Column(Integer, ForeignKey("course.id"), nullable=False, comment="课程id")
    url = Column(String(2083), nullable=False, comment="图片URL")


class CourseRulePicture(Base):
    __tablename__ = "course_rule_picture"

    id = Column(Integer, primary_key=True, autoincrement=True)
    course_rule_id = Column(Integer, ForeignKey("course_rule.id"), nullable=False, comment="课程规则id")
    url = Column(String(2083), nullable=False, comment="图片URL")


class CourseUser(Base):
    __tablename__ = "course_user"

    id = Column(Integer, primary_key=True, autoincrement=True)
    course_id = Column(Integer, ForeignKey("course.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("user.id"), nullable=False)
    status = Column(Integer, nullable=False, default=0, comment="参加状态: 0-已报名 1-已完成 2-取消")
