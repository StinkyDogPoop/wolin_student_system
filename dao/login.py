# 导入Login模型（用户表）和 bcrypt 加密库
from models.login import Login
from schemas.login import verify_password,get_password_hash
from models.teacher import Teacher


def user_login(db, username, password):
    """
    用户登录函数：验证用户名和密码
    :param db: 数据库会话对象
    :param username: 用户名
    :param password: 明文密码
    :return: 登录成功返回用户名列表，失败/异常返回None
    """
    try:
        # 1. 根据用户名查询用户信息
        user_information = db.query(Login).filter(Login.username == username).first()

        # 2. 如果用户不存在 → 返回None
        if not user_information:
            return None

        # 3. 验证密码：如果密码不匹配 → 返回None
        if not verify_password(password, user_information.password):
            return None
        else:
            # 4. 用户名和密码都正确 → 返回用户名信息
            return username

    # 异常处理：数据库异常、验证异常等
    except Exception as e:
        db.rollback()  # 事务回滚
        print(f'登入错误：{e}')
        return None


def user_register(db, user):
    """
    用户注册函数：验证教师身份 + 用户名唯一性校验 + 密码加密存储
    :param db: 数据库会话对象
    :param user: 前端传入的用户注册信息（用户名、密码、姓名、电话）
    :return: 注册成功返回用户名列表，失败/无权限返回None
    """
    # 把用户传入的明文密码加密，得到加密密码
    hashed_pwd = get_password_hash(user.password)

    try:
        # 1. 校验：必须是【已存在的教师】才能注册账号（按 姓名+电话 匹配）
        teacher_db = db.query(Teacher).filter(Teacher.name == user.name, Teacher.phone == user.phone).first()

        # 2. 如果匹配不到教师信息 → 不允许注册，直接返回None
        if not teacher_db:
            return None
        else:
            # 3. 教师身份验证通过 → 检查用户名是否已被注册
            user_information = db.query(Login.username).filter(Login.username == user.username).first()

            # 4. 用户名已存在 → 注册失败
            if user_information:
                return None
            else:
                # 5. 用户名可用 → 创建登录账号（存储加密后的密码）
                user = Login(
                    username=user.username,  # 用户名
                    password=hashed_pwd,  # 加密密码（不存明文）
                    phone=user.phone  # 手机号
                )
                # 6. 保存到数据库
                db.add(user)
                db.commit()

                # 7. 注册成功 → 返回用户名
                return [user.username]

    # 异常捕获：数据库错误、字段不匹配等
    except Exception as e:
        db.rollback()  # 事务回滚，取消本次操作
        print(f'注册失败：{e}')
        return None