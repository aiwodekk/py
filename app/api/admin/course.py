from typing import Optional, List
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.deps import get_current_user, require_roles
from app.models.user import User, UserRole
from app.models.course import Course, CourseRule, CoursePicture, CourseRulePicture, CourseUser
from app.schemas.common import Result, _serialize
from app.schemas.course import CourseCreate, CourseRuleCreate, CourseRuleUpdate

router = APIRouter(dependencies=[Depends(require_roles(UserRole.SUPER_ADMIN.value, UserRole.ADMIN.value))])


# ===== Named routes (MUST be before /{course_id}) =====

@router.get("/pictures", response_model=Result)
def get_course_pictures_by_query(id: int = Query(...), db: Session = Depends(get_db)):
    pictures = db.query(CoursePicture).filter(CoursePicture.course_id == id).all()
    return Result.success("请求成功", [p.url for p in pictures])


@router.get("/users", response_model=Result)
def get_course_users(id: int = Query(...), db: Session = Depends(get_db)):
    records = db.query(CourseUser).filter(CourseUser.course_id == id).all()
    return Result.success("请求成功", records)


@router.get("/getCourseRulesOfCourse", response_model=Result)
def get_course_rules_of_course(courseId: int = Query(...), db: Session = Depends(get_db)):
    rules = db.query(CourseRule).filter(CourseRule.course_id == courseId).all()
    return Result.success("请求成功", rules)


@router.get("/getCertainCourseRule", response_model=Result)
def get_certain_course_rule(id: int = Query(...), db: Session = Depends(get_db)):
    rule = db.query(CourseRule).filter(CourseRule.id == id).first()
    if not rule:
        return Result.not_found()
    return Result.success("获取成功", rule)


@router.get("/getCourseRuleByCourseIdAndDeparture", response_model=Result)
def get_course_rule_by_departure(
    courseId: int = Query(...),
    departureLocation: str = Query(...),
    db: Session = Depends(get_db),
):
    rules = db.query(CourseRule).filter(
        CourseRule.course_id == courseId,
        CourseRule.departure_location == departureLocation,
    ).all()
    return Result.success("请求成功", rules)


@router.get("/getCourseRuleByCourseIdAndDepartureLocationAndDepartureTime", response_model=Result)
def get_course_rule_by_departure_and_time(
    courseId: int = Query(...),
    departureLocation: str = Query(...),
    departureTime: str = Query(...),
    db: Session = Depends(get_db),
):
    from datetime import datetime
    try:
        dt = datetime.fromisoformat(departureTime.replace("Z", "+00:00"))
    except (ValueError, AttributeError):
        dt = departureTime
    rules = db.query(CourseRule).filter(
        CourseRule.course_id == courseId,
        CourseRule.departure_location == departureLocation,
        CourseRule.departure_time == dt,
    ).all()
    return Result.success("请求成功", rules)


@router.get("/courseRulePictures", response_model=Result)
def get_course_rule_pictures(courseRuleId: int = Query(...), db: Session = Depends(get_db)):
    pictures = db.query(CourseRulePicture).filter(CourseRulePicture.course_rule_id == courseRuleId).all()
    return Result.success("请求成功", [p.url for p in pictures])


@router.post("/actions/update", response_model=Result)
def update_course_action(body: dict, db: Session = Depends(get_db)):
    course_id = body.get("id")
    if not course_id:
        return Result.error(400, "缺少课程id")
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        return Result.not_found()
    field_map = {
        "name": "name", "topic": "topic", "student": "student",
        "durationDay": "duration_day", "duration_day": "duration_day",
        "durationNight": "duration_night", "duration_night": "duration_night",
        "position": "position", "weight": "weight",
        "introduction": "introduction", "feature": "feature",
        "service": "service", "schedule": "schedule",
        "homeForeign": "home_foreign", "home_foreign": "home_foreign",
    }
    for key, val in body.items():
        if key in field_map and key != "id":
            setattr(course, field_map[key], val)
    db.commit()
    return Result.success("更新成功")


