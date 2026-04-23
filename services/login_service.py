from repositories.login_repository import (
    get_user_by_username, check_teacher_identity, create_user, update_user_api_key
)
from dtos.login import verify_password, get_password_hash, generate_api_key
from utils.logger import get_logger

logger = get_logger(__name__)


def user_login(db, username, password):
    """用户登录：验证用户名和密码，返回用户信息"""
    try:
        user = get_user_by_username(db, username)
        if not user:
            return None
        if not verify_password(password, user.password):
            return None
        # 返回用户完整信息
        return {
            'username': user.username,
            'name': user.name,
            'role': user.role,
            'phone': user.phone
        }
    except Exception as e:
        db.rollback()
        logger.error(f'登入错误：{e}')
        return None


def user_register(db, user):
    """用户注册：验证教师身份 + 用户名唯一性 + 密码加密存储"""
    hashed_pwd = get_password_hash(user.password)
    try:
        # 验证用户名唯一性
        existing_user = get_user_by_username(db, user.username)
        if existing_user:
            return {'success': False, 'message': '用户名已存在'}

        # 验证教师身份（name + phone 匹配）
        teacher_db = check_teacher_identity(db, user.name, user.phone)
        role = 'teacher' if teacher_db else 'student'

        # 创建用户
        new_user = create_user(db, user.username, hashed_pwd, user.name, user.phone, role)
        return {
            'success': True,
            'user': {
                'username': new_user.username,
                'name': new_user.name,
                'role': new_user.role,
                'phone': new_user.phone
            }
        }
    except Exception as e:
        db.rollback()
        logger.error(f'注册失败：{e}')
        return {'success': False, 'message': f'注册失败：{str(e)}'}


def generate_user_api_key(db, username):
    """为用户生成 API Key"""
    try:
        user = get_user_by_username(db, username)
        if not user:
            return None
        
        api_key = generate_api_key(user.role, user.username)
        update_user_api_key(db, username, api_key)
        return api_key
    except Exception as e:
        db.rollback()
        logger.error(f'生成 API Key 失败：{e}')
        return None
