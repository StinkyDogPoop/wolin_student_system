from controllers import student_controller
from controllers import teacher_controller
from controllers import class_controller
from controllers import employment_controller
from controllers import score_controller
from controllers import statistics_controller
from controllers import login_controller
from controllers import ai_controller
from controllers import ai_rag_controller
from controllers import lin_daiyu_controller
from controllers import teaching_controller
from controllers import rag_kb_controller
from controllers import file_controller
from controllers import unified_chat_controller
from services.ai.text2sql_router import ai_sql_router
from fastapi import FastAPI, Depends, Request, Security
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from security import oauth2_scheme
from dtos.token import get_current_user_with_api_key, WHITE_LIST, CurrentUser
from utils.logger import get_logger, RequestLogger
import os

# 初始化日志
logger = get_logger('main')

app = FastAPI(
    title='沃林学生管理系统',
    version='2.0.0',
    description='''
## 认证方式

本系统支持两种认证方式：

### 1. JWT Token (Bearer Token)
登录后获取 Token，在请求头中添加：
```
Authorization: Bearer <your_token>
```

### 2. API Key
获取 API Key 后，在请求头中添加：
```
X-API-Key: <your_api_key>
```
- 老师 API Key: `wolin_t_` 开头
- 学生 API Key: `wolin_s_` 开头

### 3. OAuth2 Password 模式
在 Swagger 文档中使用 "Authorize" 按钮进行认证。
''',
    openapi_tags=[
        {"name": "登入模块", "description": "登录、注册、获取API Key"},
        {"name": "学生模块", "description": "学生信息管理"},
        {"name": "老师模块", "description": "老师信息管理"},
        {"name": "班级模块", "description": "班级信息管理"},
        {"name": "成绩模块", "description": "学生成绩管理"},
        {"name": "就业信息模块", "description": "学生就业信息管理"},
        {"name": "统计分析模块", "description": "数据统计分析"},
        {"name": "AI问答模块", "description": "AI智能问答和图片生成"},
        {"name": "前端目录", "description": "前端静态资源"},
    ],
    docs_url="/docs",
    redoc_url="/redoc",
)

# 获取前端目录的绝对路径
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.join(BASE_DIR, 'Frontend')
VUE_DIR = os.path.join(BASE_DIR, 'Frontend', 'vue')
PNG_DIR = os.path.join(BASE_DIR, 'png')
CHARTS_DIR = os.path.join(BASE_DIR, 'static', 'charts')
os.makedirs(CHARTS_DIR, exist_ok=True)


# ==================== 旧版前端已弃用，重定向到 Vue 版本 ====================
@app.get('/frontend', tags=['前端目录'])
@app.get('/frontend/', tags=['前端目录'])
async def frontend_redirect():
    """旧版前端已弃用，重定向到 Vue 3 版本"""
    from fastapi.responses import RedirectResponse
    return RedirectResponse(url='/frontend/v2')


# ==================== 前端页面路由（Vue 3 版本） ====================
@app.get('/frontend/v2', tags=['前端目录'])
async def frontend_vue_index():
    """Vue 3 前端首页"""
    return FileResponse(os.path.join(VUE_DIR, 'index.html'))


@app.get('/frontend/v2/', tags=['前端目录'])
async def frontend_vue_index_slash():
    """Vue 3 前端首页（带斜杠）"""
    return FileResponse(os.path.join(VUE_DIR, 'index.html'))


@app.get('/frontend/v2/js/{file_path:path}', tags=['前端目录'])
async def frontend_vue_js(file_path: str):
    """Vue 3 前端 JS 脚本"""
    return FileResponse(os.path.join(VUE_DIR, 'js', file_path))


# 挂载头像静态资源目录
app.mount("/static/avatars", StaticFiles(directory=PNG_DIR), name="avatars")
# 挂载图表静态资源目录
app.mount("/static/charts", StaticFiles(directory=CHARTS_DIR), name="charts")

# 更新白名单
WHITE_LIST.extend([
    '/frontend', '/frontend/',
    '/frontend/v2', '/frontend/v2/',
])


