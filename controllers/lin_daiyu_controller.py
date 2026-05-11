"""
学生助手Agent控制器
普通（非流式）响应，支持多媒体输入，支持多角色切换
"""

from typing import Optional, List
from fastapi import APIRouter, Query, Depends, UploadFile, File, Form
from fastapi.responses import JSONResponse

from services.lin_daiyu_service import lin_daiyu_service
from services.file_storage_service import file_storage_service
from security import require_auth_or_api_key
from dtos.token import CurrentUser
from config.personas import list_personas
from utils.logger import get_logger

logger = get_logger(__name__)
lin_daiyu_router = APIRouter()


# ==================== 旧端点（向后兼容） ====================

@lin_daiyu_router.get("/lin-daiyu", summary="学生助手聊天（文本）- 旧路径")
async def lin_daiyu_chat(
    message: str = Query(..., description='用户输入'),
    session_id: str = Query(None, description='会话ID'),
    persona: str = Query("lin_daiyu", description='角色选择（lin_daiyu / gentle_sister）'),
    current_user: CurrentUser = Depends(require_auth_or_api_key)
):
    """
    学生助手聊天接口 - 普通响应，支持图像返回（旧路径，向后兼容）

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
            user_role=current_user.role,
            persona=persona,
        )

        return JSONResponse(content={
            "code": 200,
            "content": content,
            "emotion": emotion,
            "images": images
        })

    except Exception as e:
        logger.error(f"学生助手聊天错误: {str(e)}")
        return JSONResponse(
            status_code=500,
            content={"code": 500, "message": str(e)}
        )


@lin_daiyu_router.post("/lin-daiyu/chat-with-media", summary="学生助手聊天（多媒体）- 旧路径")
async def lin_daiyu_chat_with_media(
    message: str = Form(..., description='用户输入'),
    session_id: str = Form(None, description='会话ID'),
    persona: str = Form("lin_daiyu", description='角色选择（lin_daiyu / gentle_sister）'),
    files: List[UploadFile] = File(default=[], description='上传的文件（图片、视频、音频、文档）'),
    current_user: CurrentUser = Depends(require_auth_or_api_key)
):
    """
    学生助手聊天接口 - 支持多媒体输入（旧路径，向后兼容）

    支持的文件类型：
    - 图片：jpg, jpeg, png, gif, bmp, webp (最大10MB)
    - 视频：mp4, avi, mov, mkv (最大100MB)
    - 音频：mp3, wav, m4a, ogg (最大50MB)
    - 文档：txt, pdf, doc, docx, md (最大20MB)
    """
    try:
        parsed_media = []
        uploaded_files = []

        for file in files:
            try:
                content = await file.read()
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

        content, emotion, images = lin_daiyu_service.chat_with_media(
            user_input=message,
            user_id=current_user.username,
            session_id=session_id,
            uploaded_files=uploaded_files,
            user_role=current_user.role,
            persona=persona,
        )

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
        logger.error(f"学生助手多媒体聊天错误: {str(e)}")
        return JSONResponse(
            status_code=500,
            content={"code": 500, "message": str(e)}
        )


# ==================== 新端点（规范路径） ====================

@lin_daiyu_router.get("/student-assistant/chat", summary="学生助手聊天（文本）")
async def student_assistant_chat(
    message: str = Query(..., description='用户输入'),
    session_id: str = Query(None, description='会话ID'),
    persona: str = Query("lin_daiyu", description='角色选择（lin_daiyu / gentle_sister）'),
    current_user: CurrentUser = Depends(require_auth_or_api_key)
):
    """学生助手聊天接口 - 新规范路径"""
    return await lin_daiyu_chat(message, session_id, persona, current_user)


@lin_daiyu_router.post("/student-assistant/chat-with-media", summary="学生助手聊天（多媒体）")
async def student_assistant_chat_with_media(
    message: str = Form(..., description='用户输入'),
    session_id: str = Form(None, description='会话ID'),
    persona: str = Form("lin_daiyu", description='角色选择（lin_daiyu / gentle_sister）'),
    files: List[UploadFile] = File(default=[], description='上传的文件'),
    current_user: CurrentUser = Depends(require_auth_or_api_key)
):
    """学生助手聊天接口 - 支持多媒体输入（新规范路径）"""
    return await lin_daiyu_chat_with_media(message, session_id, persona, files, current_user)


@lin_daiyu_router.get("/student-assistant/personas", summary="获取可用角色列表")
async def get_personas(
    current_user: CurrentUser = Depends(require_auth_or_api_key)
):
    """
    获取所有可用的学生助手角色列表（供前端渲染角色选择器）

    返回:
        - personas: [{key, name, avatar, welcome, placeholder}, ...]
    """
    try:
        personas = list_personas()
        return JSONResponse(content={
            "code": 200,
            "personas": personas
        })
    except Exception as e:
        logger.error(f"获取角色列表错误: {str(e)}")
        return JSONResponse(
            status_code=500,
            content={"code": 500, "message": str(e)}
        )
