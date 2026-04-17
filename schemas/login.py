from typing import Union, Optional
from pydantic import BaseModel,Field,model_validator
import bcrypt
class LoginRegistration(BaseModel):
    username:str = Field(...,pattern=r"^[a-zA-Z][a-zA-Z0-9_]{3,15}$",description='请输入账号')
    password: str =Field(...,pattern=r"^[a-zA-Z][a-zA-Z0-9_]{3,15}$",description='请输入密码')
    confirm_password :str= Field(..., pattern=r"^[a-zA-Z][a-zA-Z0-9_]{3,15}$", description='请确认密码')
    name:str=Field(...,description='请输入真实姓名')
    phone: str =Field(..., pattern=r'^1[3-9]\d{9}$',description='请输入手机号')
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




 # 内部函数：密码验证
def verify_password(plain_password: str, hashed_password: str):
    """
    验证明文密码与加密后的密码是否一致
    :param plain_password: 用户输入的明文密码
    :param hashed_password: 数据库中存储的加密密码
    :return: 验证成功返回True，失败返回False
    """
        # 将明文密码转为字节
    plain_bytes = plain_password.encode("utf-8")
        # 将数据库加密密码转为字节
    hashed_bytes = hashed_password.encode("utf-8")
        # 调用bcrypt验证密码是否匹配
    return bcrypt.checkpw(plain_bytes, hashed_bytes)

 # 对明文密码进行 bcrypt 加密（注册时使用）
def get_password_hash(password: str) -> str:
    """
    密码加密：明文 → 加密字符串
    :param password: 用户输入的明文密码
    :return: 加密后的密码（存入数据库）
    """
    pwd_bytes = password.encode("utf-8")  # 把密码转成字节类型
    salt = bcrypt.gensalt()  # 生成随机盐值，提升加密安全性
    hashed_bytes = bcrypt.hashpw(pwd_bytes, salt)  # 执行加密
    return hashed_bytes.decode("utf-8")  # 转回字符串，方便数据库存储