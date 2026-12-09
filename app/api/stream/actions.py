from fastapi import APIRouter, Depends
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
import httpx
from datetime import datetime, timezone
from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.security import hash_password, verify_password, aes_encrypt
from app.core.timeutil import LOCAL_TZ, as_local
from app.models.user import User
from app.models.course import Course, CourseRule, CourseUser, CoursePicture
from app.models.order import Orders, OrderStudent, Students, Guardian, OrderGuardian, OrderSignature
from app.models.post import Post, PostPicture, PostLiker
from app.schemas.common import Result
from app.services.order_signature import record_signature

router = APIRouter()


@router.get("/info/user", response_model=Result)
def get_my_user(current_user: User = Depends(get_current_user)):
    return Result.success("查询成功", {
        "id": current_user.id,
        "username": current_user.username,
        "nick_name": current_user.nick_name,
        "avatar_url": current_user.avatar_url,
        "role": current_user.role,
        "login_method": current_user.login_method,
        "personal_school": current_user.personal_school,
    })


@router.get("/info/order", response_model=Result)
def get_my_orders(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    orders = db.query(Orders).filter(Orders.user_id == current_user.id).order_by(Orders.create_time.desc()).all()
    result = []
    for order in orders:
        pic = db.query(CoursePicture).filter(CoursePicture.course_id == order.course_id).first()
        item = {
            "id": order.id,
            "code": order.code,
            "course_id": order.course_id,
            "course_rule_id": order.course_rule_id,
            "departure_time": order.departure_time,
            "original_price": order.original_price,
            "discount_price": order.discount_price,
            "num": order.num,
            "status": order.status,
            "pay_method": order.pay_method,
            "create_time": order.create_time,
            "pay_time": order.pay_time,
            "on_off": order.on_off,
            "course_picture": pic.url if pic else None,
            "personal_school": order.personal_school,
            "signature_url": order.signature_url,
        }
        result.append(item)
    return Result.success("查询成功", result)


@router.get("/info/order/{code}", response_model=Result)
def get_my_order(
    code: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    order = db.query(Orders).filter(Orders.code == code).first()
    if not order:
        return Result.error(404, "订单不存在")
    if order.user_id != current_user.id:
        return Result.error(403, "权限不足")
    students = (
        db.query(Students)
        .join(OrderStudent, OrderStudent.student_id == Students.id)
        .filter(OrderStudent.order_id == order.id)
        .all()
    )
    guardians = (
        db.query(Guardian)
        .join(OrderGuardian, OrderGuardian.guardian_id == Guardian.id)
        .filter(OrderGuardian.order_id == order.id)
        .all()
    )
    return Result.success("查询成功", {
        "order": order,
        "students": students,
        "guardians": guardians,
    })


@router.post("/info/order/{code}/signature", response_model=Result)
def save_order_signature(
    code: str,
    body: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    order = db.query(Orders).filter(Orders.code == code).first()
    if not order:
        return Result.error(404, "订单不存在")
    if order.user_id != current_user.id:
        return Result.error(403, "权限不足")
    signature_url = body.get("signature_url")
    if not signature_url:
        return Result.error(400, "签名不能为空")
    record_signature(db, order, str(signature_url))
    db.commit()
    return Result.success("签署成功", {"code": order.code, "signature_url": order.signature_url})


@router.get("/info/order/{code}/signatures", response_model=Result)
def get_order_signatures(
    code: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    order = db.query(Orders).filter(Orders.code == code).first()
    if not order:
        return Result.error(404, "订单不存在")
    if order.user_id != current_user.id:
        return Result.error(403, "权限不足")
    rows = (
        db.query(OrderSignature)
        .filter(OrderSignature.order_id == order.id)
        .order_by(OrderSignature.version.desc())
        .all()
    )
    return Result.success("查询成功", rows)


@router.get("/info/course", response_model=Result)
def get_my_courses(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    course_users = db.query(CourseUser).filter(CourseUser.user_id == current_user.id).all()
    result = []
    now = datetime.now(LOCAL_TZ)
    for cu in course_users:
        course = db.query(Course).filter(Course.id == cu.course_id).first()
        if not course:
            continue
        first_rule = db.query(CourseRule).filter(CourseRule.course_id == cu.course_id).first()

        start_dt = as_local(first_rule.start_time) if first_rule else None
        end_dt = as_local(first_rule.end_time) if first_rule else None
        if not start_dt:
            start_dt = as_local(first_rule.departure_time) if first_rule else None

        if start_dt and now < start_dt:
            status = 1
        elif end_dt and now > end_dt:
            status = 2
        elif start_dt:
            status = 3
        elif first_rule and first_rule.departure_time:
            dep_dt = as_local(first_rule.departure_time)
            status = 1 if now < dep_dt else 2
        else:
            status = 0
        result.append({
            "courseId": cu.course_id,
            "name": course.name,
            "topic": course.topic,
            "departureTime": first_rule.departure_time if first_rule else None,
            "startTime": first_rule.start_time if first_rule else None,
            "endTime": first_rule.end_time if first_rule else None,
            "status": status,
        })
    return Result.success("查询成功", result)


@router.get("/info/post", response_model=Result)
def get_my_posts(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    posts = db.query(Post).filter(Post.user_id == current_user.id).order_by(Post.create_time.desc()).all()
    return Result.success("查询成功", posts)


@router.get("/info/getLikeCourse", response_model=Result)
def get_my_like_courses(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user_courses = db.query(CourseUser).filter(CourseUser.user_id == current_user.id).all()
    courses = []
    for uc in user_courses:
        c = db.query(Course).filter(Course.id == uc.course_id).first()
        if c:
            courses.append(c)
    return Result.success("查询成功", courses)


@router.get("/info/isLikeCourse", response_model=Result)
def is_like_course(
    courseId: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    exists = db.query(CourseUser).filter(
        CourseUser.user_id == current_user.id, CourseUser.course_id == courseId
    ).first()
    return Result.success("已收藏" if exists else "未收藏", bool(exists))


@router.get("/likeCourse", response_model=Result)
def like_course(
    courseId: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    exists = db.query(CourseUser).filter(
        CourseUser.user_id == current_user.id, CourseUser.course_id == courseId
    ).first()
    if exists:
        return Result.success("已收藏")
    db.add(CourseUser(course_id=courseId, user_id=current_user.id))
    db.commit()
    return Result.success("收藏成功")


@router.get("/dislikeCourse", response_model=Result)
def dislike_course(
    courseId: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    exists = db.query(CourseUser).filter(
        CourseUser.user_id == current_user.id, CourseUser.course_id == courseId
    ).first()
    if exists:
        db.delete(exists)
        db.commit()
    return Result.success("取消收藏")


@router.post("/actions/updatePwd", response_model=Result)
def update_password(
    body: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    old_pwd = body.get("oldPwd")
    new_pwd = body.get("newPwd")
    if not old_pwd or not new_pwd:
        return Result.error(400, "参数缺失")
    if not current_user.password or not verify_password(old_pwd, current_user.password):
        return Result.error(400, "原密码错误")
    current_user.password = hash_password(new_pwd)
    db.commit()
    return Result.success("更新成功")


@router.post("/actions/addPwd", response_model=Result)
def add_password(
    body: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    new_pwd = body.get("newPwd")
    if not new_pwd:
        return Result.error(400, "密码不能为空")
    current_user.password = hash_password(new_pwd)
    current_user.login_method = 3
    db.commit()
    return Result.success("设置成功")


@router.post("/actions/updateInfo", response_model=Result)
def update_info(
    body: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    nick_name = body.get("nickName")
    avatar_url = body.get("avatarUrl")
    personal_school = body.get("personalSchool")
    if personal_school is None:
        personal_school = body.get("personal_school")
    if nick_name is not None:
        current_user.nick_name = nick_name
    if avatar_url is not None:
        current_user.avatar_url = avatar_url
    if personal_school is not None:
        try:
            personal_school = int(personal_school)
        except (TypeError, ValueError):
            return Result.error(400, "????")
        if personal_school not in (0, 1):
            return Result.error(400, "????")
        current_user.personal_school = personal_school
    db.commit()
    return Result.success("????")


@router.post("/actions/updateMobile", response_model=Result)
def update_mobile(
    body: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return Result.error(400, "请通过微信手机号授权绑定")


@router.post("/actions/getOrdersByMobile", response_model=Result)
def get_orders_by_mobile(
    body: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    mobile = body.get("mobile")
    if not mobile:
        return Result.error(400, "手机号不能为空")
    encrypted = aes_encrypt(mobile)
    student_rows = db.query(Students).filter(Students.mobile == encrypted).all()
    student_ids = [s.id for s in student_rows]
    if not student_ids:
        return Result.success("查询成功", [])
    order_ids = [os.order_id for os in db.query(OrderStudent).filter(OrderStudent.student_id.in_(student_ids)).all()]
    orders = db.query(Orders).filter(Orders.id.in_(order_ids)).all()
    return Result.success("查询成功", orders)


@router.get("/actions/deleteMe", response_model=Result)
def delete_me(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    current_user.status = -1
    db.commit()
    return Result.success("已注销")


@router.get("/actions/service/customer", response_model=Result)
def customer_service(msg: str = ""):
    return Result.success("您的请求已收到，感谢您的反馈")


@router.post("/actions/course/changeStatus", response_model=Result)
def change_course_status(
    body: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    status = body.get("status")
    courseId = body.get("courseId")
    if status is None or courseId is None:
        return Result.error(400, "参数缺失")
    course_user = db.query(CourseUser).filter(
        CourseUser.user_id == current_user.id, CourseUser.course_id == courseId
    ).first()
    if not course_user:
        return Result.error(400, "用户未参加该课程")
    course_user.status = status
    db.commit()
    return Result.success("更新成功")


@router.post("/actions/updateWx", response_model=Result)
def update_wechat(
    body: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    from app.core.config import get_settings
    settings = get_settings()
    code = body.get("code")
    if not code:
        return Result.error(400, "参数缺失")
    try:
        url = "https://api.weixin.qq.com/sns/jscode2session"
        params = {
            "appid": settings.WX_APPID,
            "secret": settings.WX_APP_SECRET,
            "js_code": code,
            "grant_type": "authorization_code",
        }
        resp = httpx.get(url, params=params, timeout=10)
        data = resp.json()
        if "openid" not in data:
            return Result.error(400, "微信登录失败")
        openid = data["openid"]
        if current_user.openid == openid:
            return Result.success("更新微信成功")
        exists = db.query(User).filter(User.openid == openid, User.id != current_user.id).first()
        if exists:
            return Result.error(400, "该微信已绑定其他账号，请联系客服处理")
        login_method = current_user.login_method
        if login_method == 1:
            login_method = 3
        elif login_method == 2:
            login_method = 5
        else:
            login_method = 7
        try:
            current_user.login_method = login_method
            current_user.openid = openid
            db.commit()
        except IntegrityError:
            db.rollback()
            return Result.error(400, "该微信已绑定其他账号，请联系客服处理")
        return Result.success("更新微信成功")
    except Exception as e:
        return Result.error(500, f"更新失败: {str(e)}")


@router.post("/actions/updateUserMobile", response_model=Result)
def update_user_mobile(
    body: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return Result.error(400, "请通过微信手机号授权绑定")


def _fetch_wechat_phone_number(code: str) -> str:
    from app.core.config import get_settings
    settings = get_settings()
    token_url = (
        f"https://api.weixin.qq.com/cgi-bin/token"
        f"?grant_type=client_credential&appid={settings.WX_APPID}&secret={settings.WX_APP_SECRET}"
    )
    token_resp = httpx.get(token_url, timeout=10)
    token_data = token_resp.json()
    access_token = token_data.get("access_token")
    if not access_token:
        raise ValueError(token_data.get("errmsg") or "??access_token??")
    phone_url = f"https://api.weixin.qq.com/wxa/business/getuserphonenumber?access_token={access_token}"
    phone_resp = httpx.post(phone_url, json={"code": code}, timeout=10)
    phone_data = phone_resp.json()
    if phone_data.get("errcode") not in (0, None):
        raise ValueError(phone_data.get("errmsg") or "???????")
    phone_info = phone_data.get("phone_info") or {}
    phone = phone_info.get("phoneNumber") or phone_info.get("purePhoneNumber")
    if not phone:
        raise ValueError("未获取到手机号")
    return str(phone)


@router.post("/actions/bindWxPhone", response_model=Result)
def bind_wx_phone(
    body: dict,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    code = body.get("code")
    if not code:
        return Result.error(400, "参数缺失")
    try:
        phone = _fetch_wechat_phone_number(str(code))
    except Exception as e:
        return Result.error(400, f"获取手机号失败: {str(e)}")

    encrypted = aes_encrypt(phone)
    if current_user.mobile == encrypted:
        return Result.success("绑定成功", {"mobile": phone})

    existing = db.query(User).filter(User.mobile == encrypted, User.id != current_user.id).first()
    if existing:
        return Result.error(400, "该手机号已绑定其他账号，请联系客服处理")

    try:
        current_user.mobile = encrypted
        db.commit()
        db.refresh(current_user)
    except IntegrityError:
        db.rollback()
        return Result.error(400, "该手机号已绑定其他账号，请联系客服处理")

    return Result.success("绑定成功", {"mobile": phone})


@router.post("/actions/getPhoneNumber", response_model=Result)
def get_phone_number(
    body: dict,
    current_user: User = Depends(get_current_user),
):
    from app.core.config import get_settings
    settings = get_settings()
    code = body.get("code")
    if not code:
        return Result.error(400, "参数缺失")
    try:
        token_url = (
            f"https://api.weixin.qq.com/cgi-bin/token"
            f"?grant_type=client_credential&appid={settings.WX_APPID}&secret={settings.WX_APP_SECRET}"
        )
        token_resp = httpx.get(token_url, timeout=10)
        token_data = token_resp.json()
        if "access_token" not in token_data:
            return Result.error(400, "获取access_token失败")
        phone_url = f"https://api.weixin.qq.com/wxa/business/getuserphonenumber?access_token={token_data['access_token']}"
        phone_resp = httpx.post(phone_url, json={"code": code}, timeout=10)
        return Result.success("查询成功", phone_resp.json())
    except Exception as e:
        return Result.error(500, f"请求失败: {str(e)}")
