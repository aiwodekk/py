import random
import string
import httpx
from fastapi import APIRouter, Depends, Query, Body
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.deps import require_roles, get_current_user
from app.core.config import get_settings
from app.core.security import hash_password, aes_encrypt
from app.models.user import User, UserRole
from app.models.course import CourseUser
from app.schemas.common import Result
from app.schemas.user import UserUpdate

settings = get_settings()
router = APIRouter(dependencies=[Depends(require_roles(UserRole.SUPER_ADMIN.value, UserRole.ADMIN.value))])


def _random_username(length=10):
    return "".join(random.choices(string.ascii_lowercase + string.digits, k=length))


@router.get("", response_model=Result)
def get_users(page: int = Query(1, ge=1), size: int = Query(10, ge=1, le=100), db: Session = Depends(get_db)):
    total = db.query(User).count()
    users = db.query(User).offset((page - 1) * size).limit(size).all()
    return Result.success("请求成功", {"items": users, "total": total})


@router.get("/byUsername", response_model=Result)
def get_user_by_username_query(username: str = Query(...), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == username).first()
    if not user:
        return Result.not_found()
    data = {c.name: getattr(user, c.name) for c in User.__table__.columns}
    data["password"] = None
    return Result.success("请求成功", data)


@router.get("/byUsername/{username}", response_model=Result)
def get_user_by_username_path(username: str, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == username).first()
    if not user:
        return Result.not_found()
    data = {c.name: getattr(user, c.name) for c in User.__table__.columns}
    data["password"] = None
    return Result.success("请求成功", data)


@router.get("/{user_id}", response_model=Result)
def get_user(user_id: int, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        return Result.not_found()
    data = {c.name: getattr(user, c.name) for c in User.__table__.columns}
    data["password"] = None
    return Result.success("请求成功", data)


@router.post("", response_model=Result)
def create_user(body: dict, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    role = body.get("role")
    if role is not None and role >= current_user.role:
        return Result.error(403, "权限不足")
    username = body.get("username") or _random_username()
    if db.query(User).filter(User.username == username).first():
        return Result.error(400, "用户名已存在")
    user = User(
        login_method=body.get("login_method", 3),
        username=username,
        password=hash_password(body["password"]) if body.get("password") else None,
        mobile=aes_encrypt(body["mobile"]) if body.get("mobile") else None,
        role=role or UserRole.USER.value,
        status=body.get("status", 0),
        nick_name=body.get("nick_name"),
        avatar_url=body.get("avatar_url"),
        personal_school=body.get("personal_school", 0),
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return Result.success("添加成功", user)


@router.post("/actions/changeRole", response_model=Result)
def change_role(body: dict, current_user: User = Depends(require_roles(UserRole.SUPER_ADMIN.value)), db: Session = Depends(get_db)):
    user_id = body.get("id")
    new_role = body.get("role")
    if not user_id or not new_role:
        return Result.error(400, "参数缺失")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        return Result.not_found()
    if new_role >= current_user.role:
        return Result.error(403, "权限不足")
    user.role = new_role
    db.commit()
    return Result.success("修改成功")


@router.put("/{user_id}", response_model=Result)
def update_user(user_id: int, body: UserUpdate, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        return Result.not_found()
    for key, val in body.model_dump(exclude_unset=True).items():
        setattr(user, key, val)
    db.commit()
    return Result.success("更新成功")


@router.put("/{user_id}/status", response_model=Result)
def update_user_status(user_id: int, body: dict, db: Session = Depends(get_db)):
    status = body.get("status")
    if status not in (-1, 0, 1):
        return Result.error(400, "无效的状态值")
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        return Result.not_found()
    user.status = status
    db.commit()
    return Result.success("更新成功")


@router.delete("/{user_id}", response_model=Result)
def delete_user(user_id: int, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        return Result.not_found()
    db.query(CourseUser).filter(CourseUser.user_id == user_id).delete()
    db.delete(user)
    db.commit()
    return Result.success("删除成功")


@router.delete("", response_model=Result)
def delete_user_by_id_or_username(
    id: int = Query(None),
    username: str = Query(None),
    db: Session = Depends(get_db),
):
    if not id and not username:
        return Result.error(400, "参数缺失")
    if id:
        user = db.query(User).filter(User.id == id).first()
    else:
        user = db.query(User).filter(User.username == username).first()
    if not user:
        return Result.not_found()
    db.query(CourseUser).filter(CourseUser.user_id == user.id).delete()
    db.delete(user)
    db.commit()
    return Result.success("删除成功")


@router.post("/getPhoneNumber", response_model=Result)
def get_phone_number(body: dict):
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
