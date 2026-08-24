from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.deps import require_roles
from app.models.user import UserRole
from app.models.school import School
from app.schemas.common import Result
from app.schemas.content import SchoolCreate, SchoolUpdate

router = APIRouter(dependencies=[Depends(require_roles(UserRole.SUPER_ADMIN.value, UserRole.ADMIN.value))])


@router.get("", response_model=Result)
def get_schools(page: int = Query(1, ge=1), size: int = Query(10, ge=1, le=100), db: Session = Depends(get_db)):
    total = db.query(School).count()
    schools = db.query(School).offset((page - 1) * size).limit(size).all()
    return Result.success("请求成功", {"items": schools, "total": total})


@router.get("/getAllSchools", response_model=Result)
def get_all_schools(db: Session = Depends(get_db)):
    schools = db.query(School).all()
    return Result.success("请求成功", schools)


@router.get("/getSchool", response_model=Result)
def get_school_by_id(id: int = Query(None), schoolId: int = Query(None), db: Session = Depends(get_db)):
    sid = id or schoolId
    if not sid:
        return Result.denied()
    school = db.query(School).filter(School.id == sid).first()
    if not school:
        return Result.not_found()
    return Result.success("查找成功", school)


@router.get("/getSchoolBySchoolName", response_model=Result)
def get_school_by_name(schoolName: str = Query(...), db: Session = Depends(get_db)):
    school = db.query(School).filter(School.name.like(f"%{schoolName}%")).first()
    if not school:
        return Result.not_found()
    return Result.success("查找成功", school)


@router.post("", response_model=Result)
def create_school(body: SchoolCreate, db: Session = Depends(get_db)):
    school = School(**body.model_dump())
    db.add(school)
    db.commit()
    db.refresh(school)
    return Result.success("创建成功", school)


@router.put("/{school_id}", response_model=Result)
def update_school(school_id: int, body: SchoolUpdate, db: Session = Depends(get_db)):
    school = db.query(School).filter(School.id == school_id).first()
    if not school:
        return Result.not_found()
    for key, val in body.model_dump(exclude_unset=True).items():
        setattr(school, key, val)
    db.commit()
    return Result.success("更新成功")


@router.delete("/{school_id}", response_model=Result)
def delete_school(school_id: int, db: Session = Depends(get_db)):
    school = db.query(School).filter(School.id == school_id).first()
    if not school:
        return Result.not_found()
    db.delete(school)
    db.commit()
    return Result.success("删除成功")
