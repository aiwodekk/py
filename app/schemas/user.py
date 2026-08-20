from pydantic import BaseModel, Field
from typing import Optional
from datetime import date, datetime


class UserCreate(BaseModel):
    login_method: int = Field(..., description="登录方式: 1-微信 2-短信 3-密码")
    openid: Optional[str] = None
    mobile: Optional[str] = None
    username: Optional[str] = None
    password: Optional[str] = None
    nick_name: Optional[str] = None
    avatar_url: Optional[str] = None
    personal_school: Optional[int] = 0


class UserLoginByPwd(BaseModel):
    username: str
    password: str


class UserLoginByWx(BaseModel):
    code: str


class UserLoginBySms(BaseModel):
    mobile: str
    code: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: int
    role: int


class UserInfo(BaseModel):
    id: int
    username: Optional[str] = None
    nick_name: Optional[str] = None
    avatar_url: Optional[str] = None
    role: int
    personal_school: Optional[int] = None
    login_method: Optional[int] = None

    class Config:
        from_attributes = True


class UserUpdate(BaseModel):
    nick_name: Optional[str] = None
    avatar_url: Optional[str] = None
    mobile: Optional[str] = None
