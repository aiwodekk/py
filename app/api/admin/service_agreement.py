from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.deps import require_roles
from app.models.user import UserRole
from app.models.service_agreement import ServiceAgreement
from app.schemas.common import Result
from app.core.timeutil import to_local_iso

router = APIRouter(dependencies=[Depends(require_roles(UserRole.SUPER_ADMIN.value, UserRole.ADMIN.value))])


def _get_or_create(db: Session) -> ServiceAgreement:
    agg = db.query(ServiceAgreement).order_by(ServiceAgreement.id.asc()).first()
    if not agg:
        agg = ServiceAgreement(content="")
        db.add(agg)
        db.commit()
        db.refresh(agg)
    return agg


@router.get("", response_model=Result)
def get_service_agreement(db: Session = Depends(get_db)):
    agg = _get_or_create(db)
    return Result.success("请求成功", {
        "id": agg.id,
        "content": agg.content,
        "update_time": to_local_iso(agg.update_time),
    })


@router.put("", response_model=Result)
def update_service_agreement(body: dict, db: Session = Depends(get_db)):
    content = body.get("content")
    if content is None:
        return Result.error(400, "内容不能为空")
    agg = _get_or_create(db)
    agg.content = str(content)
    db.commit()
    db.refresh(agg)
    return Result.success("更新成功", {
        "id": agg.id,
        "content": agg.content,
        "update_time": to_local_iso(agg.update_time),
    })