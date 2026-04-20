from controllers import student_controller
from controllers import teacher_controller
from controllers import class_controller
from controllers import employment_controller
from controllers import score_controller
from controllers import statistics_controller
from controllers import login_controller
from controllers import ai_controller
from fastapi import FastAPI, Depends, Request
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from dtos.token import get_current_user, WHITE_LIST
from utils.logger import get_logger, RequestLogger
import os

# 加载 .env 环境变量
try:
    from dotenv import load_dotenv
    load_dotenv()
    print("[OK] 环境变量加载成功")
except ImportError:
    print("[WARNING] python-dotenv 未安装，将使用系统环境变量")

# 检查必要的环境变量
if not os.getenv('DASHSCOPE_API_KEY'):
    print("[WARNING] DASHSCOPE_API_KEY 未配置，AI画图功能将不可用")
if not os.getenv('DEEPSEEK_API_KEY'):
    print("[WARNING] DEEPSEEK_API_KEY 未配置，DeepSeek AI功能将不可用")

# 初始化日志
logger = get_logger('main')

app = FastAPI(title='沃林学生管理系统', version='1.1.0')

# 获取前端目录的绝对路径
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(BASE_DIR, 'Frontend')


# ==================== 前端页面路由 ====================
@app.get('/frontend', tags=['前端目录'])
async def frontend_index():
    """前端首页"""
    return FileResponse(os.path.join(FRONTEND_DIR, 'index.html'))


@app.get('/frontend/', tags=['前端目录'])
async def frontend_index_slash():
    """前端首页（带斜杠）"""
    return FileResponse(os.path.join(FRONTEND_DIR, 'index.html'))


@app.get('/frontend/css/{file_path:path}', tags=['前端目录'])
async def frontend_css(file_path: str):
    """前端CSS样式"""
    return FileResponse(os.path.join(FRONTEND_DIR, 'css', file_path))


@app.get('/frontend/js/{file_path:path}', tags=['前端目录'])
async def frontend_js(file_path: str):
    """前端JS脚本"""
    return FileResponse(os.path.join(FRONTEND_DIR, 'js', file_path))


# 更新白名单，允许访问前端页面和静态资源
WHITE_LIST.extend([
    '/frontend', '/frontend/', '/frontend/index.html',
    '/frontend/css/style.css',
    '/frontend/js/config.js', '/frontend/js/api.js', '/frontend/js/app.js'
])


# ==================== 全局异常处理器 ====================
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """全局异常处理器 - 捕获所有未处理的异常"""
    import traceback
    tb = traceback.format_exc()

    # 记录错误日志
    logger.error(f"全局异常 - 路径: {request.url.path}, 错误: {str(exc)}\n{tb}")

    # 发送错误邮件
    try:
        from services.email_service import send_error_report
        send_error_report(f"API路径: {request.url.path}\n{str(exc)}", tb)
    except Exception as email_err:
        logger.error(f"发送错误邮件失败: {str(email_err)}")

    return JSONResponse(
        status_code=500,
        content={"code": 500, "msg": f"服务器内部错误: {str(exc)}"}
    )


# ==================== 日志中间件 ====================
@app.middleware("http")
async def log_middleware(request: Request, call_next):
    """日志中间件 - 记录所有请求和响应"""
    import time

    # 请求信息
    request_info = {
        'method': request.method,
        'path': request.url.path,
        'client_ip': request.client.host if request.client else 'unknown',
        'user': getattr(request.state, 'user_id', '匿名')
    }

    # 记录请求开始
    logger.info(f"请求开始: {request.method} {request.url.path}")

    # 计时
    start_time = time.time()

    # 处理请求
    response = await call_next(request)

    # 计算耗时
    duration = (time.time() - start_time) * 1000

    # 记录响应
    response_info = {
        'status_code': response.status_code,
        'duration': duration
    }
    RequestLogger.log_request(request_info, response_info)

    logger.info(f"请求结束: {request.method} {request.url.path} - {response.status_code} - {duration:.2f}ms")

    return response


# ==================== 全局认证中间件 ====================
@app.middleware("http")
async def auth_middleware(request: Request, call_next):
    """
    全局认证中间件：白名单路径直接放行，其余路径校验 Bearer Token。
    配合 OAuth2PasswordBearer，Swagger UI 会显示 "Authorize" 按钮。
    """
    path = request.url.path

    # 前端页面和静态资源白名单
    frontend_whitelist = [
        '/frontend', '/frontend/', '/frontend/index.html',
        '/frontend/css/', '/frontend/js/'
    ]
    is_frontend = any(path.startswith(p) for p in frontend_whitelist)

    if path in WHITE_LIST or path.startswith("/static/") or is_frontend:
        return await call_next(request)

    token = request.headers.get("Authorization")
    if not token:
        return JSONResponse(
            status_code=401,
            content={"code": 401, "msg": "未授权，请先登录"}
        )
    # 提取 Bearer 后的 token
    if token.startswith("Bearer "):
        token_value = token[7:]
    else:
        token_value = token

    from jose import jwt, JWTError
    from dtos.token import SECRET_KEY, ALGORITHM
    try:
        payload = jwt.decode(token_value, SECRET_KEY, algorithms=[ALGORITHM])
        user_id: str = payload.get("sub")
        if user_id is None:
            return JSONResponse(
                status_code=401,
                content={"code": 401, "msg": "无效凭证"}
            )
        # 将用户信息存入 request.state 供后续使用
        request.state.user_id = user_id
    except JWTError:
        return JSONResponse(
            status_code=401,
            content={"code": 401, "msg": "令牌无效或过期"}
        )

    return await call_next(request)


@app.get('/')
async def root():
    return {'message': 'Hello World'}


# ==================== 路由注册 ====================
# 登录/注册路由：不需要认证（由中间件白名单控制）
app.include_router(login_controller.login_router, prefix='/login', tags=['登入模块'])

# 以下路由需要认证：通过全局 dependencies 挂载 OAuth2 依赖
# 这样 Swagger UI 会显示锁图标和 Authorize 按钮
app.include_router(
    student_controller.stu_router,
    prefix='/students',
    tags=["学生模块"],
    dependencies=[Depends(get_current_user)]
)
app.include_router(
    class_controller.cla_router,
    prefix='/classes',
    tags=["班级模块"],
    dependencies=[Depends(get_current_user)]
)
app.include_router(
    teacher_controller.teacher_router,
    prefix='/teachers',
    tags=["老师模块"],
    dependencies=[Depends(get_current_user)]
)
app.include_router(
    score_controller.score_router,
    prefix='/scores',
    tags=["成绩模块"],
    dependencies=[Depends(get_current_user)]
)
app.include_router(
    employment_controller.router,
    prefix='/employment',
    tags=["就业信息模块"],
    dependencies=[Depends(get_current_user)]
)
app.include_router(
    statistics_controller.statistics_router,
    prefix='/statistics',
    tags=["统计分析模块"],
    dependencies=[Depends(get_current_user)]
)

# AI问答路由（需要认证）
app.include_router(
    ai_controller.ai_router,
    prefix='/ai',
    tags=["AI问答模块"],
    dependencies=[Depends(get_current_user)]
)

if __name__ == '__main__':
    import uvicorn
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
