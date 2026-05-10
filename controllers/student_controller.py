from fastapi import APIRouter, Depends, Form, Path, Query, HTTPException, Body
from services.student_service import get_stu_info, stu_add, stu_del, stu_alter, stu_query
from sqlalchemy.orm import Session
from database import get_db
from typing import Optional, List
from datetime import datetime
from dtos.token import CurrentUser
from middleware.permission import require_teacher, require_student_or_teacher
from security import require_auth_or_api_key

stu_router = APIRouter()


@stu_router.post("/stu_query", summary='多条件查询学生')
def student_query(
        stu_id: int = Form(None, description="学生编号"),
        class_id: int = Form(None, description="班级编号"),
        name: str = Form('', description="学生姓名"),
        origin: str = Form('', description="籍贯"),
        graduate_school: str = Form('', description="毕业院校"),
        major: str = Form('', description="专业"),
        enroll_time: str = Form('', description="入学时间"),
        graduate_time: str = Form('', description="毕业时间"),
        education: str = Form('', description="学历"),
        advisor_id: int = Form(None, description="顾问ID"),
        max_age: int = Form(120, description="最大年龄"),
        min_age: int = Form(0, description="最小年龄"),
        gender: str = Form('', pattern="^$|^[男女]$", description="性别"),
        is_deleted: int = Form(0, description="是否删除,0:未删除,1:已删除"),
        page: int = Form(1, description="页码"),
        limit: int = Form(10, description="每页数量"),
        db: Session = Depends(get_db),
        current_user: CurrentUser = Depends(require_auth_or_api_key)):
    if enroll_time in ("string", "0", ""):
        enroll_time = None
    if graduate_time in ("string", "0", ""):
        graduate_time = None
    return stu_query(
        db=db, class_id=class_id, name=name, origin=origin,
        graduate_school=graduate_school, major=major,
        enroll_time=enroll_time, graduate_time=graduate_time,
        education=education, advisor_id=advisor_id,
        max_age=max_age, min_age=min_age, gender=gender,
        is_deleted=is_deleted, stu_id=stu_id, page=page, limit=limit
    )


@stu_router.get("/{stu_id}", summary='学生ID查询')
def get_student_info(
        stu_id: int = Path(..., description='学生ID'),
        db: Session = Depends(get_db),
        current_user: CurrentUser = Depends(require_auth_or_api_key)):
    # 学生只能查询自己的信息（通过用户名匹配姓名，需要实现）
    return {'code': 200, 'message': '查找成功', 'data': get_stu_info(db, stu_id)}


@stu_router.post("/stu_add", summary='学生添加')
def student_add(
        class_id: int = Form(..., description="班级编号"),
        name: str = Form(..., description="学生姓名"),
        origin: Optional[str] = Form('', description="籍贯"),
        graduate_school: Optional[str] = Form('', description="毕业院校"),
        major: Optional[str] = Form('', description="专业"),
        enroll_time: Optional[str] = Form(None, description="入学时间"),
        graduate_time: Optional[str] = Form(None, description="毕业时间"),
        education: Optional[str] = Form('', description="学历"),
        advisor_id: Optional[int] = Form(..., description="顾问ID"),
        age: Optional[int] = Form(None, description="年龄"),
        gender: Optional[str] = Form(None, pattern="^$|^[男女]$", description="性别"),
        db: Session = Depends(get_db),
        current_user: CurrentUser = Depends(require_teacher)):
    return stu_add(
        class_id=class_id, name=name, origin=origin,
        graduate_school=graduate_school, major=major,
        enroll_time=enroll_time, graduate_time=graduate_time,
        education=education, advisor_id=advisor_id,
        age=age, gender=gender, db=db
    )


@stu_router.put("/stu_update", summary='学生修改')
def student_alter(
        stu_id: int = Form(..., description='学生ID'),
        class_id: int = Form(None, description="班级编号"),
        name: str = Form('', description="学生姓名"),
        origin: str = Form('', description="籍贯"),
        graduate_school: str = Form('', description="毕业院校"),
        major: str = Form('', description="专业"),
        enroll_time: str = Form('', description="入学时间"),
        graduate_time: str = Form('', description="毕业时间"),
        education: str = Form('', description="学历"),
        advisor_id: Optional[int] = Form(None, description="顾问ID"),
        age: int = Form(None, description="年龄"),
        gender: str = Form('', pattern="^$|^[男女]$", description="性别"),
        db: Session = Depends(get_db),
        current_user: CurrentUser = Depends(require_teacher)):
    if enroll_time in ("string", "0", ""):
        enroll_time = None
    if graduate_time in ("string", "0", ""):
        graduate_time = None
    return stu_alter(
        db=db, class_id=class_id, name=name, origin=origin,
        graduate_school=graduate_school, major=major,
        enroll_time=enroll_time, graduate_time=graduate_time,
        education=education, advisor_id=advisor_id,
        age=age, gender=gender, stu_id=stu_id
    )


@stu_router.delete("/stu_del", summary='学生删除')
def student_del(
        stu_id: int = Query(..., description='学生ID'),
        db: Session = Depends(get_db),
        current_user: CurrentUser = Depends(require_teacher)):
    return stu_del(db, stu_id)


@stu_router.put("/batch-assign-class", summary='批量分配班级')
def batch_assign_class(
        stu_ids: List[int] = Body(..., description='学生ID列表'),
        class_id: int = Body(..., description='目标班级ID'),
        db: Session = Depends(get_db),
        current_user: CurrentUser = Depends(require_teacher)):
    from models.student import Student
    updated = 0
    for sid in stu_ids:
        student = db.query(Student).filter(Student.stu_id == sid, Student.is_deleted == False).first()
        if student:
            student.class_id = class_id
            student.update_time = datetime.now()
            updated += 1
    db.commit()
    return {'code': 200, 'message': f'成功将 {updated} 名学生分配到班级{class_id}', 'data': {'updated_count': updated}}


@stu_router.delete("/batch-delete", summary='批量删除学生')
def batch_delete_students(
        stu_ids: List[int] = Body(..., description='学生ID列表'),
        db: Session = Depends(get_db),
        current_user: CurrentUser = Depends(require_teacher)):
    from models.student import Student
    deleted = 0
    for sid in stu_ids:
        student = db.query(Student).filter(Student.stu_id == sid, Student.is_deleted == False).first()
        if student:
            student.is_deleted = True
            student.update_time = datetime.now()
            deleted += 1
    db.commit()
    return {'code': 200, 'message': f'成功删除 {deleted} 名学生', 'data': {'deleted_count': deleted}}
