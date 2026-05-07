"""
自定义 OAuth2 认证方案：同时支持 API Key 和 JWT Token
"""
from fastapi.security import OAuth2PasswordBearer
from fastapi import Request, HTTPException
from fastapi.security.utils import get_authorization_scheme_param
from typing import Optional
from dtos.token import CurrentUser, decode_token


class OAuth2PasswordBearerWithAPIKey(OAuth2PasswordBearer):
    """
    自定义 OAuth2 认证：同时支持 API Key 和 JWT Token
    - 优先检查 X-API-Key header
    - 没有 API Key 则检查 Authorization: Bearer <token>
    """

    def __init__(self, tokenUrl: str, scopes: dict = None, auto_error: bool = True):
        super().__init__(tokenUrl=tokenUrl, scopes=scopes or {}, auto_error=auto_error)

    async def __call__(self, request: Request) -> Optional[str]:
        # 优先检查 API Key
        api_key = (
            request.headers.get("X-API-Key") or
            request.headers.get("x-api-key") or
            request.headers.get("api-key") or
            request.query_params.get("api_key") or
            request.query_params.get("api-key")
        )

        if api_key:
            # API Key 认证成功，返回一个占位符 token
            # 实际认证逻辑在 combined_auth 中处理
            if api_key.startswith("wolin_t_"):
                request.state.auth_role = "teacher"
                request.state.auth_type = "api_key"
            elif api_key.startswith("wolin_s_"):
                request.state.auth_role = "student"
                request.state.auth_type = "api_key"
            else:
                raise HTTPException(status_code=403, detail="无效的 API Key")
            return f"api_key:{api_key}"

        # 没有 API Key，检查 Bearer Token
        authorization: str = request.headers.get("Authorization")
        if authorization:
            scheme, param = get_authorization_scheme_param(authorization)
            if scheme.lower() == "bearer":
                request.state.auth_type = "bearer"
                return param

        # 都没有
        if self.auto_error:
            raise HTTPException(
                status_code=401,
                detail="缺少认证凭证",
                headers={"WWW-Authenticate": "Bearer"}
            )
        return None


# 创建实例
oauth2_with_api_key = OAuth2PasswordBearerWithAPIKey(
    tokenUrl="/login/login",
    scopes={"student": "学生权限", "teacher": "老师权限"}
)


def combined_auth(token: str = None) -> CurrentUser:
    """
    组合认证依赖：根据请求状态返回当前用户
    由 oauth2_with_api_key 填充 request.state
    """
    from fastapi import Request

    def inner(request: Request) -> CurrentUser:
        auth_type = getattr(request.state, 'auth_type', None)

        if auth_type == "api_key":
            role = getattr(request.state, 'auth_role', None)
            if role:
                return CurrentUser(username="api_user", role=role)
            raise HTTPException(status_code=403, detail="API Key 认证失败")

        if auth_type == "bearer" and token:
            token_data = decode_token(token)
            return CurrentUser(username=token_data.username, role=token_data.role)

        raise HTTPException(status_code=401, detail="缺少认证凭证")

    return inner
