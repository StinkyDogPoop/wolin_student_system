from models.class_ import ClassInfo
from dtos.class_ import ClassCreate
from sqlalchemy.orm import Session
from datetime import date


def get_class_by_id(db: Session, class_id: int):
    """根据ID获取班级信息"""
    db_class = db.query(ClassInfo).filter(
        ClassInfo.class_id == class_id, ClassInfo.is_deleted == 0
    ).first()
    if db_class:
        return [{
            'class_id': db_class.class_id,
            'class_name': db_class.class_name,
            'start_time': db_class.start_time,
            'head_teacher_id': db_class.head_teacher_id,
            'teacher_id': db_class.teacher_id
        }]
    return None


def get_class_list(db: Session, skip: int, limit: int, filters: dict = None):
    """获取班级列表（支持条件筛选、分页），返回 (results, total_count)"""
    query = db.query(ClassInfo).filter(ClassInfo.is_deleted == 0)
    if filters:
        if filters.get('class_name'):
            query = query.filter(ClassInfo.class_name.like(f"%{filters['class_name']}%"))
        if filters.get('head_teacher_id'):
            query = query.filter(ClassInfo.head_teacher_id == filters['head_teacher_id'])
        if filters.get('teacher_id'):
            query = query.filter(ClassInfo.teacher_id == filters['teacher_id'])
        if filters.get('start_time'):
            query = query.filter(ClassInfo.start_time == filters['start_time'])

    total = query.count()
    class_page = query.offset(skip).limit(limit).all()
    results = [{
        "class_id": cls.class_id,
        "class_name": cls.class_name,
        'start_time': cls.start_time,
        'head_teacher_id': cls.head_teacher_id,
        'teacher_id': cls.teacher_id
    } for cls in class_page]
    return results, total


def create_class(db: Session, class_info: ClassCreate):
    """创建新班级"""
    db_class = ClassInfo(
        class_name=class_info.class_name,
        start_time=class_info.start_time,
        head_teacher_id=class_info.head_teacher_id or None,
        teacher_id=class_info.teacher_id or None
    )
    db.add(db_class)
    db.commit()
    db.refresh(db_class)
    return [{
        "class_id": db_class.class_id,
        "class_name": db_class.class_name,
        'start_time': db_class.start_time,
        'head_teacher_id': db_class.head_teacher_id,
        'teacher_id': db_class.teacher_id
    }]


def update_class_info(db: Session, class_id: int, class_name: str = None,
                      start_time: date = None, head_teacher_id: int = None,
                      teacher_id: int = None):
    """更新指定班级信息"""
    db_class = db.query(ClassInfo).filter(ClassInfo.class_id == class_id).first()
    if not db_class:
        return None
    if class_name:
        db_class.class_name = class_name
    if start_time:
        db_class.start_time = start_time
    if head_teacher_id is not None and head_teacher_id != 0:
        db_class.head_teacher_id = head_teacher_id
    elif head_teacher_id == 0:
        db_class.head_teacher_id = None
    if teacher_id is not None and teacher_id != 0:
        db_class.teacher_id = teacher_id
    elif teacher_id == 0:
        db_class.teacher_id = None

    db.commit()
    db.refresh(db_class)
    return [{
        "class_id": db_class.class_id,
        "class_name": db_class.class_name,
        'start_time': db_class.start_time,
        'head_teacher_id': db_class.head_teacher_id,
        'teacher_id': db_class.teacher_id
    }]


def delete_class(db: Session, class_id: int):
    """逻辑删除班级"""
    db_class = db.query(ClassInfo).filter(
        ClassInfo.class_id == class_id, ClassInfo.is_deleted == 0
    ).first()
    if not db_class:
        return None
    db_class.is_deleted = 1
    db.commit()
    db.refresh(db_class)
    return [{
        "class_id": db_class.class_id,
        "class_name": db_class.class_name,
        'start_time': db_class.start_time,
        'head_teacher_id': db_class.head_teacher_id,
        'teacher_id': db_class.teacher_id
    }]
