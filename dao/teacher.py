from models.teacher import Teacher
from models.class_ import ClassInfo
from sqlalchemy.orm import Session
from sqlalchemy import and_
from models.student import Student
from typing import Optional, Dict


# 4.3 老师管理模块 (/api/teachers)
# GET / : 获取老师列表（支持简单条件筛选及分页）
# POST / : 创建新老师记录
# GET /{id} : 获取特定老师详细信息（包含其带班信息）（路径参数要设置在最后）
# PUT /{id} : 更新指定老师信息
# 数据库操作放在 DAO 层
#此处分为检查类方法和功能类方法

#检查类方法：检查数据是否符合要求
#--- check_teacher_exists ：检查老师是否存在
#--- check_phone_exists ：检查手机号是否存在
#---               _check_bound_as_teacher ：检查老师是否作为授课老师绑定班级
#---               _check_bound_as_headteacher ：检查老师是否作为班主任绑定班级
#---               _check_bound_as_advisor ：检查老师是否作为咨询顾问绑定班级
#---        check_teacher_bound_to_class ：检查老师是否绑定了班级（授课老师或班主任）
#---        check_teacher_bound_to_student ：检查老师是否绑定了学生（咨询顾问）
#--- check_teacher_can_change_position ：检查老师是否可以修改职位（是否绑定了班级或学生）
#功能类方法：实际实现功能的基本方法
#--- get_teachers ：获取老师列表（支持简单条件筛选，模糊搜索及分页）
#--- create_teacher ：创建新老师记录
#--- get_teacher_by_id ：获取特定老师详细信息（包含其带班信息）（路径参数要设置在最后）
#--- delete_teacher ：删除指定老师
#  检查类方法====================================================================

# 检查老师id是否存在且未被删除
def check_teacher_exists(db: Session, id: int):
    teacher_data = db.query(Teacher).filter(Teacher.teacher_id == id, Teacher.is_deleted == 0).first()
    return teacher_data


# 检查老师手机号是否已被其他老师使用
def check_phone_exists(db: Session, phone: str, exclude_teacher_id: int = None):
    query = db.query(Teacher).filter(Teacher.phone == phone, Teacher.is_deleted == 0)

    if exclude_teacher_id:  # 如果该手机号已经存在对应的其他老师记录
        query = query.filter(Teacher.teacher_id != exclude_teacher_id)

    return query.first()


# 定义内部方法，检查老师可以作为授课老师绑定班级
def _check_bound_as_teacher(db: Session, teacher_id: int):
    return db.query(ClassInfo).filter(ClassInfo.teacher_id == teacher_id, ClassInfo.is_deleted == 0).first()


# 定义内部方法，检查老师可以作为班主任绑定班级
def _check_bound_as_head_teacher(db: Session, teacher_id: int):
    return db.query(ClassInfo).filter(ClassInfo.head_teacher_id == teacher_id, ClassInfo.is_deleted == 0).first()


# 定义内部方法，检查老师是否作为咨询顾问绑定学生
def _check_bound_as_advisor(db: Session, teacher_id: int):
    return db.query(Student).filter(Student.advisor_id == teacher_id, Student.is_deleted == 0).first()


# 检查老师是否绑定班级授课教师或班主任(调用内部方法)
def check_teacher_bound_to_class(db: Session, id: int):
    as_teacher = _check_bound_as_teacher(db, id)
    as_head_teacher = _check_bound_as_head_teacher(db, id)
    return as_teacher or as_head_teacher


# 检查老师是否绑定学生的咨询顾问
def check_teacher_bound_to_student(db: Session, id: int):
    bound_student = _check_bound_as_advisor(db, id)
    return bound_student


# 检查老师是否绑定了班级和学生（是否可以修改职位）
def check_teacher_can_change_position(db: Session, teacher_id: int):
    # 复用内部检查方法
    as_teacher = _check_bound_as_teacher(db, teacher_id)
    if as_teacher:
        return False, "已经绑定班级（授课老师），无法修改职位"

    as_head_teacher = _check_bound_as_head_teacher(db, teacher_id)
    if as_head_teacher:
        return False, "已经绑定班级（班主任），无法修改职位"

    as_advisor = _check_bound_as_advisor(db, teacher_id)
    if as_advisor:
        return False, "已经绑定学生（咨询顾问），无法修改职位"

    return True, ""


