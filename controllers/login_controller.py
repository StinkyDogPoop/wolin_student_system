from database import get_db
from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm
from services.login_service import user_login, user_register, generate_user_api_key
from dtos.login import (
    LoginRespond, LoginRegistration, RegisterRespond,
    ApiKeyRespond, UserInfo, LoginRequest
)
from dtos.token import create_access_token, ACCESS_TOKEN_EXPIRE_MINUTES, get_current_user_with_api_key, CurrentUser
from datetime import timedelta

login_router = APIRouter()


@login_router.post("/login", response_model=LoginRespond, summary='登录')
async def login(
        form_data: OAuth2PasswordRequestForm = Depends(),
        db=Depends(get_db)):
    """
    OAuth2 标准登录接口
    返回 JWT Token 和用户身份信息
    """
    user_info = user_login(db, form_data.username, form_data.password)
    if user_info:
        # Token 包含用户名和角色
        access_token = create_access_token(
            data={
                "sub": user_info['username'],
                "role": user_info['role'],
                "name": user_info['name']
            },
            expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        )
        return {
            'code': 200,
            'message': '登入成功',
            'data': {
                'username': user_info['username'],
                'name': user_info['name'],
                'role': user_info['role'],
                'phone': user_info['phone']
            },
            'access_token': access_token,
            'token_type': 'bearer'
        }
    else:
        return {
            'code': 400,
            'message': '登入失败，账号或密码错误',
            'data': None,
            'access_token': None,
            'token_type': 'bearer'
        }


@login_router.post("/register", response_model=RegisterRespond, summary='注册')
async def register(user: LoginRegistration, db=Depends(get_db)):
    """
    用户注册接口
    自动根据 name + phone 在老师表中匹配结果确定身份（teacher/student）
    """
    result = user_register(db, user)
    if result and result.get('success'):
        return {
            'code': 200,
            'message': f"注册成功，身份为：{result['user']['role']}",
            'data': result['user']
        }
    else:
        msg = result.get('message', '注册失败') if result else '注册失败'
        return {
            'code': 400,
            'message': msg,
            'data': None
        }


@login_router.post("/api_key", response_model=ApiKeyRespond, summary='生成API Key')
async def create_api_key(
        db=Depends(get_db),
        current_user: CurrentUser = Depends(get_current_user_with_api_key)):
    """
    生成用户专属 API Key
    - 老师：完整权限（查询、增删改、全部AI功能）
    - 学生：受限权限（查询、AI问答、AI生图）
    """
    api_key = generate_user_api_key(db, current_user.username)
    if api_key:
        role_desc = "完整权限" if current_user.role == "teacher" else "受限权限（查询、AI问答、AI生图）"
        return {
            'code': 200,
            'message': f"API Key 生成成功，身份：{current_user.role}，权限：{role_desc}",
            'api_key': api_key,
            'data': {
                'role': current_user.role,
                'permissions': 'all' if current_user.role == "teacher" else 'query, ai_chat, ai_image'
            }
        }
    else:
        return {
            'code': 400,
            'message': 'API Key 生成失败',
            'api_key': None,
            'data': None
        }
