from repositories.login_repository import (
    get_user_by_username, check_teacher_identity, create_user
)
from dtos.login import verify_password, get_password_hash


def user_login(db, username, password):
    """用户登录：验证用户名和密码"""
    try:
        user_information = get_user_by_username(db, username)
        if not user_information:
            return None
        if not verify_password(password, user_information.password):
            return None
        return username
    except Exception as e:
        db.rollback()
        print(f'登入错误：{e}')
        return None


def user_register(db, user):
    """用户注册：验证教师身份 + 用户名唯一性 + 密码加密存储"""
    hashed_pwd = get_password_hash(user.password)
    try:
        teacher_db = check_teacher_identity(db, user.name, user.phone)
        if not teacher_db:
            return None

        user_information = get_user_by_username(db, user.username)
        if user_information:
            return None

        new_user = create_user(db, user.username, hashed_pwd, user.phone)
        return [new_user.username]
    except Exception as e:
        db.rollback()
        print(f'注册失败：{e}')
        return None