# 功能类方法====================================================================
# GET / : 获取老师列表（支持简单条件筛选及分页）
def get_teachers(db: Session, phone_search: str, gender_search: str, position_search: str, name_search: str, page: int,
                 size: int):
    conditions = [Teacher.is_deleted == 0]  # 仅显示未被删除
    if name_search:
        conditions.append(Teacher.name.contains(name_search))  # 按名称模糊查询
    if phone_search and phone_search == 'del':
        conditions.append(Teacher.phone.is_(None))  # 如果输入为del，搜索手机号为null的手机号
    elif phone_search:
        conditions.append(Teacher.phone.contains(phone_search))  # 按手机号模糊查询
    if gender_search and gender_search == 'del':
        conditions.append(Teacher.gender.is_(None))  # 如果输入为del，搜索性别为null的性别
    elif gender_search:
        conditions.append(Teacher.gender == gender_search)
    if position_search and position_search == 'del':
        conditions.append(Teacher.position.is_(None))  # 如果输入为del，搜索职位为null的职位
    elif position_search:
        conditions.append(Teacher.position.contains(position_search))


    query = db.query(Teacher)
    if conditions:
        query = query.filter(and_(*conditions))

    return query.offset((page - 1) * size).limit(size).all()


# 创建新老师记录
def create_teacher(
        db: Session,
        name: str,
        gender: str,
        phone: str,
        position: str,
):
    new_teacher = Teacher(
        name=name,
        gender=gender,
        phone=phone,
        position=position
    )
    db.add(new_teacher)
    db.commit()
    db.refresh(new_teacher)
    return new_teacher


# GET /{id} : 获取特定老师详细信息（包含其带班信息）（路径参数要设置在最后）
def get_teacher_by_id(db: Session, id: int):
    teacher = db.query(Teacher).filter(Teacher.teacher_id == id).first()
    if not teacher:
        return []
    if teacher.is_deleted == 1:
        return []
    res = []
    if teacher.position == '咨询顾问':
        res.append({
            'teacher_id': teacher.teacher_id,
            'name': teacher.name,
            'gender': teacher.gender,
            'phone': teacher.phone,
            'position': teacher.position,
            'class_info': []}
        )
    elif teacher.position == '授课老师':
        teacher_class = db.query(ClassInfo).filter(ClassInfo.teacher_id == id).all()
        res.append({
            'teacher_id': teacher.teacher_id,
            'name': teacher.name,
            'gender': teacher.gender,
            'phone': teacher.phone,
            'position': teacher.position,
            'class_info': [{
                'class_id': cls.class_id,
                'class_name': cls.class_name,
                'class_time': cls.start_time}
            for cls in teacher_class]
        })
    elif teacher.position == '班主任':
        teacher_class = db.query(ClassInfo).filter(ClassInfo.head_teacher_id == id).all()
        res.append({
            'teacher_id': teacher.teacher_id,
            'name': teacher.name,
            'gender': teacher.gender,
            'phone': teacher.phone,
            'position': teacher.position,
            'class_info': [{
                'class_id': cls.class_id,
                'class_name': cls.class_name,
                'class_time': cls.start_time}
            for cls in teacher_class]
        })
    return res


# PUT /{id} : 更新指定老师信息
def update_teacher(
        db: Session,
        teacher_id: int,
        update_data: dict
):
    teacher_data = db.query(Teacher).filter(Teacher.teacher_id == teacher_id).first()
    if not teacher_data:
        return None

    for key, value in update_data.items():
        setattr(teacher_data, key, value)

    db.commit()
    db.refresh(teacher_data)
    return teacher_data

# DELETE /{id} : 删除老师（逻辑删除）
def delete_teacher(db: Session, id: int):
    teacher_data = db.query(Teacher).filter(Teacher.teacher_id == id).first()
    if not teacher_data:
        return None
    if teacher_data.is_deleted == 1:
        return None
    teacher_data.is_deleted = 1
    db.commit()
    db.refresh(teacher_data)
    return teacher_data

