from database import get_db
from fastapi import APIRouter, Depends, Form
from fastapi.security import OAuth2PasswordRequestForm
from services.login_service import user_login, user_register
from dtos.login import LoginRespond, LoginRegistration, RegisterRespond
from datetime import timedelta
from dtos.token import create_access_token, ACCESS_TOKEN_EXPIRE_MINUTES

login_router = APIRouter()


@login_router.post("/login", response_model=LoginRespond, summary='登录')
async def login(
        form_data: OAuth2PasswordRequestForm = Depends(),
        db=Depends(get_db)):
    """
    OAuth2 标准登录接口，使用 application/x-www-form-urlencoded 提交 username 和 password。
    返回标准 OAuth2 token 响应格式，Swagger UI 可直接使用 Authorize 功能。
    """
    result = user_login(db, form_data.username, form_data.password)
    if result:
        access_token = create_access_token(
            data={"sub": form_data.username},
            expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        )
        return {
            'code': 200, 'message': '登入成功',
            'data': [form_data.username],
            'access_token': access_token, 'token_type': 'bearer'
        }
    else:
        return {
            'code': 400, 'message': '登入失败，账号或密码错误',
            'data': None, 'access_token': None, 'token_type': 'bearer'
        }


@login_router.post("/register", response_model=RegisterRespond, summary='注册')
async def register(user: LoginRegistration, db=Depends(get_db)):
    result = user_register(db, user)
    if result:
        return {'code': 200, 'message': '注册成功', 'data': result}
    else:
        return {'code': 400, 'message': '注册失败', 'data': result}
