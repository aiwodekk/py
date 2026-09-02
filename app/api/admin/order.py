import io
import os
import uuid
from pathlib import Path
from datetime import datetime, timezone
from typing import Optional
from fastapi import APIRouter, Depends, Query, Response
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.deps import require_roles, get_current_user
from app.core.config import get_settings
from app.core.security import aes_decrypt, aes_encrypt
from app.models.user import User, UserRole
from app.models.order import Orders, OrderStudent, OrderGuardian, Students, Guardian
from app.models.course import Course
from app.schemas.common import Result
from openpyxl import Workbook

settings = get_settings()

router = APIRouter(dependencies=[Depends(require_roles(UserRole.SUPER_ADMIN.value, UserRole.ADMIN.value))])


def _int(v):
    if v is None or v == "":
        return None
    try:
        return int(v)
    except (ValueError, TypeError):
        return None


ENCRYPTED_FIELDS = ("mobile", "id_card")

EXPORTABLE_TABLES = {
    "orders": Orders,
    "order_student": OrderStudent,
    "order_guardian": OrderGuardian,
    "students": Students,
    "guardian": Guardian,
}


def _safe_decrypt(value):
    if not value:
        return value
    try:
        return aes_decrypt(value)
    except Exception:
        return value


def _model_to_dict(obj):
    d = {c.name: getattr(obj, c.name) for c in obj.__table__.columns}
    for field in ENCRYPTED_FIELDS:
        if field in d:
            d[field] = _safe_decrypt(d[field])
    return d


def _encrypt_sensitive(body: dict) -> dict:
    for key in ENCRYPTED_FIELDS:
        val = body.get(key)
        if isinstance(val, str) and val:
            body[key] = aes_encrypt(val)
    return body


@router.get("", response_model=Result)
def get_orders(
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    status: str = Query(None),
    db: Session = Depends(get_db),
):
    q = db.query(Orders)
    if _int(status) is not None:
        q = q.filter(Orders.status == _int(status))
    total = q.count()
    orders = q.order_by(Orders.create_time.desc()).offset((page - 1) * size).limit(size).all()
    return Result.success("请求成功", {"items": orders, "total": total})


@router.get("/ordersNum", response_model=Result)
def get_orders_num(
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    status: str = Query(None),
    db: Session = Depends(get_db),
):
    q = db.query(Orders)
    if _int(status) is not None:
        q = q.filter(Orders.status == _int(status))
    total = q.count()
    return Result.success("请求成功", total)


@router.get("/multiConditions", response_model=Result)
def get_orders_multi_conditions(
    status: str = Query(None),
    on_off: str = Query(None),
    personal_school: str = Query(None),
    course_id: str = Query(None),
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
):
    q = db.query(Orders)
    if _int(status) is not None:
        q = q.filter(Orders.status == _int(status))
    if _int(on_off) is not None:
        q = q.filter(Orders.on_off == _int(on_off))
    if _int(personal_school) is not None:
        q = q.filter(Orders.personal_school == _int(personal_school))
    if _int(course_id) is not None:
        q = q.filter(Orders.course_id == _int(course_id))
    total = q.count()
    orders = q.order_by(Orders.create_time.desc()).offset((page - 1) * size).limit(size).all()
    return Result.success("请求成功", {"items": orders, "total": total})


@router.get("/{order_code}/students", response_model=Result)
def get_order_students(order_code: str, db: Session = Depends(get_db)):
    order = db.query(Orders).filter(Orders.code == order_code).first()
    if not order:
        return Result.not_found()
    rows = (
        db.query(Students)
        .join(OrderStudent, OrderStudent.student_id == Students.id)
        .filter(OrderStudent.order_id == order.id)
        .all()
    )
    return Result.success("请求成功", [_model_to_dict(s) for s in rows])


@router.get("/{order_code}/guardians", response_model=Result)
def get_order_guardians(order_code: str, db: Session = Depends(get_db)):
    order = db.query(Orders).filter(Orders.code == order_code).first()
    if not order:
        return Result.not_found()
    rows = (
        db.query(Guardian)
        .join(OrderGuardian, OrderGuardian.guardian_id == Guardian.id)
        .filter(OrderGuardian.order_id == order.id)
        .all()
    )
    return Result.success("请求成功", [_model_to_dict(g) for g in rows])


@router.post("/{order_code}/students", response_model=Result)
def add_order_student(order_code: str, body: dict, db: Session = Depends(get_db)):
    order = db.query(Orders).filter(Orders.code == order_code).first()
    if not order:
        return Result.not_found()
    student = Students(**{k: v for k, v in body.items() if hasattr(Students, k)})
    db.add(student)
    db.flush()
    db.add(OrderStudent(order_id=order.id, student_id=student.id))
    db.commit()
    return Result.success("添加成功")


