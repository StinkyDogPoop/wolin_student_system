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

# OAuth2 密码模式安全方案 - 用于 Swagger 文档
oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/login/login",
    scopes={
        "student": "学生权限",
        "teacher": "老师权限"
    }
)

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


def get_current_user(token: str = Depends(oauth2_scheme)) -> CurrentUser:
    """OAuth2 认证依赖：解析 Token 并返回当前用户"""
    token_data = decode_token(token)
    return CurrentUser(username=token_data.username, role=token_data.role)


def get_current_user_with_api_key(
    authorization: str = Header(None, alias="Authorization"),
    x_api_key: str = Header(None, alias="X-API-Key")
) -> CurrentUser:
    """
    支持 JWT Token 和 API Key 的认证依赖
    - JWT Token: Authorization: Bearer <token>
    - API Key: X-API-Key: <api_key>
    """
    api_key = x_api_key

    if api_key:
        # 验证 API Key
        if api_key.startswith("wolin_t_"):
            role = "teacher"
        elif api_key.startswith("wolin_s_"):
            role = "student"
        else:
            raise HTTPException(
                status_code=403,
                detail="无效的 API Key"
            )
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


def require_teacher(current_user: CurrentUser = Depends(get_current_user_with_api_key)) -> CurrentUser:
    """权限依赖：仅允许老师访问"""
    if current_user.role != "teacher":
        raise HTTPException(
            status_code=403,
            detail="权限不足，仅老师可访问此功能"
        )
    return current_user


def require_permission(permission: str):
    """权限依赖工厂：检查特定权限"""
    def permission_checker(current_user: CurrentUser = Depends(get_current_user_with_api_key)):
        # 老师拥有所有权限
        if current_user.role == "teacher":
            return current_user
        
        # 学生权限映射
        student_permissions = {
            "query": ["students", "scores", "employment", "classes", "teachers", "ai/chat", "ai/image"],
            "ai_chat": ["ai/chat"],
            "ai_image": ["ai/image"],
        }
        
        if permission == "query" and current_user.role == "student":
            return current_user
        
        raise HTTPException(
            status_code=403,
            detail=f"权限不足：{permission}"
        )
    return permission_checker