@router.post("/addRules", response_model=Result)
def add_rules(body: List[dict], db: Session = Depends(get_db)):
    created = []
    for rule_data in body:
        rule = CourseRule(
            course_id=rule_data.get("course_id"),
            departure_location=rule_data.get("departure_location"),
            departure_time=rule_data.get("departure_time"),
            price=rule_data.get("price", rule_data.get("individual_price", 0)),
            original_price=rule_data.get("original_price", rule_data.get("group_price", 0)),
            registration_deadline=rule_data.get("registration_deadline", rule_data.get("registrationDeadline")),
            start_time=rule_data.get("start_time", rule_data.get("startTime")),
            end_time=rule_data.get("end_time", rule_data.get("endTime")),
        )
        db.add(rule)
        db.flush()
        created.append(rule.id)
    db.commit()
    return Result.success("添加成功", created)


@router.delete("/deletePictureOfCourse", response_model=Result)
def delete_pictures_of_course(id: int, body: dict, db: Session = Depends(get_db)):
    urls = body.get("pictures", [])
    if urls:
        db.query(CoursePicture).filter(
            CoursePicture.course_id == id,
            CoursePicture.url.in_(urls),
        ).delete(synchronize_session=False)
    else:
        db.query(CoursePicture).filter(CoursePicture.course_id == id).delete()
    db.commit()
    return Result.success("删除成功")


@router.delete("/deleteCertainCourseRule", response_model=Result)
def delete_certain_course_rule(id: int = Query(...), db: Session = Depends(get_db)):
    rule = db.query(CourseRule).filter(CourseRule.id == id).first()
    if not rule:
        return Result.not_found()
    db.query(CourseRulePicture).filter(CourseRulePicture.course_rule_id == id).delete()
    db.delete(rule)
    db.commit()
    return Result.success("删除成功")


@router.delete("/deleteRuleOfOneCourse", response_model=Result)
def delete_rule_of_one_course(courseId: int = Query(...), db: Session = Depends(get_db)):
    rule_ids = [r.id for r in db.query(CourseRule.id).filter(CourseRule.course_id == courseId).all()]
    if rule_ids:
        db.query(CourseRulePicture).filter(CourseRulePicture.course_rule_id.in_(rule_ids)).delete(synchronize_session=False)
        db.query(CourseRule).filter(CourseRule.id.in_(rule_ids)).delete(synchronize_session=False)
    db.commit()
    return Result.success("删除成功")


def _rule_field(data: dict, *names):
    for n in names:
        if n in data:
            return data[n]
    return None


@router.delete("/deleteCourseRuleByCourseIdAndDeparture", response_model=Result)
def delete_course_rule_by_departure(body: List[dict], db: Session = Depends(get_db)):
    for rule_data in body:
        course_id = _rule_field(rule_data, "course_id", "courseId")
        departure_location = _rule_field(rule_data, "departure_location", "departureLocation")
        if not course_id or not departure_location:
            continue
        rules = db.query(CourseRule).filter(
            CourseRule.course_id == course_id,
            CourseRule.departure_location == departure_location,
        ).all()
        for rule in rules:
            db.query(CourseRulePicture).filter(CourseRulePicture.course_rule_id == rule.id).delete()
            db.delete(rule)
    db.commit()
    return Result.success("删除成功")


@router.delete("/deleteCourseRuleByCourseIdAndDepartureLocationAndDepartureTime", response_model=Result)
def delete_course_rule_by_departure_and_time(body: List[dict], db: Session = Depends(get_db)):
    from datetime import datetime

    def parse_dt(val):
        if val is None:
            return None
        if isinstance(val, datetime):
            return val
        try:
            return datetime.fromisoformat(str(val).replace("Z", "+00:00"))
        except (ValueError, AttributeError):
            return val

    for rule_data in body:
        course_id = _rule_field(rule_data, "course_id", "courseId")
        departure_location = _rule_field(rule_data, "departure_location", "departureLocation")
        departure_time = parse_dt(_rule_field(rule_data, "departure_time", "departureTime"))
        if not course_id or not departure_location or departure_time is None:
            continue
        rules = db.query(CourseRule).filter(
            CourseRule.course_id == course_id,
            CourseRule.departure_location == departure_location,
            CourseRule.departure_time == departure_time,
        ).all()
        for rule in rules:
            db.query(CourseRulePicture).filter(CourseRulePicture.course_rule_id == rule.id).delete()
            db.delete(rule)
    db.commit()
    return Result.success("删除成功")


