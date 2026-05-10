from models.student import Student
from sqlalchemy import and_
from sqlalchemy.orm import Session


def get_student_by_id(db: Session, stu_id: int):
    """根据学生ID查询未删除的学生"""
    return db.query(Student).filter(
        and_(Student.stu_id == stu_id, Student.is_deleted == 0)
    ).first()


def create_student(db: Session, student: Student):
    """新增学生"""
    db.add(student)
    db.commit()
    db.refresh(student)
    return student


def update_student(db: Session, stu_id: int, update_data: dict):
    """更新学生信息"""
    result = db.query(Student).filter(
        and_(Student.stu_id == stu_id, Student.is_deleted == 0)
    ).first()
    if not result:
        return None
    for key, value in update_data.items():
        if value is not None and value != "" and value != 0:
            setattr(result, key, value)
    db.commit()
    db.refresh(result)
    return result


def delete_student(db: Session, stu_id: int):
    """逻辑删除学生"""
    result = db.query(Student).filter(
        and_(Student.stu_id == stu_id, Student.is_deleted == 0)
    ).first()
    if result:
        result.is_deleted = 1
        db.commit()
    return result


def query_students(db: Session, filters: dict, page: int, limit: int):
    """多条件查询学生（分页），返回 (results, total_count)"""
    is_deleted = filters.get('is_deleted', 0)
    if is_deleted == 0 or is_deleted is None:
        query = db.query(Student).filter(Student.is_deleted == 0)
    elif is_deleted == 1:
        query = db.query(Student).filter(Student.is_deleted == 1)
    else:
        return [], 0

    stu_id = filters.get('stu_id')
    if stu_id is not None:
        results = query.filter(Student.stu_id == stu_id).all()
        return results, len(results)

    if filters.get('class_id') is not None:
        query = query.filter(Student.class_id == filters['class_id'])
    if filters.get('name'):
        query = query.filter(Student.name.like(f"%{filters['name']}%"))
    if filters.get('origin'):
        query = query.filter(Student.origin.like(f"%{filters['origin']}%"))
    if filters.get('major'):
        query = query.filter(Student.major == filters['major'])
    if filters.get('graduate_school'):
        query = query.filter(Student.graduate_school.like(f"%{filters['graduate_school']}%"))
    if filters.get('education'):
        query = query.filter(Student.education == filters['education'])
    if filters.get('advisor_id') is not None:
        query = query.filter(Student.advisor_id == filters['advisor_id'])
    if filters.get('gender'):
        query = query.filter(Student.gender == filters['gender'])
    if filters.get('max_age'):
        query = query.filter(Student.age <= filters['max_age'])
    if filters.get('min_age'):
        query = query.filter(Student.age >= filters['min_age'])

    total = query.count()
    results = query.offset((page - 1) * limit).limit(limit).all()
    return results, total
