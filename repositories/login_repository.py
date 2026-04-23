from models.login import Login
from models.teacher import Teacher
from sqlalchemy.orm import Session


def get_user_by_username(db: Session, username: str):
    """根据用户名查询用户"""
    return db.query(Login).filter(Login.username == username).first()


def check_teacher_identity(db: Session, name: str, phone: str):
    """校验教师身份（按姓名+电话匹配）"""
    return db.query(Teacher).filter(Teacher.name == name, Teacher.phone == phone).first()


def create_user(db: Session, username: str, hashed_password: str, name: str, phone: str, role: str):
    """创建登录用户"""
    user = Login(username=username, password=hashed_password, name=name, phone=phone, role=role)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def update_user_api_key(db: Session, username: str, api_key: str):
    """更新用户的 API Key"""
    user = get_user_by_username(db, username)
    if user:
        user.api_key = api_key
        db.commit()
        db.refresh(user)
    return user
