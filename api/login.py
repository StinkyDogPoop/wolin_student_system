from database import get_db
from fastapi import APIRouter,Depends,Form
from dao.login import user_login,user_register
from schemas.login import LoginRespond,LoginRegistration,RegisterRespond
from datetime import datetime, timedelta
from schemas.Token import create_access_token,ACCESS_TOKEN_EXPIRE_MINUTES


login_router = APIRouter()
@login_router.post("/login",response_model=LoginRespond,summary='登录')
async def login(username:str=Form(...,pattern=r"^[a-zA-Z][a-zA-Z0-9_]{3,15}$",description='请输入账号')
                ,password:str=Form(...,pattern=r"^[a-zA-Z][a-zA-Z0-9_]{3,15}$",description='请输入密码')
                ,db=Depends(get_db)):
    result=user_login(db,username,password)
    if result:
        access_token = create_access_token(
            data={"sub":username},
        expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES))
        return {'code':200,'message':'登入成功','data':[username],'access_token':access_token,'token_type':'bearer'}
    else:
        return {'code':400,'message':'登入失败，账号或密码错误','data':None,'access_token':None,'token_type':'bearer'}
@login_router.post("/register",response_model=RegisterRespond,summary='注册')
async def register(user:LoginRegistration,db=Depends(get_db)):
    result=user_register(db,user)
    if result:
        return {'code': 200, 'message': '注册成功', 'data': result}
    else:
        return {'code': 400, 'message': '注册失败', 'data': result}