@router.delete("/deletePictureOfCourseRule", response_model=Result)
def delete_picture_of_course_rule(courseRuleId: int, body: dict, db: Session = Depends(get_db)):
    urls = body.get("pictures", [])
    if urls:
        db.query(CourseRulePicture).filter(
            CourseRulePicture.course_rule_id == courseRuleId,
            CourseRulePicture.url.in_(urls),
        ).delete(synchronize_session=False)
    db.commit()
    return Result.success("删除成功")


# ===== CRUD routes =====

def _course_pictures(db: Session, course_id: int) -> List[str]:
    return [p.url for p in db.query(CoursePicture).filter(CoursePicture.course_id == course_id).all()]


def _serialize_course(db: Session, course) -> dict:
    d = _serialize(course)
    d["pictures"] = _course_pictures(db, course.id)
    return d


@router.get("", response_model=Result)
def get_courses(
    name: Optional[str] = Query(None),
    topic: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
):
    q = db.query(Course)
    if name:
        q = q.filter(Course.name.like(f"%{name}%"))
    if topic:
        q = q.filter(Course.topic.like(f"%{topic}%"))
    total = q.count()
    courses = q.order_by(Course.weight.desc()).offset((page - 1) * size).limit(size).all()
    items = [_serialize_course(db, c) for c in courses]
    return Result.success("请求成功", {"items": items, "total": total})


@router.get("/{course_id}", response_model=Result)
def get_course(course_id: int, db: Session = Depends(get_db)):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        return Result.not_found()
    return Result.success("请求成功", _serialize_course(db, course))


@router.get("/{course_id}/pictures", response_model=Result)
def get_course_pictures(course_id: int, db: Session = Depends(get_db)):
    pictures = db.query(CoursePicture).filter(CoursePicture.course_id == course_id).all()
    return Result.success("请求成功", [p.url for p in pictures])


