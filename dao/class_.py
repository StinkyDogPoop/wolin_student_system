from sqlalchemy.orm import Session
from models.class_ import ClassInfo
from schemas.class_ import ClassCreate
from datetime import date
from models.teacher import Teacher
#GET /{id} : 获取特定班级详细信息（包含班级学生人数）（路径参数要设置在最后）
def get_class_by_id(db: Session, class_id: int):
    db_class=db.query(ClassInfo).filter(ClassInfo.class_id == class_id,ClassInfo.is_deleted == 0).first()
    if db_class:
        class_ls=[]
        dict={'class_id':db_class.class_id
            ,'class_name':db_class.class_name
            ,'start_time':db_class.start_time
            ,'head_teacher_id':db_class.head_teacher_id
            ,'teacher_id':db_class.teacher_id}
        class_ls.append(dict)
        return class_ls
    else:
        return None

#GET / : 获取班级列表（支持简单条件筛选，分页查询）
def get_class(db: Session, skip: int, limit: int, filters: dict = None):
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

    class_page = query.offset(skip).limit(limit).all()
    data = [{"class_id": cls.class_id
                , "class_name": cls.class_name
                ,'start_time':cls.start_time
                ,'head_teacher_id':cls.head_teacher_id
                ,'teacher_id':cls.teacher_id}
            for cls in class_page]
    return data

#POST / : 创建新班级
def create_class(db: Session, class_info: ClassCreate):

    db_class = ClassInfo(
        class_name=class_info.class_name,
        start_time=class_info.start_time,
        head_teacher_id=class_info.head_teacher_id or None,
        teacher_id=class_info.teacher_id or None)



    db.add(db_class)
    db.commit()
    db.refresh(db_class)
    data = [{"class_id": db_class.class_id
                , "class_name": db_class.class_name
                , 'start_time': db_class.start_time
                , 'head_teacher_id': db_class.head_teacher_id
                , 'teacher_id': db_class.teacher_id} ]
    return data



#PUT /{id} : 更新指定班级信息（如班主任等）(关联表同步修改）
def update_class_info(
        db: Session,
        class_id: int,
        class_name: str = None,
        start_time: date = None,
        head_teacher_id: int = None,
        teacher_id: int = None
):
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
    data = [{"class_id": db_class.class_id
                , "class_name": db_class.class_name
                , 'start_time': db_class.start_time
                , 'head_teacher_id': db_class.head_teacher_id
                , 'teacher_id': db_class.teacher_id}]
    return data


# 逻辑删除班级
def delete_class(db: Session, class_id: int):
    db_class = db.query(ClassInfo).filter(ClassInfo.class_id == class_id, ClassInfo.is_deleted == 0).first()

    if not db_class:
        return None  # 班级不存在或已被删除

    db_class.is_deleted = 1  # 标记为已删除
    db.commit()
    db.refresh(db_class)
    data = [{"class_id": db_class.class_id
                , "class_name": db_class.class_name
                , 'start_time': db_class.start_time
                , 'head_teacher_id': db_class.head_teacher_id
                , 'teacher_id': db_class.teacher_id}]

    return data