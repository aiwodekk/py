from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.deps import require_roles
from app.models.user import UserRole
from app.models.pre_trip_notice import PreTripNotice
from app.schemas.common import Result

router = APIRouter(dependencies=[Depends(require_roles(UserRole.SUPER_ADMIN.value, UserRole.ADMIN.value))])


def _get_or_create(db: Session) -> PreTripNotice:
    notice = db.query(PreTripNotice).order_by(PreTripNotice.id.asc()).first()
    if not notice:
        notice = PreTripNotice(content="")
        db.add(notice)
        db.commit()
        db.refresh(notice)
    return notice


@router.get("", response_model=Result)
def get_pre_trip_notice(db: Session = Depends(get_db)):
    notice = _get_or_create(db)
    return Result.success("请求成功", {
        "id": notice.id,
        "content": notice.content,
        "update_time": notice.update_time.isoformat() if notice.update_time else None,
    })


@router.put("", response_model=Result)
def update_pre_trip_notice(body: dict, db: Session = Depends(get_db)):
    content = body.get("content")
    if content is None:
        return Result.error(400, "内容不能为空")
    notice = _get_or_create(db)
    notice.content = str(content)
    db.commit()
    db.refresh(notice)
    return Result.success("更新成功", {
        "id": notice.id,
        "content": notice.content,
        "update_time": notice.update_time.isoformat() if notice.update_time else None,
    })