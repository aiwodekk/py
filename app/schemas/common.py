from pydantic import BaseModel, Field
from typing import Optional, Any
from datetime import datetime
from app.core.timeutil import to_local_iso, as_stored_iso, LOCAL_NAIVE_TABLES


def _serialize(obj):
    if isinstance(obj, datetime):
        return to_local_iso(obj)
    if isinstance(obj, list):
        return [_serialize(item) for item in obj]
    if isinstance(obj, dict):
        return {k: _serialize(v) for k, v in obj.items()}
    if hasattr(obj, "__tablename__"):
        naive = obj.__tablename__ in LOCAL_NAIVE_TABLES
        d = {}
        for c in obj.__table__.columns:
            val = getattr(obj, c.name)
            d[c.name] = as_stored_iso(val) if naive else to_local_iso(val)
        return d
    return obj


class Result(BaseModel):
    code: int
    message: str
    data: Optional[Any] = None

    @classmethod
    def success(cls, message: str = "请求成功", data: Any = None):
        return cls(code=200, message=message, data=_serialize(data))

    @classmethod
    def error(cls, code: int = 400, message: str = "请求失败", data: Any = None):
        return cls(code=code, message=message, data=data)

    @classmethod
    def not_found(cls, message: str = "数据不存在"):
        return cls(code=404, message=message)

    @classmethod
    def denied(cls, message: str = "参数缺失"):
        return cls(code=403, message=message)


class PageQuery(BaseModel):
    page: int = Field(default=1, ge=1)
    size: int = Field(default=10, ge=1, le=100)