@router.post("/{order_code}/guardians", response_model=Result)
def add_order_guardian(order_code: str, body: dict, db: Session = Depends(get_db)):
    order = db.query(Orders).filter(Orders.code == order_code).first()
    if not order:
        return Result.not_found()
    guardian = Guardian(**{k: v for k, v in body.items() if hasattr(Guardian, k)})
    db.add(guardian)
    db.flush()
    db.add(OrderGuardian(order_id=order.id, guardian_id=guardian.id))
    db.commit()
    return Result.success("添加成功")


@router.post("/students/update", response_model=Result)
def update_order_students(body: dict, db: Session = Depends(get_db)):
    student = db.query(Students).filter(Students.id == body.get("id")).first()
    if not student:
        return Result.not_found()
    _encrypt_sensitive(body)
    for key, val in body.items():
        if key != "id" and hasattr(student, key):
            setattr(student, key, val)
    db.commit()
    return Result.success("更新成功")


@router.post("/guardians/update", response_model=Result)
def update_order_guardians(body: dict, db: Session = Depends(get_db)):
    guardian = db.query(Guardian).filter(Guardian.id == body.get("id")).first()
    if not guardian:
        return Result.not_found()
    _encrypt_sensitive(body)
    for key, val in body.items():
        if key != "id" and hasattr(guardian, key):
            setattr(guardian, key, val)
    db.commit()
    return Result.success("更新成功")


@router.delete("/{order_code}/students", response_model=Result)
def delete_order_student(order_code: str, studentId: int, db: Session = Depends(get_db)):
    order = db.query(Orders).filter(Orders.code == order_code).first()
    if not order:
        return Result.not_found()
    link = db.query(OrderStudent).filter(
        OrderStudent.order_id == order.id, OrderStudent.student_id == studentId
    ).first()
    if link:
        db.delete(link)
    student = db.query(Students).filter(Students.id == studentId).first()
    if student:
        db.delete(student)
    db.commit()
    return Result.success("删除成功")


@router.delete("/{order_code}/guardians", response_model=Result)
def delete_order_guardian(order_code: str, guardianId: int, db: Session = Depends(get_db)):
    order = db.query(Orders).filter(Orders.code == order_code).first()
    if not order:
        return Result.not_found()
    link = db.query(OrderGuardian).filter(
        OrderGuardian.order_id == order.id, OrderGuardian.guardian_id == guardianId
    ).first()
    if link:
        db.delete(link)
    guardian = db.query(Guardian).filter(Guardian.id == guardianId).first()
    if guardian:
        db.delete(guardian)
    db.commit()
    return Result.success("删除成功")


@router.post("", response_model=Result)
def create_order(body: dict, db: Session = Depends(get_db)):
    code = body.get("code") or f"ORD{uuid.uuid4().hex[:16].upper()}"
    order = Orders(
        code=code,
        course_id=body["course_id"],
        course_rule_id=body["course_rule_id"],
        user_id=body["user_id"],
        departure_time=body["departure_time"],
        original_price=body["original_price"],
        discount_price=body["discount_price"],
        num=body.get("num", 1),
        status=body.get("status", 1),
        on_off=body.get("on_off", 0),
        personal_school=body.get("personal_school", 0),
    )
    db.add(order)
    db.commit()
    db.refresh(order)
    return Result.success("创建成功", order)


@router.post("/actions/changeStatus", response_model=Result)
def update_order_status(body: dict, db: Session = Depends(get_db)):
    order_id = body.get("id")
    code = body.get("code")
    status = body.get("status")
    if status is None:
        return Result.error(400, "参数缺失")
    q = db.query(Orders)
    if order_id:
        q = q.filter(Orders.id == order_id)
    elif code:
        q = q.filter(Orders.code == code)
    else:
        return Result.error(400, "参数缺失")
    order = q.first()
    if not order:
        return Result.not_found()
    order.status = status
    db.commit()
    return Result.success("更新成功")


@router.delete("", response_model=Result)
def delete_order(
    id: int = Query(None),
    code: str = Query(None),
    db: Session = Depends(get_db),
):
    q = db.query(Orders)
    if id:
        q = q.filter(Orders.id == id)
    elif code:
        q = q.filter(Orders.code == code)
    else:
        return Result.error(400, "参数缺失")
    order = q.first()
    if not order:
        return Result.not_found()
    db.query(OrderStudent).filter(OrderStudent.order_id == order.id).delete()
    db.query(OrderGuardian).filter(OrderGuardian.order_id == order.id).delete()
    db.delete(order)
    db.commit()
    return Result.success("删除成功")


