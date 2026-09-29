import uuid
import logging
from datetime import datetime, timezone
from decimal import Decimal
from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.config import get_settings
from app.models.user import User
from app.models.order import Orders, OrderStudent, OrderGuardian, Students, Guardian
from app.core.security import aes_encrypt
from app.core.timeutil import LOCAL_TZ, as_local
from app.models.course import Course, CourseRule
from app.schemas.common import Result
from app.services.payment.wechat_v3 import WeChatPayV3, _fen_to_yuan, _amounts_match
from app.services.order_signature import record_signature

logger = logging.getLogger(__name__)

router = APIRouter()
settings = get_settings()


STUDENT_FIELDS = (
    "name", "gender", "height", "weight", "cloth", "birthday", "grade", "classes",
    "minzu", "mobile", "id_type", "id_card", "health_status", "health_desc", "education", "discount", "allergy",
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
        deadline = as_local(rule.registration_deadline)
        if datetime.now(LOCAL_TZ) > deadline:
            return Result.error(400, "该行程已超过报名截止时间，无法报名")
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

    signature_url = body.get("signature_url")
    if signature_url:
        record_signature(db, order, str(signature_url))
        db.commit()

    _save_students(db, order.id, body.get("students") or [])
    _save_guardians(db, order.id, body.get("guardians") or [])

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
    if order.status not in (1, 2):
        return Result.error(400, "订单状态不允许发起支付，请重新下单")

    if settings.TEST_PAYMENT:
        return Result.success("预支付成功", {
            "appId": settings.WXPAY_APP_ID,
            "timeStamp": str(int(datetime.now().timestamp())),
            "nonceStr": uuid.uuid4().hex,
            "package": "prepay_id=mock_prepay_id",
            "signType": "RSA",
            "paySign": "mock_sign",
            "order_code": order_code,
        })

    if not current_user.openid:
        return Result.error(400, "缺少用户微信 openid，请先登录")

    course = db.query(Course).filter(Course.id == order.course_id).first()
    description = course.name if course else f"研学订单-{order.code}"

    try:
        pay = WeChatPayV3()
        prepay_id = pay.jsapi_prepay(
            out_trade_no=order.code,
            description=description,
            amount_yuan=order.discount_price,
            openid=current_user.openid,
        )
        payment = pay.build_request_payment(prepay_id)
        payment["order_code"] = order_code
        return Result.success("预支付成功", payment)
    except Exception as e:
        logger.exception("发起微信支付失败 order=%s", order.code)
        return Result.error(500, "发起微信支付失败")


@router.get("/update", response_model=Result)
def update_order_status(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role < 2:
        return Result.error(403, "权限不足")
    now = datetime.now(timezone.utc)
    for order in db.query(Orders).filter(Orders.status == 2).yield_per(100):
        if order.create_time:
            create_time = order.create_time
            if create_time.tzinfo is None:
                create_time = create_time.replace(tzinfo=timezone.utc)
            elapsed = (now - create_time).total_seconds()
            if elapsed > 1800:
                order.status = 0
    db.commit()
    return Result.success("更新成功")


@router.get("/updateAll", response_model=Result)
def update_all_order_status(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """将超过30分钟仍未支付的订单批量设为取消。与 /update 逻辑一致，保留以兼容管理端前端。"""
    if current_user.role < 2:
        return Result.error(403, "权限不足")
    now = datetime.now(timezone.utc)
    for order in db.query(Orders).filter(Orders.status == 2).yield_per(100):
        if order.create_time:
            create_time = order.create_time
            if create_time.tzinfo is None:
                create_time = create_time.replace(tzinfo=timezone.utc)
            elapsed = (now - create_time).total_seconds()
            if elapsed > 1800:
                order.status = 0
    db.commit()
    return Result.success("更新成功")


@router.get("/query", response_model=Result)
def query_order(
    order_code: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    order = db.query(Orders).filter(Orders.code == order_code).first()
    if not order:
        return Result.error(404, "订单不存在")
    if order.user_id != current_user.id:
        return Result.error(403, "权限不足")
    try:
        pay = WeChatPayV3()
        tx = pay.query_order(order_code)
        state = tx.get("trade_state")
        if state == "SUCCESS" and order.status != 3:
            total_fen = (tx.get("amount") or {}).get("total", 0)
            total_yuan = _fen_to_yuan(total_fen)
            if not _amounts_match(total_yuan, order.discount_price):
                return Result.error(400, "支付金额与订单金额不一致")
            order.status = 3
            order.pay_method = 1
            order.pay_time = datetime.now(timezone.utc)
            order.discount_price = total_yuan
            db.commit()
        return Result.success("查询成功", {"trade_state": state, "order_code": order_code, "status": order.status})
    except Exception as e:
        logger.exception("查询支付状态失败 order=%s", order_code)
        return Result.error(500, "查询支付状态失败")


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
    try:
        pay = WeChatPayV3()
        if order.status == 2 and not settings.TEST_PAYMENT:
            pay.close_order(code)
    except Exception:
        pass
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
    reason = body.get("reason") or "用户申请退款"
    if not order_code:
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


@router.post("/refund", response_model=Result)
def do_refund(
    body: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if current_user.role < 2:
        return Result.error(403, "权限不足")
    order_code = body.get("code")
    reason = body.get("reason", "已通过客服申请退款")
    order = db.query(Orders).filter(Orders.code == order_code).first()
    if not order:
        return Result.not_found()
    if order.pay_time is None:
        return Result.error(400, "该订单未支付，无法退款")
    refund_code = f"RF{uuid.uuid4().hex[:16].upper()}"
    try:
        pay = WeChatPayV3()
        refund = pay.refund(
            out_trade_no=order.code,
            out_refund_no=refund_code,
            total_yuan=order.discount_price,
            refund_yuan=order.discount_price,
            reason=reason,
        )
        order.status = 6
        order.comment = reason
        order.refund_time = datetime.now(timezone.utc)
        db.commit()
        return Result.success("退款已发起", {"refund_code": refund_code})
    except Exception as e:
        logger.exception("发起退款失败 order=%s", order.code)
        return Result.error(500, "退款失败")


@router.get("/refund/order", response_model=Result)
def get_refund_order(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    orders = db.query(Orders).filter(
        Orders.user_id == current_user.id,
        Orders.status.in_((4, 6)),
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


def _notify_json(code: str, message: str) -> JSONResponse:
    """微信支付回调要求返回 application/json 格式。"""
    return JSONResponse(content={"code": code, "message": message})


async def wechat_notify(request: Request, db: Session = Depends(get_db)):
    """微信支付回调处理（注册在 /api/pay/notify/wxpay，与 .env WXPAY_NOTIFY_URL 一致）。"""
    try:
        body = (await request.body()).decode("utf-8")
        headers = {k: v for k, v in request.headers.items()}
        pay = WeChatPayV3()
        transaction = pay.verify_and_decrypt(headers, body)
        order_code = transaction.get("out_trade_no")
        trade_state = transaction.get("trade_state")
        if not order_code:
            return _notify_json("FAIL", "缺少订单号")
        order = db.query(Orders).filter(Orders.code == order_code).first()
        if not order:
            return _notify_json("FAIL", "订单不存在")
        if trade_state == "SUCCESS":
            total_fen = (transaction.get("amount") or {}).get("total", 0)
            total_yuan = _fen_to_yuan(total_fen)
            if not _amounts_match(total_yuan, order.discount_price):
                logger.error("微信支付金额与订单金额不一致 order=%s paid=%s expected=%s",
                             order_code, total_yuan, order.discount_price)
                return _notify_json("FAIL", "金额不一致")
            if order.status not in (3,):
                order.status = 3
                order.pay_method = 1
                order.pay_time = datetime.now(timezone.utc)
                order.discount_price = total_yuan
            db.commit()
            return _notify_json("SUCCESS", "成功")
        return _notify_json("SUCCESS", "成功")
    except Exception:
        logger.exception("微信支付回调处理失败")
        return _notify_json("FAIL", "处理失败")
