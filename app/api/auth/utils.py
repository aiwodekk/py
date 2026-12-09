from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.deps import get_current_user
from app.core.security import decode_access_token, create_access_token
from app.models.user import User
from app.schemas.common import Result
from app.core.security import aes_encrypt
from app.services.auth.auth_service import AuthService

router = APIRouter()


@router.get("/userCheck", response_model=Result)
def user_check(
    username: str = None,
    mobile: str = None,
    openid: str = None,
    db: Session = Depends(get_db),
):
    if username:
        exists = db.query(User).filter(User.username == username).first()
        if exists:
            return Result.error(400, "鐢ㄦ埛鍚嶅凡娉ㄥ唽")
    elif openid:
        exists = db.query(User).filter(User.openid == openid).first()
        if exists:
            return Result.error(400, "寰俊鍙峰凡娉ㄥ唽")
    elif mobile:
        encrypted = aes_encrypt(mobile)
        exists = db.query(User).filter(User.mobile == encrypted).first()
        if exists:
            return Result.error(400, "鎵嬫満鍙峰凡娉ㄥ唽")
    return Result.success("鐢ㄦ埛灏氭湭娉ㄥ唽")


@router.get("/tokenCheck", response_model=Result)
def token_check(token: str = None, db: Session = Depends(get_db)):
    if not token:
        return Result.error(403, "token不存在")
    payload = decode_access_token(token)
    if payload is None:
        return Result.error(401, "token错误或已过期")
    sub = payload.get("sub")
    if sub is None:
        return Result.error(401, "token错误")
    user = db.query(User).filter(User.id == int(sub)).first()
    if not user or user.status == -1:
        return Result.error(401, "用户不存在或已禁用")
    return Result.success("token状态正常")


@router.post("/tokenUpdate", response_model=Result)
def token_update(body: dict, db: Session = Depends(get_db)):
    token = body.get("token")
    if not token:
        return Result.error(400, "token不存在")
    payload = decode_access_token(token)
    if payload is None:
        return Result.error(401, "token错误")
    sub = payload.get("sub")
    if sub is None:
        return Result.error(401, "令牌无效")
    user_id = int(sub)
    user = db.query(User).filter(User.id == user_id).first()
    if not user or user.status == -1:
        return Result.error(401, "用户不存在或已禁用")
    new_token = create_access_token(user_id, user.role)
    return Result.success("更新成功", {"access_token": new_token, "token_type": "bearer"})


@router.get("/smscode/{mobile}", response_model=Result)
def send_sms_code(mobile: str, db: Session = Depends(get_db)):
    try:
        AuthService.send_sms_code(db, mobile)
        return Result.success("验证码发送成功")
    except Exception as e:
        return Result.error(500, f"请求失败: {str(e)}")