@router.post("/offlineEntry", response_model=Result)
def offline_entry(body: dict, db: Session = Depends(get_db)):
    code = body.get("code") or f"OFF{uuid.uuid4().hex[:16].upper()}"
    order = Orders(
        code=code,
        course_id=body["course_id"],
        course_rule_id=body["course_rule_id"],
        user_id=body["user_id"],
        departure_time=body["departure_time"],
        original_price=body["original_price"],
        discount_price=body["discount_price"],
        num=body.get("num", 1),
        status=body.get("status", 3),
        on_off=1,
        personal_school=body.get("personal_school", 0),
        pay_time=datetime.now(timezone.utc),
    )
    db.add(order)
    db.commit()
    db.refresh(order)
    return Result.success("录入成功", order)


@router.post("/getOrdersByStudentName", response_model=Result)
def get_orders_by_student_name(body: dict, db: Session = Depends(get_db)):
    name = body.get("studentName")
    if not name:
        return Result.error(400, "参数缺失")
    students = db.query(Students).filter(Students.name.like(f"%{name}%")).all()
    if not students:
        return Result.success("查询成功", [])
    student_ids = [s.id for s in students]
    order_links = db.query(OrderStudent).filter(OrderStudent.student_id.in_(student_ids)).all()
    order_ids = list(set(ol.order_id for ol in order_links))
    orders = db.query(Orders).filter(Orders.id.in_(order_ids)).all()
    return Result.success("查询成功", orders)


@router.post("/refund/action", response_model=Result)
def refund_order(body: dict, db: Session = Depends(get_db)):
    code = body.get("code")
    reason = body.get("reason")
    action = body.get("action")
    amount = body.get("amount")
    if not code or not reason or not action:
        return Result.error(400, "参数缺失")
    order = db.query(Orders).filter(Orders.code == code).first()
    if not order:
        return Result.not_found()
    if action == "y":
        order.status = 4
        order.comment = reason
        order.refund_time = datetime.now(timezone.utc)
        if amount is not None:
            order.discount_price = amount
    elif action == "n":
        order.status = 1
        order.comment = reason
    db.commit()
    return Result.success("处理成功")


@router.post("/updateOrder", response_model=Result)
def update_order(body: dict, db: Session = Depends(get_db)):
    order_id = body.get("id")
    code = body.get("code")
    q = db.query(Orders)
    if order_id:
        q = q.filter(Orders.id == order_id)
    elif code:
        q = q.filter(Orders.code == code)
    else:
        return Result.error(400, "参数缺失")
    order = q.first()
    if not order:
        return Result.not_found()
    for key, val in body.items():
        if key not in ("id", "code") and hasattr(order, key):
            setattr(order, key, val)
    db.commit()
    return Result.success("更新成功")


