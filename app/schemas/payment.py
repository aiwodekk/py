from pydantic import BaseModel
from typing import Optional


class SmsSendRequest(BaseModel):
    mobile: str


class SmsVerifyRequest(BaseModel):
    mobile: str
    code: str


class WxPrepayResponse(BaseModel):
    prepay_id: str
    nonce_str: str
    time_stamp: str
    sign: str