# ==================== 全局异常处理器 ====================
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    """全局异常处理器 - 捕获所有未处理的异常，收集详细错误信息"""
    import traceback
    tb = traceback.format_exc()
    error_type = type(exc).__name__

    # 构建详细的错误信息
    error_details = f"""
{'='*60}
全局异常捕获
{'='*60}
请求方法: {request.method}
请求路径: {request.url.path}
客户端IP: {request.client.host if request.client else 'unknown'}
用户: {getattr(request.state, 'user_id', '匿名')}
错误类型: {error_type}
错误信息: {str(exc)}
{'='*60}
完整堆栈跟踪:
{tb}
{'='*60}
"""
    # 记录详细错误日志
    logger.error(error_details)

    # 发送错误邮件
    try:
        from services.email_service import send_error_report
        subject = f"[{error_type}] API异常: {request.url.path}"
        send_error_report(subject, error_details)
    except Exception as email_err:
        logger.error(f"发送错误邮件失败: {str(email_err)}")

    return JSONResponse(
        status_code=500,
        content={
            "code": 500,
            "msg": f"服务器内部错误: {str(exc)}",
            "error_type": error_type,
            "request_path": request.url.path
        }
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
    全局认证中间件：
    - 白名单路径直接放行
    - 其余路径由路由层的 Depends(get_current_user_with_api_key) 处理认证
    """
    path = request.url.path

    # 前端页面和静态资源白名单
    frontend_whitelist = [
        '/frontend', '/frontend/',
        '/frontend/v2', '/frontend/v2/', '/frontend/v2/js/',
    ]
    is_frontend = any(path.startswith(p) for p in frontend_whitelist)

    if path in WHITE_LIST or path.startswith("/static/") or path.startswith("/api/files/download/") or is_frontend:
        return await call_next(request)

    # 其他路径放行，由路由层的认证依赖处理
    return await call_next(request)


@app.get('/')
async def root():
    return {'message': 'Hello World'}


# ==================== 组合认证依赖 ====================
def combined_auth(
    request: Request,
    token: str = Security(oauth2_scheme, scopes=[])
) -> CurrentUser:
    """
    组合认证依赖：同时支持 JWT Token 和 API Key
    用于 Swagger 显示锁图标，同时支持 API Key 认证
    优先级：API Key > JWT Token
    """
    from fastapi import HTTPException

    # 优先检查 API Key (header 或 query params)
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

    # 没有 API Key，使用 JWT Token（由 Security(oauth2_scheme) 提供）
    from dtos.token import decode_token
    token_data = decode_token(token)
    return CurrentUser(username=token_data.username, role=token_data.role)


# ==================== 应用启动初始化 ====================
@app.on_event("startup")
async def startup_event():
    """应用启动时执行的初始化任务"""
    ensure_career_knowledge_base()
    logger.info("[启动] 求职指导知识库初始化完成")


def ensure_career_knowledge_base():
    """确保求职指导知识库存在（MySQL记录 + Milvus集合）"""
    from database import SessionLocal
    from models.knowledge_base import KnowledgeBase
    from repositories.vector_db import VectorDatabase

    CAREER_KB_ID = "career_guidance"
    CHUNKS_COLL = "kb_career_guidance_file_chunks"
    QA_COLL = "kb_career_guidance_qa_pairs"

    db = SessionLocal()
    try:
        # 1. 确保 MySQL 记录存在
        existing = db.query(KnowledgeBase).filter(
            KnowledgeBase.kb_id == CAREER_KB_ID
        ).first()

        if not existing:
            kb = KnowledgeBase(
                kb_id=CAREER_KB_ID,
                name="求职指导",
                domain="职业发展",
                description="简历优化、面试技巧、STAR法则、行业面试题库等求职相关资料",
                chunk_size=1200,
                chunk_overlap=120,
                chunk_method="recursive",
                enable_hybrid=1,
                created_by="system",
            )
            db.add(kb)
            db.commit()
            db.refresh(kb)
            logger.info(f"[求职KB] MySQL记录创建成功: kb_id={CAREER_KB_ID}")
    except Exception as e:
        db.rollback()
        logger.error(f"[求职KB] MySQL初始化失败: {e}")
    finally:
        db.close()

    # 2. 确保 Milvus 集合与索引存在（独立于MySQL，兼容新建/重建Milvus的场景）
    try:
        vdb = VectorDatabase()
        vdb.ensure_file_chunk_collection(CHUNKS_COLL, with_sparse=True)
        vdb.ensure_qa_collection(QA_COLL, with_sparse=True)
        vdb.ensure_hybrid_indexes(CHUNKS_COLL)
        vdb.ensure_hybrid_indexes(QA_COLL)
        logger.info(f"[求职KB] Milvus集合与索引就绪: {CHUNKS_COLL}, {QA_COLL}")
    except Exception as e:
        logger.error(f"[求职KB] Milvus初始化失败: {e}")


# ==================== 路由注册 ====================
# 登录/注册路由：不需要认证（由中间件白名单控制）
app.include_router(login_controller.login_router, prefix='/login', tags=['登入模块'])

# 以下路由通过各 controller 内部的 require_auth_or_api_key 依赖进行认证
# 支持 JWT Token (OAuth2) 和 API Key 两种认证方式
app.include_router(student_controller.stu_router, prefix='/students', tags=["学生模块"])
app.include_router(class_controller.cla_router, prefix='/classes', tags=["班级模块"])
app.include_router(teacher_controller.teacher_router, prefix='/teachers', tags=["老师模块"])
app.include_router(score_controller.score_router, prefix='/scores', tags=["成绩模块"])
app.include_router(employment_controller.router, prefix='/employment', tags=["就业信息模块"])
app.include_router(statistics_controller.statistics_router, prefix='/statistics', tags=["统计分析模块"])
app.include_router(ai_controller.ai_router, prefix='/ai', tags=["AI问答模块"])
app.include_router(ai_sql_router, prefix='/ai', tags=["AI问答模块"])
app.include_router(ai_rag_controller.rag_router, prefix='/ai', tags=["AI问答模块"])
app.include_router(lin_daiyu_controller.lin_daiyu_router, prefix='/ai', tags=["学生助手Agent模块"])
app.include_router(teaching_controller.teaching_router, prefix='/ai', tags=["教学助手模块"])
app.include_router(unified_chat_controller.unified_router, prefix='/ai', tags=["AI问答模块"])
app.include_router(rag_kb_controller.rag_kb_router, prefix='/ai', tags=["知识库管理模块"])
app.include_router(file_controller.file_router, tags=["文件管理模块"])



if __name__ == '__main__':
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
