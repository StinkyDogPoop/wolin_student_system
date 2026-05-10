"""
林黛玉Agent控制器
普通（非流式）响应，支持多媒体输入
"""

from typing import Optional, List
from fastapi import APIRouter, Query, Depends, UploadFile, File, Form
from fastapi.responses import JSONResponse

from services.lin_daiyu_service import lin_daiyu_service
from services.file_storage_service import file_storage_service
from security import require_auth_or_api_key
from dtos.token import CurrentUser
from utils.logger import get_logger

logger = get_logger(__name__)
lin_daiyu_router = APIRouter()


@lin_daiyu_router.get("/lin-daiyu", summary="林黛玉聊天（文本）")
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
            session_id=session_id,
            user_role=current_user.role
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


@lin_daiyu_router.post("/lin-daiyu/chat-with-media", summary="林黛玉聊天（支持多媒体）")
async def lin_daiyu_chat_with_media(
    message: str = Form(..., description='用户输入'),
    session_id: str = Form(None, description='会话ID'),
    files: List[UploadFile] = File(default=[], description='上传的文件（图片、视频、音频、文档）'),
    current_user: CurrentUser = Depends(require_auth_or_api_key)
):
    """
    林黛玉聊天接口 - 支持多媒体输入
    
    支持的文件类型：
    - 图片：jpg, jpeg, png, gif, bmp, webp (最大10MB)
    - 视频：mp4, avi, mov, mkv (最大100MB)
    - 音频：mp3, wav, m4a, ogg (最大50MB)
    - 文档：txt, pdf, doc, docx, md (最大20MB)
    
    文件会被自动解析，转换为AI可理解的文本描述。
    
    返回:
        - code: 状态码
        - content: 回复内容
        - emotion: 情绪类型
        - images: 图片列表 [{"url": "...", "prompt": "..."}]
        - parsed_media: 已解析的多媒体内容摘要
    """
    try:
        parsed_media = []
        uploaded_files = []
        
        # 处理上传的文件
        for file in files:
            try:
                # 读取文件内容
                content = await file.read()
                
                # 保存文件
                file_info = file_storage_service.save_file(
                    file_content=content,
                    original_filename=file.filename,
                    user_id=current_user.username
                )
                uploaded_files.append(file_info)
                
                logger.info(f"文件上传成功: {file_info.original_name}, 类型: {file_info.file_type.value}")
                
            except ValueError as e:
                logger.warning(f"文件上传失败: {file.filename}, {str(e)}")
                parsed_media.append({
                    "file": file.filename,
                    "success": False,
                    "error": str(e)
                })
            except Exception as e:
                logger.error(f"文件处理异常: {file.filename}, {str(e)}")
                parsed_media.append({
                    "file": file.filename,
                    "success": False,
                    "error": "文件处理异常"
                })
        
        # 调用服务处理，包含文件信息
        content, emotion, images = lin_daiyu_service.chat_with_media(
            user_input=message,
            user_id=current_user.username,
            session_id=session_id,
            uploaded_files=uploaded_files,
            user_role=current_user.role
        )
        
        # 构建已解析媒体的摘要
        for file_info in uploaded_files:
            from services.file_storage_service import FileType
            file_type_display = {
                FileType.IMAGE: "图片",
                FileType.VIDEO: "视频",
                FileType.AUDIO: "音频",
                FileType.DOCUMENT: "文档"
            }.get(file_info.file_type, "未知")
            
            parsed_media.append({
                "file": file_info.original_name,
                "file_id": file_info.file_id,
                "type": file_type_display,
                "success": True
            })
        
        return JSONResponse(content={
            "code": 200,
            "content": content,
            "emotion": emotion,
            "images": images,
            "parsed_media": parsed_media
        })
        
    except Exception as e:
        logger.error(f"林黛玉多媒体聊天错误: {str(e)}")
        return JSONResponse(
            status_code=500,
            content={"code": 500, "message": str(e)}
        )
