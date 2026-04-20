from models.login import Login
from models.teacher import Teacher
from dtos.login import verify_password, get_password_hash
from sqlalchemy.orm import Session


def get_user_by_username(db: Session, username: str):
    """根据用户名查询用户"""
    return db.query(Login).filter(Login.username == username).first()


def check_teacher_identity(db: Session, name: str, phone: str):
    """校验教师身份（按姓名+电话匹配）"""
    return db.query(Teacher).filter(Teacher.name == name, Teacher.phone == phone).first()


def create_user(db: Session, username: str, hashed_password: str, phone: str):
    """创建登录用户"""
    user = Login(username=username, password=hashed_password, phone=phone)
    db.add(user)
    db.commit()
    return user
