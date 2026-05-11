from datetime import datetime, timedelta
from models.login import Login
from models.teacher import Teacher
from models.student import Student
from sqlalchemy.orm import Session


def get_user_by_username(db: Session, username: str):
    """根据用户名查询用户"""
    return db.query(Login).filter(Login.username == username).first()


def check_teacher_identity(db: Session, name: str, phone: str):
    """校验教师身份（按姓名+电话匹配）"""
    return db.query(Teacher).filter(Teacher.name == name, Teacher.phone == phone).first()


def check_student_identity(db: Session, name: str):
    """校验学生身份（按姓名匹配），返回匹配的学生记录"""
    return db.query(Student).filter(Student.name == name, Student.is_deleted == 0).first()


def get_student_by_id(db: Session, stu_id: int):
    """根据学生ID查询学生记录"""
    return db.query(Student).filter(Student.stu_id == stu_id, Student.is_deleted == 0).first()


def create_user(db: Session, username: str, hashed_password: str, name: str, phone: str, role: str, stu_id: int = None):
    """创建登录用户"""
    user = Login(username=username, password=hashed_password, name=name, phone=phone, role=role, stu_id=stu_id)
    db.add(user)
    db.commit()
    db.refresh(user)
    return user


def is_account_locked(db: Session, username: str) -> tuple[bool, datetime]:
    """检查账户是否被锁定，返回(是否锁定, 锁定截止时间)"""
    user = get_user_by_username(db, username)
    if not user or not user.locked_until:
        return False, None
    if user.locked_until > datetime.now():
        return True, user.locked_until
    return False, None


def increment_failed_attempts(db: Session, username: str):
    """递增登录失败次数，达到阈值时锁定账户"""
    user = get_user_by_username(db, username)
    if not user:
        return
    user.failed_login_attempts = (user.failed_login_attempts or 0) + 1
    user.last_failed_login = datetime.now()
    if user.failed_login_attempts >= 5:
        user.locked_until = datetime.now() + timedelta(minutes=15)
    db.commit()


def reset_failed_attempts(db: Session, username: str):
    """登录成功后重置失败计数和锁定状态"""
    user = get_user_by_username(db, username)
    if not user:
        return
    user.failed_login_attempts = 0
    user.locked_until = None
    user.last_failed_login = None
    db.commit()

