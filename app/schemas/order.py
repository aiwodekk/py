from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime, date


class OrderCreate(BaseModel):
    course_id: int
    course_rule_id: int
    user_id: int
    departure_time: date
    original_price: float
    discount_price: float
    num: int = 1
    on_off: int = 0
    course_picture: Optional[str] = None
    personal_school: int = 0


class StudentCreate(BaseModel):
    name: str
    gender: Optional[int] = None
    height: Optional[int] = None
    weight: Optional[float] = None
    cloth: Optional[str] = None
    birthday: Optional[date] = None
    grade: Optional[str] = None
    classes: Optional[str] = None
    minzu: Optional[str] = None
    mobile: Optional[str] = None
    id_type: Optional[int] = None
    id_card: Optional[str] = None
    health_status: Optional[int] = None
    health_desc: Optional[str] = None
    education: Optional[str] = None
    discount: Optional[int] = None
    allergy: Optional[str] = None


class GuardianCreate(BaseModel):
    mobile: Optional[str] = None
    name: Optional[str] = None
    role: Optional[int] = None
    id_type: Optional[int] = None
    id_card: Optional[str] = None


class OrderInfo(BaseModel):
    id: int
    code: str
    course_id: int
    course_rule_id: int
    user_id: int
    departure_time: datetime
    original_price: float
    discount_price: float
    num: int
    status: int
    pay_method: Optional[int] = None
    create_time: Optional[datetime] = None
    pay_time: Optional[datetime] = None
    on_off: int
    course_picture: Optional[str] = None
    personal_school: int

    class Config:
        from_attributes = True