@router.get("/exportToExcel")
def export_to_excel(
    status: str = Query(None),
    course_id: str = Query(None),
    course_rule_id: str = Query(None),
    personal_school: str = Query(None),
    education: str = Query(None),
    time_create: str = Query(None),
    filename: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    q = db.query(Orders)
    if _int(status) is not None:
        q = q.filter(Orders.status == _int(status))
    if _int(course_id) is not None:
        q = q.filter(Orders.course_id == _int(course_id))
    if _int(course_rule_id) is not None:
        q = q.filter(Orders.course_rule_id == _int(course_rule_id))
    if _int(personal_school) is not None:
        q = q.filter(Orders.personal_school == _int(personal_school))
    if education:
        student_ids = [s.id for s in db.query(Students).filter(Students.education.like(f"%{education}%")).all()]
        q = q.filter(Orders.id.in_(student_ids))
    if time_create and time_create != "NaN":
        try:
            ts = int(time_create)
            dt = datetime.fromtimestamp(ts / 1000) if ts > 1e12 else datetime.fromtimestamp(ts)
            q = q.filter(Orders.create_time >= dt)
        except (ValueError, OSError):
            pass
    orders = q.order_by(Orders.create_time.desc()).all()

    wb = Workbook()
    ws = wb.active
    ws.title = "订单导出"
    headers = [
        "订单序号", "订单编号", "课程id", "线路id", "用户id", "出发时间",
        "订单价格", "订单创建时间", "支付时间", "报名途径", "线上还是线下订单", "订单状态",
        "姓名", "性别", "学校", "年级", "班级", "手机号", "身份证号",
        "过敏史", "健康状况", "健康情况说明", "身高", "衣服尺码", "监护人手机号", "监护人姓名",
        "监护人关系", "监护人身份证号",
    ]
    ws.append(headers)

    for order in orders:
        students = (
            db.query(Students)
            .join(OrderStudent, OrderStudent.student_id == Students.id)
            .filter(OrderStudent.order_id == order.id)
            .all()
        )
        guardians = (
            db.query(Guardian)
            .join(OrderGuardian, OrderGuardian.guardian_id == Guardian.id)
            .filter(OrderGuardian.order_id == order.id)
            .all()
        )
        stu = students[0] if students else None
        gua = guardians[0] if guardians else None
        ws.append([
            order.id,
            order.code,
            order.course_id,
            order.course_rule_id,
            order.user_id,
            str(order.departure_time) if order.departure_time else "",
            order.discount_price,
            str(order.create_time) if order.create_time else "",
            str(order.pay_time) if order.pay_time else "",
            "学校" if order.personal_school else "个人",
            "线下" if order.on_off else "线上",
            order.status,
            stu.name if stu else "",
            stu.gender if stu else "",
            stu.education if stu else "",
            stu.grade if stu else "",
            stu.classes if stu else "",
            aes_decrypt(stu.mobile) if stu and stu.mobile else "",
            aes_decrypt(stu.id_card) if stu and stu.id_card else "",
            stu.allergy if stu else "",
            stu.health_status if stu else "",
            stu.health_desc if stu else "",
            stu.height if stu else "",
            stu.cloth if stu else "",
            aes_decrypt(gua.mobile) if gua and gua.mobile else "",
            gua.name if gua else "",
            "父亲" if gua and gua.role == 1 else "母亲" if gua and gua.role == 2 else "其他" if gua and gua.role == 3 else (gua.role if gua and gua.role else ""),
            aes_decrypt(gua.id_card) if gua and gua.id_card else "",
        ])

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    name = filename or "export"
    os.makedirs(Path(settings.file_storage_path) / "exports", exist_ok=True)
    file_path = Path(settings.file_storage_path) / "exports" / f"{name}.xlsx"
    with open(file_path, "wb") as f:
        f.write(buf.getvalue())
    buf.seek(0)
    return Response(
        content=buf.getvalue(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{name}.xlsx"'},
    )


@router.get("/refund/list", response_model=Result)
def get_refund_orders(
    status: str = Query(None),
    student_name: str = Query(None),
    db: Session = Depends(get_db),
):
    q = db.query(Orders)
    if _int(status) is not None:
        q = q.filter(Orders.status == _int(status))
    else:
        q = q.filter(Orders.status == 4)
    if student_name:
        student_ids = [s.id for s in db.query(Students).filter(Students.name.like(f"%{student_name}%")).all()]
        order_ids = [os.order_id for os in db.query(OrderStudent).filter(OrderStudent.student_id.in_(student_ids)).all()]
        q = q.filter(Orders.id.in_(order_ids))
    orders = q.order_by(Orders.create_time.desc()).all()
    return Result.success("请求成功", orders)


@router.get("/exportTable")
def export_table(
    table: str = Query(...),
    filename: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    model = EXPORTABLE_TABLES.get(table)
    if model is None:
        return Result.error(400, "不支持导出该数据表")
    rows = db.query(model).all()
    wb = Workbook()
    ws = wb.active
    ws.title = table
    headers = [c.name for c in model.__table__.columns]
    ws.append(headers)

    def _cell(v):
        if v is None:
            return ""
        if isinstance(v, datetime):
            return str(v)
        return v

    for row in rows:
        d = _model_to_dict(row)
        ws.append([_cell(d[h]) for h in headers])

    buf = io.BytesIO()
    wb.save(buf)
    name = filename or table
    return Response(
        content=buf.getvalue(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{name}.xlsx"'},
    )


@router.get("/getOrdersMultiple", response_model=Result)
def get_orders_multiple(
    status: str = Query(None),
    course_id: str = Query(None),
    course_rule_id: str = Query(None),
    on_off: str = Query(None),
    personal_school: str = Query(None),
    student_name: str = Query(None),
    education: str = Query(None),
    time_create: str = Query(None),
    page: int = Query(1, ge=1),
    size: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
):
    q = db.query(Orders)
    if _int(status) is not None:
        q = q.filter(Orders.status == _int(status))
    if _int(course_id) is not None:
        q = q.filter(Orders.course_id == _int(course_id))
    if _int(course_rule_id) is not None:
        q = q.filter(Orders.course_rule_id == _int(course_rule_id))
    if _int(on_off) is not None:
        q = q.filter(Orders.on_off == _int(on_off))
    if _int(personal_school) is not None:
        q = q.filter(Orders.personal_school == _int(personal_school))
    if student_name:
        student_ids = [s.id for s in db.query(Students).filter(Students.name.like(f"%{student_name}%")).all()]
        if not student_ids:
            return Result.success("请求成功", {"items": [], "total": 0})
        order_ids = [os.order_id for os in db.query(OrderStudent).filter(OrderStudent.student_id.in_(student_ids)).all()]
        q = q.filter(Orders.id.in_(order_ids))
    if education:
        student_ids = [s.id for s in db.query(Students).filter(Students.education.like(f"%{education}%")).all()]
        if not student_ids:
            return Result.success("请求成功", {"items": [], "total": 0})
        order_ids = [os.order_id for os in db.query(OrderStudent).filter(OrderStudent.student_id.in_(student_ids)).all()]
        q = q.filter(Orders.id.in_(order_ids))
    if time_create and time_create != "NaN":
        try:
            ts = int(time_create)
            dt = datetime.fromtimestamp(ts / 1000) if ts > 1e12 else datetime.fromtimestamp(ts)
            q = q.filter(Orders.create_time >= dt)
        except (ValueError, OSError):
            pass
    total = q.count()
    orders = q.order_by(Orders.create_time.desc()).offset((page - 1) * size).limit(size).all()
    return Result.success("请求成功", {"items": orders, "total": total})


@router.post("/getOrders/{mobile}", response_model=Result)
def get_orders_by_mobile(mobile: str, db: Session = Depends(get_db)):
    encrypted = aes_encrypt(mobile)
    guardians = db.query(Guardian).filter(Guardian.mobile == encrypted).all()
    if not guardians:
        return Result.success("查询成功", [])
    order_ids = []
    for g in guardians:
        links = db.query(OrderGuardian).filter(OrderGuardian.guardian_id == g.id).all()
        for link in links:
            if link.order_id not in order_ids:
                order_ids.append(link.order_id)
    orders = db.query(Orders).filter(Orders.id.in_(order_ids)).all()
    return Result.success("查询成功", orders)


@router.get("/excel/{filename}")
def download_excel(filename: str):
    os.makedirs(Path(settings.file_storage_path) / "exports", exist_ok=True)
    file_path = Path(settings.file_storage_path) / "exports" / f"{filename}.xlsx"
    if not file_path.exists():
        return Response(
            content=b'',
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": f'attachment; filename="{filename}.xlsx"'},
            status_code=200,
        )
    from openpyxl import load_workbook
    wb = load_workbook(str(file_path))
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    wb.close()
    return Response(
        content=buf.getvalue(),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}.xlsx"'},
    )


@router.post("/getOrdersWithStudentsByStudentName", response_model=Result)
def get_orders_with_students_by_name(body: dict, db: Session = Depends(get_db)):
    student_name = body.get("studentName")
    if not student_name:
        return Result.error(400, "参数缺失")
    students = db.query(Students).filter(Students.name.like(f"%{student_name}%")).all()
    if not students:
        return Result.success("查询成功", [])
    result = []
    for stu in students:
        links = db.query(OrderStudent).filter(OrderStudent.student_id == stu.id).all()
        for link in links:
            order = db.query(Orders).filter(Orders.id == link.order_id).first()
            if order:
                result.append({"student": stu, "order": order})
    return Result.success("查询成功", result)


@router.post("/getOrdersWithStudentsAndGuardiansByStudentName", response_model=Result)
def get_orders_with_students_guardians_by_name(body: dict, db: Session = Depends(get_db)):
    student_name = body.get("studentName")
    if not student_name:
        return Result.error(400, "参数缺失")
    students = db.query(Students).filter(Students.name.like(f"%{student_name}%")).all()
    if not students:
        return Result.success("查询成功", [])
    result = []
    for stu in students:
        links = db.query(OrderStudent).filter(OrderStudent.student_id == stu.id).all()
        for link in links:
            order = db.query(Orders).filter(Orders.id == link.order_id).first()
            if not order:
                continue
            g_links = db.query(OrderGuardian).filter(OrderGuardian.order_id == order.id).all()
            guardians = []
            for gl in g_links:
                g = db.query(Guardian).filter(Guardian.id == gl.guardian_id).first()
                if g:
                    guardians.append(g)
            result.append({"order": order, "student": stu, "guardians": guardians})
    return Result.success("查询成功", result)
