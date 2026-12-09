from datetime import datetime, timedelta, timezone
import random
import httpx
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from app.core.security import hash_password, verify_password, create_access_token, aes_encrypt
from app.core.config import get_settings
from app.models.user import User, UserRole, UserStatus, LoginMethod
from app.models.sms import SmsVerifyCode
from app.schemas.user import TokenResponse

settings = get_settings()


class AuthService:

    @staticmethod
    def login_by_pwd(db: Session, username: str, password: str) -> TokenResponse:
        user = db.query(User).filter(User.username == username).first()
        if not user or not user.password:
            raise ValueError("用户名或密码错误")
        if user.status == UserStatus.BANNED.value:
            raise ValueError("账号已被禁用")
        if not verify_password(password, user.password):
            raise ValueError("用户名或密码错误")
        user.last_login_time = datetime.now(timezone.utc)
        db.commit()
        token = create_access_token(user.id, user.role)
        return TokenResponse(access_token=token, user_id=user.id, role=user.role)

    @staticmethod
    def login_by_wx(db: Session, code: str) -> TokenResponse:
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
            raise ValueError(f"微信登录失败: {data.get('errmsg', '未知错误')}")
        openid = data["openid"]
        user = db.query(User).filter(User.openid == openid).first()
        if not user:
            try:
                user = User(
                    login_method=LoginMethod.WX.value,
                    openid=openid,
                    role=UserRole.USER.value,
                    status=UserStatus.NORMAL.value,
                    nick_name=f"wx_{openid[-8:]}",
                )
                db.add(user)
                db.commit()
                db.refresh(user)
            except IntegrityError:
                db.rollback()
                user = db.query(User).filter(User.openid == openid).first()
                if not user:
                    raise ValueError("微信登录失败，请重试")
        if user.status == UserStatus.BANNED.value:
            raise ValueError("账号已被禁用")
        user.last_login_time = datetime.now(timezone.utc)
        db.commit()
        token = create_access_token(user.id, user.role)
        return TokenResponse(access_token=token, user_id=user.id, role=user.role)

    @staticmethod
    def login_by_sms(db: Session, mobile: str, code: str) -> TokenResponse:
        encrypted_mobile = aes_encrypt(mobile)
        record = (
            db.query(SmsVerifyCode)
            .filter(
                SmsVerifyCode.mobile == encrypted_mobile,
                SmsVerifyCode.code == code,
                SmsVerifyCode.used == 0,
                SmsVerifyCode.expired_time > datetime.now(timezone.utc),
            )
            .first()
        )
        if not record:
            raise ValueError("验证码错误或已过期")
        record.used = 1
        user = db.query(User).filter(User.mobile == encrypted_mobile).first()
        if not user:
            user = User(
                login_method=LoginMethod.SMS.value,
                mobile=encrypted_mobile,
                role=UserRole.USER.value,
                status=UserStatus.NORMAL.value,
                nick_name=f"user_{mobile[-4:]}",
            )
            db.add(user)
            db.commit()
            db.refresh(user)
        if user.status == UserStatus.BANNED.value:
            raise ValueError("账号已被禁用")
        user.last_login_time = datetime.now(timezone.utc)
        db.commit()
        token = create_access_token(user.id, user.role)
        return TokenResponse(access_token=token, user_id=user.id, role=user.role)

    @staticmethod
    def register_by_pwd(db: Session, username: str, password: str, **kwargs) -> TokenResponse:
        existing = db.query(User).filter(User.username == username).first()
        if existing:
            raise ValueError("用户名已存在")
        user = User(
            login_method=LoginMethod.PWD.value,
            username=username,
            password=hash_password(password),
            role=UserRole.USER.value,
            status=UserStatus.NORMAL.value,
            nick_name=kwargs.get("nick_name") or username,
            avatar_url=kwargs.get("avatar_url"),
            personal_school=kwargs.get("personal_school", 0),
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        token = create_access_token(user.id, user.role)
        return TokenResponse(access_token=token, user_id=user.id, role=user.role)

    @staticmethod
    def register_by_wx(db: Session, code: str) -> TokenResponse:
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
            raise ValueError(f"微信注册失败: {data.get('errmsg', '未知错误')}")
        openid = data["openid"]
        existing = db.query(User).filter(User.openid == openid).first()
        if existing:
            raise ValueError("微信号已注册")
        user = User(
            login_method=LoginMethod.WX.value,
            openid=openid,
            role=UserRole.USER.value,
            status=UserStatus.NORMAL.value,
            nick_name=f"wx_{openid[-8:]}",
        )
        db.add(user)
        db.commit()
        db.refresh(user)
        token = create_access_token(user.id, user.role)
        return TokenResponse(access_token=token, user_id=user.id, role=user.role)

    @staticmethod
    def get_user_info(db: Session, user_id: int) -> User:
        user = db.query(User).filter(User.id == user_id).first()
        return user

    @staticmethod
    def send_sms_code(db: Session, mobile: str) -> str:
        encrypted_mobile = aes_encrypt(mobile)
        code = f"{random.randint(100000, 999999)}"
        expired = datetime.now(timezone.utc) + timedelta(seconds=settings.SMS_EXPIRED_SECONDS)
        record = SmsVerifyCode(
            mobile=encrypted_mobile,
            code=code,
            expired_time=expired,
        )
        db.add(record)
        db.commit()
        return code
