from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.deps import require_roles
from app.models.user import User, UserRole
from app.models.post import Post, PostPicture, PostLiker
from app.models.comment import Comment
from app.schemas.common import Result
from app.core.timeutil import to_local_iso

router = APIRouter(dependencies=[Depends(require_roles(UserRole.SUPER_ADMIN.value, UserRole.ADMIN.value))])


@router.get("", response_model=Result)
def get_posts(page: int = Query(1, ge=1), size: int = Query(10, ge=1, le=100), db: Session = Depends(get_db)):
    total = db.query(Post).count()
    posts = db.query(Post).order_by(Post.create_time.desc()).offset((page - 1) * size).limit(size).all()
    return Result.success("请求成功", {"items": posts, "total": total})


@router.get("/postComments", response_model=Result)
def get_post_comments_by_query(postId: int = Query(...), db: Session = Depends(get_db)):
    comments = db.query(Comment).filter(Comment.post_id == postId).order_by(Comment.create_time.asc()).all()
    result = []
    for c in comments:
        user = db.query(User).filter(User.id == c.user_id).first()
        result.append({
            "id": c.id, "post_id": c.post_id, "user_id": c.user_id,
            "content": c.content, "parent_id": c.parent_id,
            "create_time": to_local_iso(c.create_time),
            "username": user.username if user else None,
            "nickname": user.nick_name if user else None,
            "avatar": user.avatar_url if user else None,
        })
    return Result.success("请求成功", result)


@router.get("/postLikers", response_model=Result)
def get_post_likers_by_query(postId: int = Query(...), db: Session = Depends(get_db)):
    likers = db.query(PostLiker).filter(PostLiker.post_id == postId).all()
    return Result.success("请求成功", likers)


@router.get("/postPictures", response_model=Result)
def get_post_pictures_by_query(postId: int = Query(...), db: Session = Depends(get_db)):
    pictures = db.query(PostPicture).filter(PostPicture.post_id == postId).all()
    return Result.success("请求成功", [p.url for p in pictures])


@router.get("/{post_id}", response_model=Result)
def get_post(post_id: int, db: Session = Depends(get_db)):
    post = db.query(Post).filter(Post.id == post_id).first()
    if not post:
        return Result.not_found()
    pictures = [p.url for p in db.query(PostPicture).filter(PostPicture.post_id == post_id).all()]
    data = {c.name: getattr(post, c.name) for c in Post.__table__.columns}
    if data.get("create_time"):
        data["create_time"] = to_local_iso(data["create_time"])
    data["pictures"] = pictures
    return Result.success("请求成功", data)


@router.get("/{post_id}/comments", response_model=Result)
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
    result = []
    for c in comments:
        user = db.query(User).filter(User.id == c.user_id).first()
        result.append({
            "id": c.id,
            "post_id": c.post_id,
            "user_id": c.user_id,
            "content": c.content,
            "parent_id": c.parent_id,
            "create_time": c.create_time,
            "username": user.username if user else None,
            "nickname": user.nick_name if user else None,
            "avatar": user.avatar_url if user else None,
        })
    return Result.success("请求成功", {"items": result, "total": total})


@router.get("/{post_id}/liker", response_model=Result)
def get_post_likers(post_id: int, db: Session = Depends(get_db)):
    post = db.query(Post).filter(Post.id == post_id).first()
    if not post:
        return Result.not_found()
    likers = db.query(PostLiker).filter(PostLiker.post_id == post_id).all()
    return Result.success("请求成功", likers)


@router.post("", response_model=Result)
def create_post(body: dict, db: Session = Depends(get_db)):
    utterer_id = body.get("user_id") or body.get("utterer_id")
    if not utterer_id:
        return Result.error(400, "参数缺失")
    user = db.query(User).filter(User.id == utterer_id).first()
    if not user:
        return Result.error(400, "用户不存在")
    post = Post(
        user_id=utterer_id,
        content=body.get("content", body.get("post_text", "")),
    )
    db.add(post)
    db.commit()
    db.refresh(post)
    pictures = body.get("pictures", [])
    for url in pictures:
        db.add(PostPicture(post_id=post.id, url=url))
    db.commit()
    return Result.success("添加成功", post)


@router.post("/actions/update", response_model=Result)
def update_post(body: dict, db: Session = Depends(get_db)):
    post_id = body.get("id")
    if not post_id:
        return Result.error(400, "参数缺失")
    post = db.query(Post).filter(Post.id == post_id).first()
    if not post:
        return Result.not_found()
    if "content" in body:
        post.content = body["content"]
    if "like_count" in body:
        post.like_count = body["like_count"]
    if "comment_count" in body:
        post.comment_count = body["comment_count"]
    db.commit()
    return Result.success("修改成功", post)


@router.delete("/{post_id}", response_model=Result)
def delete_post(post_id: int, db: Session = Depends(get_db)):
    post = db.query(Post).filter(Post.id == post_id).first()
    if not post:
        return Result.not_found()
    db.query(PostPicture).filter(PostPicture.post_id == post_id).delete()
    db.query(PostLiker).filter(PostLiker.post_id == post_id).delete()
    db.query(Comment).filter(Comment.post_id == post_id).delete()
    db.delete(post)
    db.commit()
    return Result.success("删除成功")


@router.delete("/{post_id}/{comment_id}", response_model=Result)
def delete_comment(post_id: int, comment_id: int, db: Session = Depends(get_db)):
    comment = db.query(Comment).filter(Comment.id == comment_id, Comment.post_id == post_id).first()
    if not comment:
        return Result.not_found()
    db.delete(comment)
    post = db.query(Post).filter(Post.id == post_id).first()
    if post:
        post.comment_count = max(0, (post.comment_count or 0) - 1)
    db.commit()
    return Result.success("删除成功")
