import uuid
from datetime import datetime, timezone
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.config import get_settings
from app.models.user import User
from app.models.order import Orders, OrderStudent, OrderGuardian, Students, Guardian
from app.core.security import aes_encrypt
from app.models.course import CourseRule
from app.schemas.common import Result

router = APIRouter()
settings = get_settings()


STUDENT_FIELDS = (
    "name", "gender", "height", "cloth", "birthday", "grade", "classes",
    "minzu", "mobile", "id_type", "id_card", "health_status", "education", "discount", "allergy",
)
GUARDIAN_FIELDS = ("mobile", "name", "role", "id_type", "id_card")
SENSITIVE_FIELDS = ("mobile", "id_card")


def _pick(obj: dict, fields):
    return {k: v for k, v in obj.items() if k in fields and v is not None}


def _protect(data: dict) -> dict:
    for key in SENSITIVE_FIELDS:
        val = data.get(key)
        if isinstance(val, str) and val:
            data[key] = aes_encrypt(val)
    return data


def _save_students(db, order_id, students):
    for row in students:
        payload = _pick(row, STUDENT_FIELDS)
        if not payload.get("name"):
            continue
        payload = _protect(payload)
        student = Students(**payload)
        db.add(student)
        db.flush()
        db.add(OrderStudent(order_id=order_id, student_id=student.id))
    db.commit()


def _save_guardians(db, order_id, guardians):
    for row in guardians:
        payload = _pick(row, GUARDIAN_FIELDS)
        if not payload.get("mobile") and not payload.get("name"):
            continue
        payload = _protect(payload)
        guardian = Guardian(**payload)
        db.add(guardian)
        db.flush()
        db.add(OrderGuardian(order_id=order_id, guardian_id=guardian.id))
    db.commit()


