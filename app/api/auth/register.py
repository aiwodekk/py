from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.schemas.common import Result
from app.schemas.user import UserCreate
from app.services.auth.auth_service import AuthService

router = APIRouter()


@router.post("/pwd", response_model=Result)
def register_by_pwd(body: UserCreate, db: Session = Depends(get_db)):
    try:
        if not body.username or not body.password:
            return Result.error(400, "用户名和密码不能为空")
        token = AuthService.register_by_pwd(
            db,
            username=body.username,
            password=body.password,
            nick_name=body.nick_name,
            avatar_url=body.avatar_url,
            personal_school=body.personal_school,
        )
        return Result.success("注册成功", token.model_dump())
    except ValueError as e:
        return Result.error(400, str(e))


@router.post("/wx", response_model=Result)
def register_by_wx(body: dict, db: Session = Depends(get_db)):
    try:
        code = body.get("code")
        if not code:
            return Result.error(400, "code不能为空")
        token = AuthService.register_by_wx(db, code)
        return Result.success("注册成功", token.model_dump())
    except ValueError as e:
        return Result.error(400, str(e))


@router.post("/sms", response_model=Result)
def send_sms_code(body: dict, db: Session = Depends(get_db)):
    mobile = body.get("mobile")
    if not mobile:
        return Result.error(400, "手机号不能为空")
    code = AuthService.send_sms_code(db, mobile)
    return Result.success("验证码发送成功")
