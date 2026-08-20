from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.schemas.common import Result
from app.schemas.user import UserLoginByPwd, UserLoginByWx, UserLoginBySms
from app.services.auth.auth_service import AuthService

router = APIRouter()


@router.post("/pwd", response_model=Result)
def pwd_login(body: UserLoginByPwd, db: Session = Depends(get_db)):
    try:
        token = AuthService.login_by_pwd(db, body.username, body.password)
        return Result.success("登录成功", token.model_dump())
    except ValueError as e:
        return Result.error(400, str(e))


@router.post("/wx", response_model=Result)
def wx_login(body: UserLoginByWx, db: Session = Depends(get_db)):
    try:
        token = AuthService.login_by_wx(db, body.code)
        return Result.success("登录成功", token.model_dump())
    except ValueError as e:
        return Result.error(400, str(e))


@router.post("/sms", response_model=Result)
def sms_login(body: UserLoginBySms, db: Session = Depends(get_db)):
    try:
        token = AuthService.login_by_sms(db, body.mobile, body.code)
        return Result.success("登录成功", token.model_dump())
    except ValueError as e:
        return Result.error(400, str(e))
