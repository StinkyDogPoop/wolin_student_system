from repositories.login_repository import (
    get_user_by_username, check_teacher_identity, check_student_identity,
    get_student_by_id, create_user,
    is_account_locked, increment_failed_attempts, reset_failed_attempts
)
from dtos.login import verify_password, get_password_hash
from utils.logger import get_logger

logger = get_logger(__name__)

MAX_LOGIN_ATTEMPTS = 5
ACCOUNT_LOCKOUT_MINUTES = 15


def user_login(db, username, password):
    """用户登录：验证用户名和密码，返回用户信息。
    返回格式:
        {'success': True, 'user': {...}}  登录成功
        {'success': False, 'error': 'locked', 'locked_until': datetime, 'remaining_minutes': int}  账户锁定
        {'success': False, 'error': 'invalid'}  用户名或密码错误
    """
    try:
        user = get_user_by_username(db, username)
        if not user:
            return {'success': False, 'error': 'invalid'}

        # 检查账户是否被锁定
        locked, locked_until = is_account_locked(db, username)
        if locked:
            remaining = int((locked_until - __import__('datetime').datetime.now()).total_seconds() / 60) + 1
            return {
                'success': False,
                'error': 'locked',
                'locked_until': locked_until.strftime('%Y-%m-%d %H:%M:%S'),
                'remaining_minutes': max(remaining, 1)
            }

        if not verify_password(password, user.password):
            increment_failed_attempts(db, username)
            logger.warning(f'登录失败: 用户 {username} 密码错误')
            return {'success': False, 'error': 'invalid'}

        # 登录成功，重置失败计数
        reset_failed_attempts(db, username)
        return {
            'success': True,
            'user': {
                'username': user.username,
                'name': user.name,
                'role': user.role,
                'phone': user.phone
            }
        }
    except Exception as e:
        db.rollback()
        logger.error(f'登入错误：{e}')
        return {'success': False, 'error': 'invalid'}


def user_register(db, user):
    """用户注册：验证教师/学生身份 + 用户名唯一性 + 密码加密存储"""
    hashed_pwd = get_password_hash(user.password)
    try:
        # 验证用户名唯一性
        existing_user = get_user_by_username(db, user.username)
        if existing_user:
            return {'success': False, 'message': '用户名已存在'}

        # 验证教师身份（name + phone 匹配）
        teacher_db = check_teacher_identity(db, user.name, user.phone)
        if teacher_db:
            role = 'teacher'
            stu_id = None
        else:
            role = 'student'
            # 关联学生ID：优先使用用户显式提供的 stu_id，否则按姓名匹配
            stu_id = None
            if getattr(user, 'stu_id', None):
                student = get_student_by_id(db, user.stu_id)
                if student:
                    stu_id = student.stu_id
                else:
                    return {'success': False, 'message': f'学生ID {user.stu_id} 不存在'}
            else:
                student = check_student_identity(db, user.name)
                if student:
                    stu_id = student.stu_id

        # 创建用户
        new_user = create_user(db, user.username, hashed_pwd, user.name, user.phone, role, stu_id)
        return {
            'success': True,
            'user': {
                'username': new_user.username,
                'name': new_user.name,
                'role': new_user.role,
                'phone': new_user.phone,
                'stu_id': new_user.stu_id
            }
        }
    except Exception as e:
        db.rollback()
        logger.error(f'注册失败：{e}')
        return {'success': False, 'message': f'注册失败：{str(e)}'}


