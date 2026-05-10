from models.teacher import Teacher
from models.class_ import ClassInfo
from models.student import Student
from sqlalchemy.orm import Session
from sqlalchemy import and_
from typing import Optional, Dict


def check_teacher_exists(db: Session, teacher_id: int):
    """检查老师ID是否存在且未被删除"""
    return db.query(Teacher).filter(
        Teacher.teacher_id == teacher_id, Teacher.is_deleted == 0
    ).first()


def check_phone_exists(db: Session, phone: str, exclude_teacher_id: int = None):
    """检查手机号是否已被使用"""
    query = db.query(Teacher).filter(Teacher.phone == phone, Teacher.is_deleted == 0)
    if exclude_teacher_id:
        query = query.filter(Teacher.teacher_id != exclude_teacher_id)
    return query.first()


def check_bound_as_teacher(db: Session, teacher_id: int):
    """检查老师是否作为授课老师绑定班级"""
    return db.query(ClassInfo).filter(
        ClassInfo.teacher_id == teacher_id, ClassInfo.is_deleted == 0
    ).first()


def check_bound_as_head_teacher(db: Session, teacher_id: int):
    """检查老师是否作为班主任绑定班级"""
    return db.query(ClassInfo).filter(
        ClassInfo.head_teacher_id == teacher_id, ClassInfo.is_deleted == 0
    ).first()


def check_bound_as_advisor(db: Session, teacher_id: int):
    """检查老师是否作为咨询顾问绑定学生"""
    return db.query(Student).filter(
        Student.advisor_id == teacher_id, Student.is_deleted == 0
    ).first()


def get_teachers(db: Session, phone_search: str, gender_search: str,
                 position_search: str, name_search: str, page: int, size: int):
    """获取老师列表（支持条件筛选及分页）"""
    conditions = [Teacher.is_deleted == 0]
    if name_search:
        conditions.append(Teacher.name.contains(name_search))
    if phone_search and phone_search == 'del':
        conditions.append(Teacher.phone.is_(None))
    elif phone_search:
        conditions.append(Teacher.phone.contains(phone_search))
    if gender_search and gender_search == 'del':
        conditions.append(Teacher.gender.is_(None))
    elif gender_search:
        conditions.append(Teacher.gender == gender_search)
    if position_search and position_search == 'del':
        conditions.append(Teacher.position.is_(None))
    elif position_search:
        conditions.append(Teacher.position.contains(position_search))

    query = db.query(Teacher)
    if conditions:
        query = query.filter(and_(*conditions))
    total = query.count()
    results = query.offset((page - 1) * size).limit(size).all()
    return results, total


def create_teacher(db: Session, name: str, gender: str, phone: str, position: str):
    """创建新老师记录"""
    new_teacher = Teacher(name=name, gender=gender, phone=phone, position=position)
    db.add(new_teacher)
    db.commit()
    db.refresh(new_teacher)
    return new_teacher


def get_teacher_by_id(db: Session, teacher_id: int):
    """获取特定老师详细信息（包含其带班信息）"""
    teacher = db.query(Teacher).filter(Teacher.teacher_id == teacher_id).first()
    if not teacher or teacher.is_deleted == 1:
        return []
    res = []
    if teacher.position == '咨询顾问':
        res.append({
            'teacher_id': teacher.teacher_id,
            'name': teacher.name,
            'gender': teacher.gender,
            'phone': teacher.phone,
            'position': teacher.position,
            'class_info': []
        })
    elif teacher.position == '授课老师':
        teacher_class = db.query(ClassInfo).filter(ClassInfo.teacher_id == teacher_id).all()
        res.append({
            'teacher_id': teacher.teacher_id,
            'name': teacher.name,
            'gender': teacher.gender,
            'phone': teacher.phone,
            'position': teacher.position,
            'class_info': [{
                'class_id': cls.class_id,
                'class_name': cls.class_name,
                'class_time': cls.start_time
            } for cls in teacher_class]
        })
    elif teacher.position == '班主任':
        teacher_class = db.query(ClassInfo).filter(ClassInfo.head_teacher_id == teacher_id).all()
        res.append({
            'teacher_id': teacher.teacher_id,
            'name': teacher.name,
            'gender': teacher.gender,
            'phone': teacher.phone,
            'position': teacher.position,
            'class_info': [{
                'class_id': cls.class_id,
                'class_name': cls.class_name,
                'class_time': cls.start_time
            } for cls in teacher_class]
        })
    return res


def update_teacher(db: Session, teacher_id: int, update_data: dict):
    """更新指定老师信息"""
    teacher_data = db.query(Teacher).filter(Teacher.teacher_id == teacher_id).first()
    if not teacher_data:
        return None
    for key, value in update_data.items():
        setattr(teacher_data, key, value)
    db.commit()
    db.refresh(teacher_data)
    return teacher_data


def delete_teacher(db: Session, teacher_id: int):
    """逻辑删除老师"""
    teacher_data = db.query(Teacher).filter(Teacher.teacher_id == teacher_id).first()
    if not teacher_data or teacher_data.is_deleted == 1:
        return None
    teacher_data.is_deleted = 1
    db.commit()
    db.refresh(teacher_data)
    return teacher_data
