from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, BigInteger, Text, Numeric, UniqueConstraint
from sqlalchemy.sql import func
from app.core.database import Base


class Orders(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, autoincrement=True)
    code = Column(String(64), unique=True, nullable=False, comment="订单流水号")
    course_id = Column(Integer, ForeignKey("course.id"), nullable=False)
    course_rule_id = Column(Integer, ForeignKey("course_rule.id"), nullable=False)
    user_id = Column(Integer, ForeignKey("user.id"), nullable=False)
    departure_time = Column(DateTime, nullable=False, comment="用户出发时间")
    original_price = Column(Numeric(10, 2), nullable=False, comment="原价(元)")
    discount_price = Column(Numeric(10, 2), nullable=False, comment="折扣价(元)")
    num = Column(Integer, nullable=False, comment="购买数量")
    status = Column(Integer, nullable=False, comment="订单状态: 0-已取消 1-初始 2-未支付 3-成功 4-退款申请中 5-其他 6-退款成功")
    pay_method = Column(Integer, comment="支付方式: 1-微信 2-支付宝")
    create_time = Column(DateTime, server_default=func.now())
    pay_time = Column(DateTime)
    comment = Column(Text, comment="退款理由")
    refund_time = Column(DateTime)
    on_off = Column(Integer, nullable=False, default=0, comment="0-线上 1-线下")
    course_picture = Column(String(2083), comment="课程照片")
    personal_school = Column(Integer, nullable=False, default=0, comment="0-个人 1-学校")
    signature_url = Column(String(2083), comment="行前告知书电子签名图片URL")
    updated = Column(Integer, nullable=False, default=0, comment="0-未更新 1-已更新")


class OrderSignature(Base):
    __tablename__ = "order_signature"
    __table_args__ = (
        UniqueConstraint("order_id", "version", name="uq_order_signature_order_version"),
    )

    id = Column(Integer, primary_key=True, autoincrement=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False, comment="订单id")
    version = Column(Integer, nullable=False, comment="签名版本号,从1开始递增")
    signature_url = Column(String(2083), nullable=False, comment="行前告知书电子签名图片URL")
    create_time = Column(DateTime, server_default=func.now(), comment="签署时间")


class OrderStudent(Base):
    __tablename__ = "order_student"

    id = Column(Integer, primary_key=True, autoincrement=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False)


class OrderGuardian(Base):
    __tablename__ = "order_guardian"

    id = Column(Integer, primary_key=True, autoincrement=True)
    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)
    guardian_id = Column(Integer, ForeignKey("guardian.id"), nullable=False)


class Students(Base):
    __tablename__ = "students"

    id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(30), nullable=False, comment="姓名")
    gender = Column(Integer, comment="性别")
    height = Column(Integer, comment="身高cm")
    weight = Column(Numeric(5, 2), comment="体重kg")
    cloth = Column(String(30), comment="衣服尺码")
    birthday = Column(DateTime, comment="生日")
    grade = Column(String(30), comment="年级")
    classes = Column(String(30), comment="班级")
    minzu = Column(String(30), comment="民族")
    mobile = Column(String(128), comment="手机号(AES加密)")
    id_type = Column(Integer, comment="证件类型")
    id_card = Column(String(256), comment="身份证号(AES加密)")
    health_status = Column(Integer, comment="健康状况")
    education = Column(String(30), comment="学校/教育")
    discount = Column(Integer, comment="折扣")
    allergy = Column(String(500), comment="过敏史")
    health_desc = Column(String(500), comment="健康情况说明")


class Guardian(Base):
    __tablename__ = "guardian"

    id = Column(Integer, primary_key=True, autoincrement=True)
    mobile = Column(String(128), comment="手机号(AES加密)")
    name = Column(String(30), comment="姓名")
    role = Column(Integer, comment="角色: 1-父亲 2-母亲 3-其他")
    id_type = Column(Integer, comment="证件类型")
    id_card = Column(String(256), comment="身份证号(AES加密)")
