"""
教学助手Agent控制器
提供文本对话和多媒体对话（含文件上传）两个端点，仅教师可用
"""

from typing import List, Optional
from fastapi import APIRouter, Query, Depends, UploadFile, File, Form
from fastapi.responses import JSONResponse

from services.teaching_service import teaching_service
from services.file_storage_service import file_storage_service
from security import require_teacher
from dtos.token import CurrentUser
from utils.logger import get_logger

logger = get_logger(__name__)
teaching_router = APIRouter()


@teaching_router.get("/teaching/chat", summary="教学助手对话（文本）")
async def teaching_chat(
    message: str = Query(..., description='用户输入'),
    session_id: str = Query(None, description='会话ID'),
    current_user: CurrentUser = Depends(require_teacher)
):
    """
    教学助手聊天接口 - 普通文本响应

    仅供教师使用。支持：
    - 备课支持（教案、教学大纲、PPT大纲、课堂案例）
    - 资源生成（练习题、互动游戏、板书设计）
    - 学情查询（学生数据、成绩分析、就业统计）
    - 行政辅助（家长信、班级通知、期末评语）
    - 批量数据导入（需先上传文件）

    返回:
        - code: 状态码
        - content: 回复内容
        - tool_calls: 使用的工具列表
    """
    try:
        reply, tool_calls, download_files, images = teaching_service.chat(
            user_input=message,
            user_id=current_user.username,
            session_id=session_id
        )

        return JSONResponse(content={
            "code": 200,
            "content": reply,
            "tool_calls": tool_calls,
            "download_files": download_files,
            "images": images
        })

    except Exception as e:
        logger.error(f"教学助手对话错误: {str(e)}")
        return JSONResponse(
            status_code=500,
            content={"code": 500, "message": str(e)}
        )


@teaching_router.post("/teaching/chat-with-media", summary="教学助手对话（支持文件上传）")
async def teaching_chat_with_media(
    message: str = Form(..., description='用户输入'),
    session_id: str = Form(None, description='会话ID'),
    files: List[UploadFile] = File(default=[], description='上传的文件（支持 Excel/CSV/图片/文档等）'),
    current_user: CurrentUser = Depends(require_teacher)
):
    """
    教学助手聊天接口 - 支持文件上传

    支持的文件类型：
    - 表格：xlsx, xls, csv（会自动解析为表格预览，供老师确认后批量导入数据库）
    - 图片：jpg, jpeg, png, gif, bmp, webp (最大10MB)
    - 视频：mp4, avi, mov, mkv (最大100MB)
    - 音频：mp3, wav, m4a, ogg (最大50MB)
    - 文档：txt, pdf, doc, docx, md (最大20MB)

    返回:
        - code: 状态码
        - content: 回复内容
        - tool_calls: 使用的工具列表
        - parsed_files: 已解析的文件信息
    """
    try:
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
                logger.info(f"[Teaching] 文件上传成功: {file_info.original_name}")

            except ValueError as e:
                logger.warning(f"[Teaching] 文件上传失败: {file.filename}, {str(e)}")
            except Exception as e:
                logger.error(f"[Teaching] 文件处理异常: {file.filename}, {str(e)}")

        if not uploaded_files:
            reply, tool_calls, download_files, images = teaching_service.chat(
                user_input=message,
                user_id=current_user.username,
                session_id=session_id
            )
            return JSONResponse(content={
                "code": 200,
                "content": reply,
                "tool_calls": tool_calls,
                "parsed_files": [],
                "download_files": download_files,
                "images": images
            })

        reply, tool_calls, parsed_files, download_files, images = teaching_service.chat_with_media(
            user_input=message,
            user_id=current_user.username,
            session_id=session_id,
            uploaded_files=uploaded_files
        )

        # 构建返回的 parsed_files（移除内部数据，仅保留摘要信息）
        response_parsed_files = []
        for pf in parsed_files:
            item = {
                "filename": pf.get("filename", ""),
                "type": pf.get("type", "unknown"),
                "success": pf.get("success", False),
            }
            if pf.get("success"):
                if pf.get("type") == "table":
                    item["columns"] = pf.get("columns", [])
                    item["total_rows"] = pf.get("total_rows", 0)
                    item["preview_md"] = pf.get("preview_md", "")
                else:
                    item["description"] = pf.get("description", "")[:200]
            else:
                item["error"] = pf.get("error", "未知错误")
            response_parsed_files.append(item)

        return JSONResponse(content={
            "code": 200,
            "content": reply,
            "tool_calls": tool_calls,
            "parsed_files": response_parsed_files,
            "download_files": download_files,
            "images": images
        })

    except Exception as e:
        logger.error(f"教学助手多媒体对话错误: {str(e)}")
        return JSONResponse(
            status_code=500,
            content={"code": 500, "message": str(e)}
        )