@router.post("", response_model=Result)
def create_course(body: dict, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    limits = {"name": 100, "topic": 30, "student": 30, "position": 20}
    for field, limit in limits.items():
        value = body.get(field)
        if isinstance(value, str) and len(value) > limit:
            return Result.error(400, f"{field} 长度不能超过 {limit} 个字符，当前 {len(value)} 个")
    course = Course(
        name=body.get("name"),
        topic=body.get("topic"),
        student=body.get("student"),
        duration_day=body.get("duration_day", body.get("durationDay", 0)),
        duration_night=body.get("duration_night", body.get("durationNight", 0)),
        position=body.get("position"),
        weight=body.get("weight", 0),
        introduction=body.get("introduction"),
        feature=body.get("feature"),
        service=body.get("service"),
        schedule=body.get("schedule"),
        home_foreign=body.get("home_foreign", body.get("homeForeign", 0)),
        creator=current_user.id,
    )
    db.add(course)
    db.commit()
    db.refresh(course)
    return Result.success("创建成功", course)


@router.put("/{course_id}", response_model=Result)
def update_course(course_id: int, body: CourseCreate, db: Session = Depends(get_db)):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        return Result.not_found()
    for key, val in body.model_dump(exclude_unset=True, exclude={"id", "creator"}).items():
        setattr(course, key, val)
    db.commit()
    return Result.success("更新成功")


@router.delete("/{course_id}", response_model=Result)
def delete_course(course_id: int, db: Session = Depends(get_db)):
    course = db.query(Course).filter(Course.id == course_id).first()
    if not course:
        return Result.not_found()
    rule_ids = [r.id for r in db.query(CourseRule.id).filter(CourseRule.course_id == course_id).all()]
    if rule_ids:
        db.query(CourseRulePicture).filter(CourseRulePicture.course_rule_id.in_(rule_ids)).delete(synchronize_session=False)
        db.query(CourseRule).filter(CourseRule.id.in_(rule_ids)).delete(synchronize_session=False)
    db.query(CoursePicture).filter(CoursePicture.course_id == course_id).delete()
    db.query(CourseUser).filter(CourseUser.course_id == course_id).delete()
    db.delete(course)
    db.commit()
    return Result.success("删除成功")


@router.post("/{course_id}/pictures", response_model=Result)
def add_pictures(course_id: int, body: dict, db: Session = Depends(get_db)):
    urls = body.get("urls", [])
    for url in urls:
        db.add(CoursePicture(course_id=course_id, url=url))
    db.commit()
    return Result.success("添加成功")


@router.delete("/{course_id}/pictures", response_model=Result)
def delete_pictures(course_id: int, body: dict, db: Session = Depends(get_db)):
    urls = body.get("urls", [])
    if urls:
        db.query(CoursePicture).filter(
            CoursePicture.course_id == course_id,
            CoursePicture.url.in_(urls),
        ).delete(synchronize_session=False)
    else:
        db.query(CoursePicture).filter(CoursePicture.course_id == course_id).delete()
    db.commit()
    return Result.success("删除成功")


# ===== Course Rules (parameterized) =====

@router.get("/{course_id}/rules", response_model=Result)
def get_course_rules(course_id: int, db: Session = Depends(get_db)):
    rules = db.query(CourseRule).filter(CourseRule.course_id == course_id).all()
    return Result.success("请求成功", rules)


@router.post("/{course_id}/rules", response_model=Result)
def add_course_rules(course_id: int, body: List[CourseRuleCreate], db: Session = Depends(get_db)):
    for rule_data in body:
        data = rule_data.model_dump()
        data["course_id"] = course_id
        rule = CourseRule(**data)
        db.add(rule)
    db.commit()
    return Result.success("添加成功")


@router.post("/{course_id}/updateCourseRule", response_model=Result)
def update_course_rule_at_course(course_id: int, body: CourseRuleUpdate, db: Session = Depends(get_db)):
    data = body.model_dump(exclude_unset=True, exclude={"course_id"})
    q = db.query(CourseRule).filter(CourseRule.course_id == course_id)
    if body.departure_location is not None:
        q = q.filter(CourseRule.departure_location == body.departure_location)
    if body.departure_time is not None:
        q = q.filter(CourseRule.departure_time == body.departure_time)
    rule = q.first()
    if not rule:
        return Result.not_found()
    for key, val in data.items():
        setattr(rule, key, val)
    db.commit()
    return Result.success("更新成功")


@router.put("/rules/{rule_id}", response_model=Result)
def update_course_rule(rule_id: int, body: CourseRuleUpdate, db: Session = Depends(get_db)):
    rule = db.query(CourseRule).filter(CourseRule.id == rule_id).first()
    if not rule:
        return Result.not_found()
    for key, val in body.model_dump(exclude_unset=True, exclude={"course_id"}).items():
        setattr(rule, key, val)
    db.commit()
    return Result.success("更新成功")


@router.delete("/rules/{rule_id}", response_model=Result)
def delete_course_rule(rule_id: int, db: Session = Depends(get_db)):
    rule = db.query(CourseRule).filter(CourseRule.id == rule_id).first()
    if not rule:
        return Result.not_found()
    db.query(CourseRulePicture).filter(CourseRulePicture.course_rule_id == rule_id).delete()
    db.delete(rule)
    db.commit()
    return Result.success("删除成功")


@router.post("/{courseRuleId}/courseRulePictures", response_model=Result)
def add_course_rule_pictures(courseRuleId: int, body: dict, db: Session = Depends(get_db)):
    urls = body.get("pictures", [])
    for url in urls:
        db.add(CourseRulePicture(course_rule_id=courseRuleId, url=url))
    db.commit()
    return Result.success("添加成功")
