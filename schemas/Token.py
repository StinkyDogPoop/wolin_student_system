from jose import  jwt
from datetime import datetime, timedelta
from typing import Optional
from fastapi.security import HTTPBearer
# 密钥
security = HTTPBearer()
SECRET_KEY = "wolin_2025_secret_key"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 1440#时间
WHITE_LIST = ['/docs','/login/login','/','/login/register','/openapi.json','/health']
# ----------------------
# 1. 生成 Token（登录成功后调用）
# ----------------------
def create_access_token(data: dict, expires_delta: Optional[timedelta] = None):
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt