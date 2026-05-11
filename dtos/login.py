from typing import Union, Optional, Literal
from pydantic import BaseModel, Field, model_validator
from datetime import datetime
import bcrypt
import secrets
import hashlib


class LoginRegistration(BaseModel):
    username: str = Field(..., pattern=r"^[a-zA-Z][a-zA-Z0-9_]{3,15}$", description='请输入账号')
    password: str = Field(..., pattern=r"^[a-zA-Z][a-zA-Z0-9_]{3,15}$", description='请输入密码')
    confirm_password: str = Field(..., pattern=r"^[a-zA-Z][a-zA-Z0-9_]{3,15}$", description='请确认密码')
    name: str = Field(..., description='请输入真实姓名')
    phone: str = Field(..., pattern=r'^1[3-9]\d{9}$', description='请输入手机号')
    stu_id: Optional[int] = Field(None, description='学生ID（可选，用于关联学生记录；留空则按姓名自动匹配）')

    @model_validator(mode="after")
    def check_password(self):
        if self.password != self.confirm_password:
            raise ValueError('两次密码不一致！')
        return self


class LoginRequest(BaseModel):
    """登录请求模型"""
    username: str = Field(..., description='用户名')
    password: str = Field(..., description='密码')


class UserInfo(BaseModel):
    """用户信息模型"""
    username: str
    name: str
    role: Literal['teacher', 'student']
    phone: str


class LoginRespond(BaseModel):
    code: int
    message: str
    data: Optional[Union[UserInfo, dict, list]] = None
    access_token: Optional[str] = None
    token_type: Optional[str] = None


class RegisterRespond(BaseModel):
    code: int
    message: str
    data: Optional[Union[UserInfo, dict, list]] = None


class ApiKeyRespond(BaseModel):
    """API Key 生成响应"""
    code: int
    message: str
    data: Optional[dict] = None
    api_key: Optional[str] = None


def verify_password(plain_password: str, hashed_password: str):
    """验证明文密码与加密后的密码是否一致"""
    plain_bytes = plain_password.encode("utf-8")
    hashed_bytes = hashed_password.encode("utf-8")
    return bcrypt.checkpw(plain_bytes, hashed_bytes)


def get_password_hash(password: str) -> str:
    """密码加密：明文 → 加密字符串"""
    pwd_bytes = password.encode("utf-8")
    salt = bcrypt.gensalt()
    hashed_bytes = bcrypt.hashpw(pwd_bytes, salt)
    return hashed_bytes.decode("utf-8")


def generate_api_key(role: str, username: str) -> str:
    """
    生成 API Key
    - teacher: 完整权限
    - student: 受限权限（查询、AI问答/生图）
    """
    # 生成随机密钥
    random_part = secrets.token_urlsafe(32)
    # 添加角色标识和时间戳信息用于权限识别
    timestamp = str(int(datetime.now().timestamp()))
    prefix = f"wolin_{role[0]}_"  # wolin_t_ (teacher) / wolin_s_ (student)
    # 创建可验证的密钥（包含角色信息）
    key_content = f"{username}:{role}:{timestamp}:{random_part}"
    signature = hashlib.sha256(key_content.encode()).hexdigest()[:16]
    return f"{prefix}{random_part[:24]}_{signature}"


def verify_api_key_permissions(api_key: str, required_permission: str) -> bool:
    """
    验证 API Key 是否有指定权限
    权限格式: query, create, update, delete, ai_chat, ai_image
    """
    if not api_key:
        return False
    # 从 API Key 提取角色
    if api_key.startswith("wolin_t_"):
        role = "teacher"
    elif api_key.startswith("wolin_s_"):
        role = "student"
    else:
        return False

    # 定义权限
    permissions = {
        "teacher": ["query", "create", "update", "delete", "ai_chat", "ai_image", "all"],
        "student": ["query", "ai_chat", "ai_image"]
    }

    return required_permission in permissions.get(role, [])
