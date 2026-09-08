from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import text

from app.core.database import get_db
from app.core.deps import require_roles
from app.models.user import UserRole
from app.models.cloth_size import ClothSize, ClothSizePicture
from app.schemas.common import Result
from app.core.timeutil import to_local_iso

router = APIRouter(dependencies=[Depends(require_roles(UserRole.SUPER_ADMIN.value, UserRole.ADMIN.value))])


def _serialize_size_with_pictures(db: Session, size: ClothSize) -> dict:
    pics = (
        db.query(ClothSizePicture)
        .filter(ClothSizePicture.cloth_size_id == size.id)
        .order_by(ClothSizePicture.sort_order, ClothSizePicture.id)
        .all()
    )
    return {
        "id": size.id,
        "name": size.name,
        "sort_order": size.sort_order,
        "create_time": to_local_iso(size.create_time),
        "pictures": [{"id": p.id, "url": p.url, "sort_order": p.sort_order} for p in pics],
    }


@router.get("", response_model=Result)
def list_cloth_sizes(db: Session = Depends(get_db)):
    sizes = db.query(ClothSize).order_by(ClothSize.sort_order, ClothSize.id).all()
    return Result.success("请求成功", [_serialize_size_with_pictures(db, s) for s in sizes])


@router.post("", response_model=Result)
def create_cloth_size(body: dict, db: Session = Depends(get_db)):
    name = (body.get("name") or "").strip()
    if not name:
        return Result.error(400, "尺码名称不能为空")
    if db.query(ClothSize).filter(ClothSize.name == name).first():
        return Result.error(400, "该尺码已存在")
    sort_order = int(body.get("sort_order") or 0)
    size = ClothSize(name=name, sort_order=sort_order)
    db.add(size)
    db.commit()
    db.refresh(size)
    return Result.success("新增成功", _serialize_size_with_pictures(db, size))


@router.put("/{size_id}", response_model=Result)
def update_cloth_size(size_id: int, body: dict, db: Session = Depends(get_db)):
    size = db.query(ClothSize).filter(ClothSize.id == size_id).first()
    if not size:
        return Result.not_found("尺码不存在")
    if "name" in body and body.get("name") is not None:
        name = str(body.get("name")).strip()
        if not name:
            return Result.error(400, "尺码名称不能为空")
        dup = db.query(ClothSize).filter(ClothSize.name == name, ClothSize.id != size_id).first()
        if dup:
            return Result.error(400, "该尺码已存在")
        size.name = name
    if body.get("sort_order") is not None:
        size.sort_order = int(body.get("sort_order"))
    db.commit()
    db.refresh(size)
    return Result.success("更新成功", _serialize_size_with_pictures(db, size))


@router.delete("/{size_id}", response_model=Result)
def delete_cloth_size(size_id: int, db: Session = Depends(get_db)):
    size = db.query(ClothSize).filter(ClothSize.id == size_id).first()
    if not size:
        return Result.not_found("尺码不存在")
    db.query(ClothSizePicture).filter(ClothSizePicture.cloth_size_id == size_id).delete()
    db.delete(size)
    db.commit()
    return Result.success("删除成功")


@router.post("/pictures", response_model=Result)
def create_cloth_size_pictures(size_id: int = Query(...), body: dict = {}, db: Session = Depends(get_db)):
    size = db.query(ClothSize).filter(ClothSize.id == size_id).first()
    if not size:
        return Result.not_found("尺码不存在")
    urls = body.get("urls") or []
    if not urls:
        return Result.error(400, "图片列表不能为空")
    for url in urls:
        db.add(ClothSizePicture(cloth_size_id=size_id, url=str(url)))
    db.commit()
    return Result.success("添加成功", _serialize_size_with_pictures(db, size))


@router.delete("/pictures/{picture_id}", response_model=Result)
def delete_cloth_size_picture(picture_id: int, db: Session = Depends(get_db)):
    pic = db.query(ClothSizePicture).filter(ClothSizePicture.id == picture_id).first()
    if not pic:
        return Result.not_found("图片不存在")
    size_id = pic.cloth_size_id
    db.delete(pic)
    db.commit()
    size = db.query(ClothSize).filter(ClothSize.id == size_id).first()
    return Result.success("删除成功", _serialize_size_with_pictures(db, size) if size else None)
