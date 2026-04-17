from api import students
from api import teachers
from api import classes
from api import employment
from api import scores
from api import statistics
from api import login
from fastapi import FastAPI,Request
# from schemas.middleware import auth_middleware
from jose import jwt, JWTError
from fastapi.responses import JSONResponse
from schemas.Token import SECRET_KEY,ALGORITHM,WHITE_LIST
app = FastAPI(title='沃林学生管理系统',version='1.0.9')

@app.get('/')
async def root():
    return {'message': 'Hello World'}

@app.middleware("http")
async def auth_middleware(request: Request, call_next):
    path = request.url.path
    if path in WHITE_LIST or path.startswith("/static/"):
        return await call_next(request)

    token = request.headers.get("Authorization")
    if not token :
        return JSONResponse(status_code=401, content={"code": 401, "msg": "未授权"})
    if token.startswith("Bearer"):
        token = token[7:]
    else:
        pass
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            return JSONResponse(status_code=401, content={"code": 401, "msg": "无效凭证"})
        # 可把用户信息存入 request.state
        request.state.user_id = user_id
    except JWTError:
        return JSONResponse(status_code=401, content={"code": 401, "msg": "令牌无效或过期"})

    return await call_next(request)



# 添加中间件
# app.middleware("http")(auth_middleware)

# 导入子路由
# app.include_router(auth.auth_router)
app.include_router(login.login_router,prefix='/login',tags=['登入模块'])
app.include_router(students.stu_router,prefix='/students', tags=["学生模块"])
app.include_router(classes.cla_router,prefix='/classes', tags=["班级模块"])
app.include_router(teachers.teacher_router,prefix='/teachers', tags=["老师模块"])
app.include_router(scores.score_router,prefix='/scores', tags=["成绩模块"])
app.include_router(employment.router,prefix='/employment', tags=["就业信息模块"])
app.include_router(statistics.statistics_router,prefix='/statistics', tags=["统计分析模块"])

if __name__ == '__main__':
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000,reload=True)
