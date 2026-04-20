from models.employment import Employment
from models.student import Student
from models.class_ import ClassInfo
from dtos.employment import ReqEmpstu, ResEmpstu
from sqlalchemy.orm import Session


def get_employment_data(db: Session, stu_id: int = None, name: str = None,
                        company: str = None, salary: float = None,
                        class_id: int = None, class_name: str = None):
    """多条件查询就业信息"""
    query = (
        db.query(Employment)
        .outerjoin(Student, Employment.stu_id == Student.stu_id)
        .outerjoin(ClassInfo, Student.class_id == ClassInfo.class_id)
        .add_columns(
            Student.name.label("stu_name"),
            ClassInfo.class_id.label("class_id"),
            ClassInfo.class_name.label("class_name")
        )
    )
    query = query.filter(Employment.is_deleted == 0)
    if class_id:
        query = query.filter(ClassInfo.class_id == class_id)
    if stu_id:
        query = query.filter(Employment.stu_id == stu_id)
    if name:
        query = query.filter(Student.name == name)
    if company:
        query = query.filter(Employment.company.like(f"%{company}%"))
    if class_name:
        query = query.filter(ClassInfo.class_name.like(f"%{class_name}%"))
    if salary:
        query = query.filter(Employment.salary >= salary)
    result = []
    for emp, stu_name, class_id, class_name in query.all():
        result.append({
            "stu_id": emp.stu_id,
            "stu_name": stu_name,
            "employ_open_time": emp.employ_open_time,
            "offer_time": emp.offer_time,
            "company": emp.company,
            "salary": emp.salary,
            "class_id": class_id,
            "class_name": class_name
        })
    return result


def add_employment_data(db: Session, emp: ReqEmpstu):
    """添加就业数据"""
    existing = db.query(Employment).filter(Employment.stu_id == emp.stu_id).first()
    if existing:
        return False
    stu = db.query(Student).filter(Student.stu_id == emp.stu_id).first()
    if not stu:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail=f"学生 {emp.stu_id} 不存在")
    try:
        stu_info = Employment(**emp.model_dump())
        db.add(stu_info)
        db.commit()
        db.refresh(stu_info)
        return stu_info
    except Exception as e:
        db.rollback()
        raise e


def update_employment_data(db: Session, update_info: ReqEmpstu):
    """更新就业信息"""
    query = db.query(Employment).filter(
        Employment.stu_id == update_info.stu_id,
        Employment.is_deleted == 0
    ).first()
    if not query:
        return False
    emp_update = update_info.model_dump(exclude_unset=True)
    for key, value in emp_update.items():
        if hasattr(query, key):
            setattr(query, key, value)
    db.commit()
    return query


def delete_employment_data(db: Session, stu_id: int):
    """逻辑删除就业信息"""
    query = db.query(Employment).filter(
        Employment.stu_id == stu_id, Employment.is_deleted == 0
    ).first()
    if query:
        query.is_deleted = 1
        db.commit()
    return query


def restore_employment_data(db: Session, stu_id: int):
    """逻辑恢复就业信息"""
    query = db.query(Employment).filter(
        Employment.stu_id == stu_id, Employment.is_deleted == 1
    ).first()
    if query:
        query.is_deleted = 0
        db.commit()
    return query
