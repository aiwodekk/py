from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from sqlalchemy import desc, or_
from app.core.database import get_db
from app.core.deps import get_current_user
from app.models.user import User
from app.models.course import Course, CourseRule, CoursePicture
from app.models.post import Post, PostPicture, PostLiker
from app.models.comment import Comment
from app.models.information import Information
from app.models.school import School
from app.models.cloth_size import ClothSize, ClothSizePicture
from app.models.pre_trip_notice import PreTripNotice
from app.models.service_agreement import ServiceAgreement
from app.schemas.common import Result
from app.core.timeutil import to_local_iso

router = APIRouter()


@router.get("/normal/users/{user_id}", response_model=Result)
def get_user_info(user_id: int, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        return Result.not_found()
    info = {
        "id": user.id,
        "username": user.username,
        "nick_name": user.nick_name,
        "avatar_url": user.avatar_url,
        "role": user.role,
    }
    return Result.success("查询成功", info)


@router.get("/normal/courses", response_model=Result)
def list_courses(
    topic: Optional[str] = Query(None),
    home_foreign: Optional[int] = Query(None),
    keyword: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
):
    q = db.query(Course)
    if topic:
        q = q.filter(Course.topic == topic)
    if home_foreign is not None:
        q = q.filter(Course.home_foreign == home_foreign)
    if keyword:
        pattern = f"%{keyword}%"
        q = q.filter(or_(
            Course.name.like(pattern),
            Course.schedule.like(pattern),
            Course.topic.like(pattern),
            Course.position.like(pattern),
            Course.introduction.like(pattern),
        ))
    total = q.count()
    courses = q.order_by(Course.weight.desc()).offset((page - 1) * size).limit(size).all()
    return Result.success("请求成功", {"items": courses, "total": total})


@router.get("/normal/courses/{course_id}", response_model=Result)
def get_course_detail(course_id: int, db: Session = Depends(get_db)):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        return Result.not_found()
    pictures = [p.url for p in db.query(CoursePicture).filter(CoursePicture.course_id == course_id).all()]
    rules = db.query(CourseRule).filter(CourseRule.course_id == course_id).all()
    return Result.success("查询成功", {
        "course": course,
        "pictures": pictures,
        "rules": rules,
    })


@router.get("/normal/courses/{course_id}/pictures", response_model=Result)
def get_course_pictures(course_id: int, db: Session = Depends(get_db)):
    pictures = db.query(CoursePicture).filter(CoursePicture.course_id == course_id).all()
    return Result.success("请求成功", [p.url for p in pictures])


@router.get("/normal/cloth-sizes", response_model=Result)
def list_cloth_sizes(db: Session = Depends(get_db)):
    sizes = db.query(ClothSize).order_by(ClothSize.sort_order, ClothSize.id).all()
    result = []
    for s in sizes:
        pictures = (
            db.query(ClothSizePicture)
            .filter(ClothSizePicture.cloth_size_id == s.id)
            .order_by(ClothSizePicture.sort_order, ClothSizePicture.id)
            .all()
        )
        result.append({
            "id": s.id,
            "name": s.name,
            "sort_order": s.sort_order,
            "pictures": [p.url for p in pictures],
        })
    return Result.success("请求成功", result)


@router.get("/normal/pre-trip-notice", response_model=Result)
def get_pre_trip_notice(db: Session = Depends(get_db)):
    notice = db.query(PreTripNotice).order_by(PreTripNotice.id.asc()).first()
    if not notice:
        return Result.success("请求成功", {"content": ""})
    return Result.success("请求成功", {
        "id": notice.id,
        "content": notice.content,
        "update_time": to_local_iso(notice.update_time),
    })


@router.get("/normal/service-agreement", response_model=Result)
def get_service_agreement(db: Session = Depends(get_db)):
    agg = db.query(ServiceAgreement).order_by(ServiceAgreement.id.asc()).first()
    if not agg:
        return Result.success("请求成功", {"content": ""})
    return Result.success("请求成功", {
        "id": agg.id,
        "content": agg.content,
        "update_time": to_local_iso(agg.update_time),
    })


@router.get("/normal/posts", response_model=Result)
def list_posts(
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    total = db.query(Post).count()
    posts = db.query(Post).order_by(desc(Post.create_time)).offset((page - 1) * size).limit(size).all()
    result = []
    for post in posts:
        pictures = [p.url for p in db.query(PostPicture).filter(PostPicture.post_id == post.id).all()]
        liked = db.query(PostLiker).filter(
            PostLiker.post_id == post.id, PostLiker.user_id == current_user.id
        ).first() is not None
        result.append({
            "id": post.id,
            "user_id": post.user_id,
            "content": post.content,
            "create_time": post.create_time,
            "like_count": post.like_count,
            "comment_count": post.comment_count,
            "pictures": pictures,
            "liked": liked,
        })
    return Result.success("请求成功", {"items": result, "total": total})


@router.get("/normal/posts/{post_id}", response_model=Result)
def get_post_detail(post_id: int, db: Session = Depends(get_db)):
    post = db.query(Post).filter(Post.id == post_id).first()
    if not post:
        return Result.not_found()
    pictures = [p.url for p in db.query(PostPicture).filter(PostPicture.post_id == post.id).all()]
    return Result.success("查询成功", {
        "id": post.id,
        "user_id": post.user_id,
        "content": post.content,
        "create_time": post.create_time,
        "like_count": post.like_count,
        "comment_count": post.comment_count,
        "pictures": pictures,
    })


@router.get("/normal/posts/{post_id}/comments", response_model=Result)
def get_post_comments(
    post_id: int,
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
):
    total = db.query(Comment).filter(Comment.post_id == post_id).count()
    comments = (
        db.query(Comment)
        .filter(Comment.post_id == post_id)
        .order_by(Comment.create_time.asc())
        .offset((page - 1) * size)
        .limit(size)
        .all()
    )
    return Result.success("请求成功", {"items": comments, "total": total})


@router.get("/normal/information", response_model=Result)
def list_information(
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
):
    total = db.query(Information).count()
    items = db.query(Information).order_by(desc(Information.publish_time)).offset((page - 1) * size).limit(size).all()
    return Result.success("请求成功", {"items": items, "total": total})


@router.get("/normal/schools", response_model=Result)
def list_schools(db: Session = Depends(get_db)):
    schools = db.query(School).all()
    return Result.success("请求成功", schools)


@router.post("/normal/posts", response_model=Result)
def create_post(body: dict, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    content = body.get("content", "")
    post = Post(user_id=current_user.id, content=content)
    db.add(post)
    db.commit()
    db.refresh(post)
    pictures = body.get("pictures", [])
    for url in pictures:
        db.add(PostPicture(post_id=post.id, url=url))
    db.commit()
    return Result.success("发布成功", {"id": post.id})


@router.post("/normal/posts/{post_id}/like", response_model=Result)
def toggle_like(post_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    post = db.query(Post).filter(Post.id == post_id).first()
    if not post:
        return Result.not_found()
    existing = db.query(PostLiker).filter(
        PostLiker.post_id == post_id, PostLiker.user_id == current_user.id
    ).first()
    if existing:
        db.delete(existing)
        post.like_count = max(0, post.like_count - 1)
        db.commit()
        return Result.success("取消点赞")
    db.add(PostLiker(post_id=post_id, user_id=current_user.id))
    post.like_count = (post.like_count or 0) + 1
    db.commit()
    return Result.success("点赞成功")


@router.post("/normal/posts/{post_id}/comments", response_model=Result)
def create_comment(
    post_id: int,
    body: dict,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    post = db.query(Post).filter(Post.id == post_id).first()
    if not post:
        return Result.not_found()
    content = body.get("content", "")
    parent_id = body.get("parent_id", 0)
    comment = Comment(post_id=post_id, user_id=current_user.id, content=content, parent_id=parent_id)
    db.add(comment)
    post.comment_count = (post.comment_count or 0) + 1
    db.commit()
    db.refresh(comment)
    return Result.success("评论成功", comment)
