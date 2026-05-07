from fastapi import Depends, HTTPException, status, Header
from fastapi.security import OAuth2PasswordBearer, OAuth2PasswordRequestForm
from jose import jwt, JWTError
from datetime import datetime, timedelta
from typing import Optional, Literal, Union
from pydantic import BaseModel

SECRET_KEY = "wolin_2025_secret_key"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 1440

# ==================== Dify API Key 配置 ====================
DIFY_API_KEY = "zhrmghgwswswws0"
DIFY_ALLOWED_PATHS = None

# 白名单路径
WHITE_LIST = [
    '/docs', '/redoc', '/openapi.json', '/docs/oauth2-redirect',
    '/', '/login/login', '/login/register', '/login/api_key', '/health'
]


class TokenData(BaseModel):
    """Token 数据模型"""
    username: str
    role: Literal['teacher', 'student'] = 'student'


class CurrentUser(BaseModel):
    """当前用户信息"""
    username: str
    role: Literal['teacher', 'student']
    name: Optional[str] = None


def verify_dify_api_key(api_key: str) -> bool:
    """验证 Dify API Key"""
    import hmac
    return hmac.compare_digest(api_key, DIFY_API_KEY)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    """生成 JWT access token（包含用户信息）"""
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.utcnow() + expires_delta
    else:
        expire = datetime.utcnow() + timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)
    return encoded_jwt


def decode_token(token: str) -> TokenData:
    """解析 Token 获取用户信息"""
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        username = payload.get("sub")
        role = payload.get("role", "student")
        if username is None:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="无效凭证",
                headers={"WWW-Authenticate": "Bearer"},
            )
        return TokenData(username=username, role=role)
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="令牌无效或过期",
            headers={"WWW-Authenticate": "Bearer"},
        )


# 从 security 模块导入认证函数
from security import require_auth_or_api_key, require_teacher


def require_token_auth(token: str = Depends(OAuth2PasswordBearer(tokenUrl="/login/login", auto_error=False))) -> CurrentUser:
    """
    仅支持 JWT Token 的认证依赖
    用于需要强制登录的接口
    """
    if not token:
        raise HTTPException(status_code=401, detail="缺少认证凭证")
    token_data = decode_token(token)
    return CurrentUser(username=token_data.username, role=token_data.role)


def get_current_user(token: str = Depends(OAuth2PasswordBearer(tokenUrl="/login/login"))) -> CurrentUser:
    """OAuth2 认证依赖：解析 Token 并返回当前用户"""
    token_data = decode_token(token)
    return CurrentUser(username=token_data.username, role=token_data.role)


def get_current_user_with_api_key(
    authorization: str = Header(None, alias="Authorization"),
    x_api_key: str = Header(None, alias="X-API-Key")
) -> CurrentUser:
    """支持 JWT Token 和 API Key 的认证依赖"""
    api_key = x_api_key

    if api_key:
        if api_key.startswith("wolin_t_"):
            role = "teacher"
        elif api_key.startswith("wolin_s_"):
            role = "student"
        else:
            raise HTTPException(status_code=403, detail="无效的 API Key")
        return CurrentUser(username="api_user", role=role)

    if not authorization:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="缺少认证凭证",
            headers={"WWW-Authenticate": "Bearer"},
        )

    token_value = authorization[7:] if authorization.startswith("Bearer ") else authorization
    token_data = decode_token(token_value)
    return CurrentUser(username=token_data.username, role=token_data.role)
