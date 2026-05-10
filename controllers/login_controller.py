from typing import Optional
from database import get_db
from fastapi import APIRouter, Depends, Form
from services.login_service import user_login, user_register
from dtos.login import (
    LoginRespond, LoginRegistration, RegisterRespond,
    UserInfo, LoginRequest
)
from dtos.token import create_access_token, ACCESS_TOKEN_EXPIRE_MINUTES
from datetime import timedelta

login_router = APIRouter()


@login_router.post("/login", response_model=LoginRespond, summary='登录')
async def login(
        username: str = Form(...),
        password: str = Form(...),
        grant_type: Optional[str] = Form(None, pattern="password"),
        scope: str = Form(""),
        client_id: Optional[str] = Form(None),
        client_secret: Optional[str] = Form(None),
        db=Depends(get_db)):
    """
    OAuth2 标准登录接口
    返回 JWT Token 和用户身份信息
    """
    result = user_login(db, username, password)
    if result['success']:
        user_info = result['user']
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
    elif result['error'] == 'locked':
        return {
            'code': 423,
            'message': f"账户已被锁定，请于 {result['remaining_minutes']} 分钟后重试",
            'data': {
                'locked': True,
                'remaining_minutes': result['remaining_minutes']
            },
            'access_token': None,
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

