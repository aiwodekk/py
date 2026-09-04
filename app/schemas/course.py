from pydantic import BaseModel, Field, AliasChoices
from typing import Optional, List
from datetime import datetime


class CourseCreate(BaseModel):
    id: Optional[int] = None
    name: str = Field(..., max_length=40)
    topic: str = Field(..., max_length=30)
    student: str = Field(..., max_length=30)
    duration_day: int = Field(..., ge=0)
    duration_night: int = Field(..., ge=0)
    position: str = Field(..., max_length=20)
    weight: int = Field(default=0, ge=0)
    introduction: str = Field(..., max_length=60000)
    feature: str = Field(..., max_length=60000)
    service: Optional[str] = None
    schedule: Optional[str] = None
    home_foreign: int = Field(default=0)
    creator: Optional[int] = None


class CourseInfo(BaseModel):
    id: int
    name: str
    topic: str
    student: str
    duration_day: int
    duration_night: int
    position: str
    weight: int
    introduction: str
    feature: str
    service: Optional[str] = None
    schedule: Optional[str] = None
    home_foreign: int
    create_time: Optional[datetime] = None

    class Config:
        from_attributes = True


class CourseRuleCreate(BaseModel):
    course_id: int
    departure_location: str
    departure_time: datetime
    price: float = Field(default=0, ge=0)
    original_price: float = Field(default=0, ge=0)
    registration_deadline: Optional[datetime] = Field(
        default=None, validation_alias=AliasChoices("registration_deadline", "registrationDeadline")
    )
    start_time: Optional[datetime] = Field(
        default=None, validation_alias=AliasChoices("start_time", "startTime")
    )
    end_time: Optional[datetime] = Field(
        default=None, validation_alias=AliasChoices("end_time", "endTime")
    )


class CourseRuleUpdate(BaseModel):
    course_id: Optional[int] = None
    departure_location: Optional[str] = None
    departure_time: Optional[datetime] = None
    price: Optional[float] = Field(default=None, ge=0)
    original_price: Optional[float] = Field(default=None, ge=0)
    registration_deadline: Optional[datetime] = Field(
        default=None, validation_alias=AliasChoices("registration_deadline", "registrationDeadline")
    )
    start_time: Optional[datetime] = Field(
        default=None, validation_alias=AliasChoices("start_time", "startTime")
    )
    end_time: Optional[datetime] = Field(
        default=None, validation_alias=AliasChoices("end_time", "endTime")
    )


class CourseRuleInfo(BaseModel):
    id: int
    course_id: int
    departure_location: str
    departure_time: datetime
    price: float
    original_price: float
    registration_deadline: Optional[datetime] = None
    start_time: Optional[datetime] = None
    end_time: Optional[datetime] = None

    class Config:
        from_attributes = True


class CoursePictureAdd(BaseModel):
    urls: List[str]
