"""
认证模块：同时支持 API Key 和 JWT Token
"""
from fastapi import Request, HTTPException, Security, Depends
from fastapi.security import OAuth2PasswordBearer
from typing import Optional
from dtos.token import CurrentUser, decode_token


# OAuth2 方案 - auto_error=False 允许没有 Authorization header 时返回 None
oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/login/login",
    scopes={"student": "学生权限", "teacher": "老师权限"},
    auto_error=False  # 关键：设为 False 后，没有 token 不会自动抛出 401
)


def require_auth_or_api_key(
    request: Request,
    token: Optional[str] = Security(oauth2_scheme, scopes=[])
) -> CurrentUser:
    """
    支持 JWT Token 和 API Key 的认证依赖
    优先级：API Key > JWT Token
    - API Key: X-API-Key: <api_key>
    - Bearer Token: Authorization: Bearer <token>
    """
    # 优先检查 API Key
    api_key = (
        request.headers.get("X-API-Key") or
        request.headers.get("x-api-key") or
        request.headers.get("api-key") or
        request.query_params.get("api_key") or
        request.query_params.get("api-key")
    )

    if api_key:
        if api_key.startswith("wolin_t_"):
            return CurrentUser(username="api_user", role="teacher")
        elif api_key.startswith("wolin_s_"):
            return CurrentUser(username="api_user", role="student")
        else:
            raise HTTPException(status_code=403, detail="无效的 API Key")

    # 没有 API Key，检查 Bearer Token
    if token:
        token_data = decode_token(token)
        return CurrentUser(username=token_data.username, role=token_data.role)

    # 都没有
    raise HTTPException(
        status_code=401,
        detail="缺少认证凭证，请使用 X-API-Key 或 Authorization: Bearer <token>",
        headers={"WWW-Authenticate": "Bearer"}
    )


def require_teacher(
    request: Request,
    token: Optional[str] = Security(oauth2_scheme, scopes=[])
) -> CurrentUser:
    """权限依赖：仅允许老师访问"""
    current_user = require_auth_or_api_key(request, token)

    if current_user.role != "teacher":
        raise HTTPException(
            status_code=403,
            detail="权限不足，仅老师可访问此功能"
        )
    return current_user
