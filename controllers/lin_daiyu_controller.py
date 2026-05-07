"""
林黛玉Agent控制器
普通（非流式）响应
"""

from fastapi import APIRouter, Query, Depends
from fastapi.responses import JSONResponse

from services.lin_daiyu_service import lin_daiyu_service
from security import require_auth_or_api_key
from dtos.token import CurrentUser
from utils.logger import get_logger

logger = get_logger(__name__)
lin_daiyu_router = APIRouter()


@lin_daiyu_router.get("/lin-daiyu/chat", summary="林黛玉聊天")
async def lin_daiyu_chat(
    message: str = Query(..., description='用户输入'),
    session_id: str = Query(None, description='会话ID'),
    current_user: CurrentUser = Depends(require_auth_or_api_key)
):
    """
    林黛玉聊天接口 - 普通响应，支持图像返回
    
    返回:
        - code: 状态码
        - content: 回复内容
        - emotion: 情绪类型
        - images: 图片列表 [{"url": "...", "prompt": "..."}]
    """
    try:
        content, emotion, images = lin_daiyu_service.chat(
            user_input=message,
            user_id=current_user.username,
            session_id=session_id
        )
        
        return JSONResponse(content={
            "code": 200,
            "content": content,
            "emotion": emotion,
            "images": images
        })
        
    except Exception as e:
        logger.error(f"林黛玉聊天错误: {str(e)}")
        return JSONResponse(
            status_code=500,
            content={"code": 500, "message": str(e)}
        )
