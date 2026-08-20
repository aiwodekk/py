from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.course import Course, CoursePicture
from app.models.post import Post, PostPicture
from app.schemas.common import Result

router = APIRouter()


@router.get("/getDiscountPrice", response_model=Result)
def get_discount_price(
    courseId: int,
    studentsNum: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    from app.models.course import CourseRule
    course = db.query(Course).filter(Course.id == courseId).first()
    if not course:
        return Result.error(404, "课程不存在")
    rule = db.query(CourseRule).filter(CourseRule.course_id == courseId).first()
    if not rule:
        return Result.error(404, "课程规则不存在")
    return Result.success("请求成功", rule.price * studentsNum)


@router.get("/commentedCourse", response_model=Result)
def get_commented_course(
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
):
    total = db.query(Course).count()
    courses = db.query(Course).order_by(Course.weight.desc()).offset((page - 1) * size).limit(size).all()
    return Result.success("请求成功", {"items": courses, "total": total})


@router.get("/forum", response_model=Result)
def get_forum(
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
):
    total = db.query(Post).count()
    posts = db.query(Post).order_by(desc(Post.create_time)).offset((page - 1) * size).limit(size).all()
    result = []
    for post in posts:
        pictures = [p.url for p in db.query(PostPicture).filter(PostPicture.post_id == post.id).all()]
        result.append({
            "id": post.id,
            "user_id": post.user_id,
            "content": post.content,
            "create_time": post.create_time,
            "like_count": post.like_count,
            "comment_count": post.comment_count,
            "pictures": pictures,
        })
    return Result.success("请求成功", {"items": result, "total": total})


@router.get("/courseCarousel", response_model=Result)
def get_carousel(db: Session = Depends(get_db)):
    courses = db.query(Course).order_by(Course.weight.desc()).limit(5).all()
    result = []
    for course in courses:
        pic = db.query(CoursePicture).filter(CoursePicture.course_id == course.id).first()
        result.append({
            "course_id": course.id,
            "name": course.name,
            "picture": pic.url if pic else None,
        })
    return Result.success("请求成功", result)
