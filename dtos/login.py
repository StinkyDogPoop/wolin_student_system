from typing import Union, Optional
from pydantic import BaseModel, Field, model_validator
import bcrypt


class LoginRegistration(BaseModel):
    username: str = Field(..., pattern=r"^[a-zA-Z][a-zA-Z0-9_]{3,15}$", description='请输入账号')
    password: str = Field(..., pattern=r"^[a-zA-Z][a-zA-Z0-9_]{3,15}$", description='请输入密码')
    confirm_password: str = Field(..., pattern=r"^[a-zA-Z][a-zA-Z0-9_]{3,15}$", description='请确认密码')
    name: str = Field(..., description='请输入真实姓名')
    phone: str = Field(..., pattern=r'^1[3-9]\d{9}$', description='请输入手机号')

    @model_validator(mode="after")
    def check_password(self):
        if self.password != self.confirm_password:
            raise ValueError('两次密码不一致！')
        return self


class LoginRespond(BaseModel):
    code: int
    message: str
    data: Optional[Union[list, dict]] = None
    access_token: Optional[str] = None
    token_type: Optional[str] = None


class RegisterRespond(BaseModel):
    code: int
    message: str
    data: Optional[Union[list, dict]] = None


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
