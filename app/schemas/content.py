from pydantic import BaseModel, Field
from typing import Optional, List
from datetime import datetime


class PostCreate(BaseModel):
    content: str
    pictures: Optional[List[str]] = None


class PostInfo(BaseModel):
    id: int
    user_id: int
    content: str
    create_time: Optional[datetime] = None
    like_count: int = 0
    comment_count: int = 0
    pictures: List[str] = []
    liked: bool = False

    class Config:
        from_attributes = True


class CommentCreate(BaseModel):
    content: str
    parent_id: int = 0


class CommentInfo(BaseModel):
    id: int
    post_id: int
    user_id: int
    content: str
    parent_id: int = 0
    create_time: Optional[datetime] = None

    class Config:
        from_attributes = True


class SchoolCreate(BaseModel):
    name: str
    address: Optional[str] = None
    contact: Optional[str] = None
    mobile: Optional[str] = None


class SchoolUpdate(BaseModel):
    name: Optional[str] = None
    address: Optional[str] = None
    contact: Optional[str] = None
    mobile: Optional[str] = None


class SchoolInfo(BaseModel):
    id: int
    name: str
    address: Optional[str] = None
    contact: Optional[str] = None
    create_time: Optional[datetime] = None

    class Config:
        from_attributes = True


class InformationCreate(BaseModel):
    title: str
    content: str
    cover_url: Optional[str] = None


class InformationUpdate(BaseModel):
    title: Optional[str] = None
    content: Optional[str] = None
    cover_url: Optional[str] = None


class InformationInfo(BaseModel):
    id: int
    title: str
    content: str
    cover_url: Optional[str] = None
    create_time: Optional[datetime] = None
    publish_time: Optional[datetime] = None

    class Config:
        from_attributes = True