@router.post("/prepay", response_model=Result)
def prepay(
    body: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    course_id = body.get("course_id")
    course_rule_id = body.get("course_rule_id")
    if not course_id or not course_rule_id:
        return Result.error(400, "参数缺失")
    rule = db.query(CourseRule).filter(CourseRule.id == course_rule_id).first()
    if rule and rule.registration_deadline:
        deadline = rule.registration_deadline
        if deadline.tzinfo is None:
            deadline = deadline.replace(tzinfo=timezone.utc)
        if datetime.now(timezone.utc) > deadline:
            return Result.error(400, "该班期已超过报名截止时间，无法报名")
    code = f"ORD{uuid.uuid4().hex[:16].upper()}"
    order = Orders(
        code=code,
        course_id=course_id,
        course_rule_id=course_rule_id,
        user_id=current_user.id,
        departure_time=body.get("departure_time"),
        original_price=body.get("original_price", 0),
        discount_price=body.get("discount_price", 0),
        num=body.get("num", 1),
        status=2,
        on_off=body.get("on_off", 0),
        personal_school=body.get("personal_school", 0),
    )
    db.add(order)
    db.commit()
    db.refresh(order)

    _save_students(db, order.id, body.get("students") or [])
    _save_guardians(db, order.id, body.get("guardians") or [])

    if settings.TEST_PAYMENT:
        return Result.success("预支付成功", {
            "prepay_id": "mock_prepay_id",
            "nonce_str": uuid.uuid4().hex,
            "time_stamp": str(int(datetime.now().timestamp())),
            "sign": "mock_sign",
            "order_code": code,
        })
    return Result.success("订单已创建", {"order_code": code})


@router.get("/wechat/prepay", response_model=Result)
def wechat_prepay(
    order_code: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    order = db.query(Orders).filter(Orders.code == order_code).first()
    if not order:
        return Result.error(404, "订单不存在")
    if order.user_id != current_user.id:
        return Result.error(403, "权限不足")
    if settings.TEST_PAYMENT:
        return Result.success("预支付成功", {
            "prepay_id": "mock_prepay_id",
            "nonce_str": uuid.uuid4().hex,
            "time_stamp": str(int(datetime.now().timestamp())),
            "sign": "mock_sign",
        })
    return Result.error(400, "支付功能未开启")


@router.post("/wechat/notify", response_model=Result)
def wechat_notify(body: dict, db: Session = Depends(get_db)):
    order_code = body.get("out_trade_no")
    if not order_code:
        return Result.error(400, "缺少订单号")
    order = db.query(Orders).filter(Orders.code == order_code).first()
    if not order:
        return Result.not_found()
    if order.status not in (1, 2):
        return Result.error(400, "订单状态不允许多次支付")
    order.status = 3
    order.pay_method = 1
    order.pay_time = datetime.now(timezone.utc)
    db.commit()
    return Result.success("处理成功")


@router.get("/update", response_model=Result)
def update_order_status(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role < 2:
        return Result.error(403, "权限不足")
    pending = db.query(Orders).filter(Orders.status == 2).all()
    for order in pending:
        if order.create_time:
            elapsed = (datetime.now(timezone.utc) - order.create_time.replace(tzinfo=timezone.utc)).total_seconds()
            if elapsed > 1800:
                order.status = 0
    db.commit()
    return Result.success("更新成功")


@router.get("/updateAll", response_model=Result)
def update_all_order_status(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role < 2:
        return Result.error(403, "权限不足")
    pending = db.query(Orders).filter(Orders.status == 2).all()
    for order in pending:
        if order.create_time:
            elapsed = (datetime.now(timezone.utc) - order.create_time.replace(tzinfo=timezone.utc)).total_seconds()
            if elapsed > 1800:
                order.status = 0
    db.commit()
    return Result.success("更新成功")


@router.get("/close", response_model=Result)
def close_order(
    code: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    order = db.query(Orders).filter(Orders.code == code).first()
    if not order:
        return Result.not_found()
    if order.user_id != current_user.id and current_user.role < 2:
        return Result.error(403, "权限不足")
    order.status = 0
    db.commit()
    return Result.success("关闭成功")


@router.post("/refund/request", response_model=Result)
def refund_request(
    body: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    order_code = body.get("code")
    reason = body.get("reason")
    if not order_code or not reason:
        return Result.error(400, "参数缺失")
    order = db.query(Orders).filter(Orders.code == order_code).first()
    if not order:
        return Result.not_found()
    if order.user_id != current_user.id:
        return Result.error(403, "权限不足")
    order.status = 4
    order.comment = reason
    order.refund_time = datetime.now(timezone.utc)
    db.commit()
    return Result.success("退款申请已提交")


@router.get("/refund/order", response_model=Result)
def get_refund_order(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    orders = db.query(Orders).filter(
        Orders.user_id == current_user.id,
        Orders.status == 4,
    ).all()
    return Result.success("查询成功", orders)


@router.post("/alipay/prepay", response_model=Result)
def alipay_prepay(body: dict):
    return Result.error(400, "支付宝支付暂未实现")


@router.post("/alipay/notify", response_model=None)
def alipay_notify(body: dict, db: Session = Depends(get_db)):
    try:
        out_trade_no = body.get("out_trade_no")
        trade_status = body.get("trade_status")
        if not out_trade_no:
            return "failure"
        order = db.query(Orders).filter(Orders.code == out_trade_no).first()
        if not order:
            return "failure"
        if order.status == 3:
            return "success"
        status_map = {
            "WAIT_BUYER_PAY": 2,
            "TRADE_CLOSED": 0,
            "TRADE_SUCCESS": 3,
            "TRADE_FINISHED": 3,
        }
        new_status = status_map.get(trade_status)
        if new_status is None:
            return "failure"
        order.status = new_status
        if new_status == 3:
            order.pay_method = 2
            order.pay_time = datetime.now(timezone.utc)
        db.commit()
        return "success"
    except Exception:
        return "failure"
