from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.deps import require_roles
from app.models.user import UserRole
from app.models.information import Information
from app.schemas.common import Result
from app.schemas.content import InformationCreate, InformationInfo, InformationUpdate

router = APIRouter(dependencies=[Depends(require_roles(UserRole.SUPER_ADMIN.value, UserRole.ADMIN.value))])


@router.get("", response_model=Result)
def get_information(
    page: int = Query(1, ge=1), size: int = Query(10, ge=1, le=100), db: Session = Depends(get_db)
):
    total = db.query(Information).count()
    items = db.query(Information).order_by(Information.create_time.desc()).offset((page - 1) * size).limit(size).all()
    return Result.success("请求成功", {"items": items, "total": total})


@router.get("/getCertainInformation", response_model=Result)
def get_certain_information(id: int = Query(...), db: Session = Depends(get_db)):
    info = db.query(Information).filter(Information.id == id).first()
    if not info:
        return Result.not_found()
    return Result.success("查询成功", info)


@router.post("", response_model=Result)
def create_information(body: InformationCreate, db: Session = Depends(get_db)):
    info = Information(**body.model_dump())
    db.add(info)
    db.commit()
    db.refresh(info)
    return Result.success("创建成功", info)


@router.put("/{info_id}", response_model=Result)
def update_information(info_id: int, body: InformationUpdate, db: Session = Depends(get_db)):
    info = db.query(Information).filter(Information.id == info_id).first()
    if not info:
        return Result.not_found()
    for key, val in body.model_dump(exclude_unset=True).items():
        setattr(info, key, val)
    db.commit()
    return Result.success("更新成功")


@router.delete("/{info_id}", response_model=Result)
def delete_information(info_id: int, db: Session = Depends(get_db)):
    info = db.query(Information).filter(Information.id == info_id).first()
    if not info:
        return Result.not_found()
    db.delete(info)
    db.commit()
    return Result.success("删除成功")
