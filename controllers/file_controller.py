"""
文件上传控制器
处理用户文件上传API
"""

import os
from typing import Optional, List
from fastapi import APIRouter, UploadFile, File, Form, Depends, HTTPException
from fastapi.responses import JSONResponse, FileResponse
from pydantic import BaseModel

from dtos.token import CurrentUser, require_auth_or_api_key
from services.file_storage_service import file_storage_service, FileType
from services.multimedia_parser_service import multimedia_parser_service
from utils.logger import get_logger

logger = get_logger(__name__)

file_router = APIRouter(prefix="/api/files", tags=["文件管理"])


class FileUploadResponse(BaseModel):
    """文件上传响应"""
    code: int
    file_id: str
    original_name: str
    file_type: str
    size: int
    message: str


class FileListResponse(BaseModel):
    """文件列表响应"""
    code: int
    files: List[dict]
    message: str


class MediaParseResponse(BaseModel):
    """媒体解析响应"""
    code: int
    success: bool
    content: str
    media_type: str
    error: Optional[str] = None


@file_router.post("/upload", response_model=FileUploadResponse, summary="上传文件")
async def upload_file(
    file: UploadFile = File(...),
    current_user: CurrentUser = Depends(require_auth_or_api_key)
):
    """
    上传文件
    
    支持的文件类型：
    - 图片：jpg, jpeg, png, gif, bmp, webp (最大10MB)
    - 视频：mp4, avi, mov, mkv (最大100MB)
    - 音频：mp3, wav, m4a, ogg (最大50MB)
    - 文档：txt, pdf, doc, docx, md (最大20MB)
    
    Returns:
        file_id: 文件唯一ID
        original_name: 原始文件名
        file_type: 文件类型
        size: 文件大小（字节）
    """
    try:
        # 读取文件内容
        content = await file.read()
        
        # 保存文件
        file_info = file_storage_service.save_file(
            file_content=content,
            original_filename=file.filename,
            user_id=current_user.username
        )
        
        return FileUploadResponse(
            code=200,
            file_id=file_info.file_id,
            original_name=file_info.original_name,
            file_type=file_info.file_type.value,
            size=file_info.size,
            message="文件上传成功"
        )
        
    except ValueError as e:
        logger.warning(f"文件上传验证失败: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"文件上传异常: {str(e)}")
        raise HTTPException(status_code=500, detail=f"文件上传失败: {str(e)}")


@file_router.post("/upload-multiple", response_model=dict, summary="批量上传文件")
async def upload_multiple_files(
    files: List[UploadFile] = File(...),
    current_user: CurrentUser = Depends(require_auth_or_api_key)
):
    """
    批量上传文件
    
    Returns:
        成功上传的文件列表
    """
    results = []
    
    for file in files:
        try:
            content = await file.read()
            file_info = file_storage_service.save_file(
                file_content=content,
                original_filename=file.filename,
                user_id=current_user.username
            )
            
            results.append({
                "file_id": file_info.file_id,
                "original_name": file_info.original_name,
                "file_type": file_info.file_type.value,
                "size": file_info.size,
                "success": True
            })
        except ValueError as e:
            results.append({
                "file_name": file.filename,
                "success": False,
                "error": str(e)
            })
        except Exception as e:
            results.append({
                "file_name": file.filename,
                "success": False,
                "error": "上传失败"
            })
    
    return JSONResponse(content={
        "code": 200,
        "results": results,
        "message": f"成功 {sum(1 for r in results if r.get('success'))}/{len(results)} 个文件"
    })


@file_router.get("/list", response_model=FileListResponse, summary="获取文件列表")
async def list_files(
    file_type: Optional[str] = None,
    current_user: CurrentUser = Depends(require_auth_or_api_key)
):
    """
    获取用户文件列表
    
    Args:
        file_type: 可选的文件类型过滤 (image, video, audio, document)
    """
    try:
        ft = None
        if file_type:
            ft = FileType(file_type)
        
        files = file_storage_service.list_user_files(
            user_id=current_user.username,
            file_type=ft
        )
        
        return FileListResponse(
            code=200,
            files=[{
                "file_id": f.file_id,
                "original_name": f.original_name,
                "file_type": f.file_type.value,
                "size": f.size,
                "created_at": f.created_at.isoformat()
            } for f in files],
            message="获取成功"
        )
    except Exception as e:
        logger.error(f"获取文件列表异常: {str(e)}")
        raise HTTPException(status_code=500, detail=f"获取失败: {str(e)}")


@file_router.get("/download/{file_id}", summary="下载文件")
async def download_file(
    file_id: str,
    current_user: CurrentUser = Depends(require_auth_or_api_key)
):
    """
    下载文件

    Args:
        file_id: 文件ID
    """
    # 优先查找用户目录，再查找 system 公共目录
    file_path = file_storage_service.get_file_path(
        file_id=file_id,
        user_id=current_user.username
    )
    if not file_path:
        file_path = file_storage_service.get_file_path(
            file_id=file_id,
            user_id="system"
        )

    if not file_path or not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="文件不存在")

    return FileResponse(
        path=file_path,
        filename=os.path.basename(file_path)
    )


@file_router.delete("/{file_id}", summary="删除文件")
async def delete_file(
    file_id: str,
    current_user: CurrentUser = Depends(require_auth_or_api_key)
):
    """
    删除文件
    
    Args:
        file_id: 文件ID
    """
    success = file_storage_service.delete_file(
        file_id=file_id,
        user_id=current_user.username
    )
    
    if success:
        return JSONResponse(content={
            "code": 200,
            "message": "删除成功"
        })
    else:
        raise HTTPException(status_code=404, detail="文件不存在")


@file_router.post("/parse/{file_id}", response_model=MediaParseResponse, summary="解析文件内容")
async def parse_file(
    file_id: str,
    current_user: CurrentUser = Depends(require_auth_or_api_key)
):
    """
    解析文件内容，转换为AI可理解的文本
    
    支持的文件类型：
    - 图片：使用通义千问VL模型进行图像理解
    - 视频：提取关键帧并进行图像理解，同时提取音频进行语音识别
    - 音频：使用语音识别转换为文字
    - 文档：使用LangChain加载器解析文本内容
    
    Returns:
        success: 是否解析成功
        content: AI可理解的文本描述
        media_type: 媒体类型
        error: 错误信息（如果有）
    """
    try:
        file_path = file_storage_service.get_file_path(
            file_id=file_id,
            user_id=current_user.username
        )
        
        if not file_path or not os.path.exists(file_path):
            raise HTTPException(status_code=404, detail="文件不存在")
        
        # 获取文件类型
        file_type = file_storage_service._get_file_type(file_path)
        
        # 解析文件
        result = multimedia_parser_service.parse_file(
            file_path=file_path,
            file_type=file_type
        )
        
        return MediaParseResponse(
            code=200 if result.success else 400,
            success=result.success,
            content=result.content,
            media_type=result.media_type,
            error=result.error
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"文件解析异常: {str(e)}")
        return MediaParseResponse(
            code=500,
            success=False,
            content="",
            media_type="unknown",
            error=str(e)
        )


@file_router.post("/parse-realtime-audio", response_model=MediaParseResponse, summary="解析实时语音")
async def parse_realtime_audio(
    audio_data: str = Form(..., description="Base64编码的音频数据"),
    format: str = Form("wav", description="音频格式"),
    current_user: CurrentUser = Depends(require_auth_or_api_key)
):
    """
    解析实时语音输入
    
    Args:
        audio_data: Base64编码的音频数据
        format: 音频格式 (wav, mp3, m4a等)
    
    Returns:
        success: 是否解析成功
        content: 识别的文字内容
        media_type: audio
        error: 错误信息（如果有）
    """
    try:
        result = multimedia_parser_service.parse_realtime_audio(
            audio_base64=audio_data,
            format=format
        )
        
        return MediaParseResponse(
            code=200 if result.success else 400,
            success=result.success,
            content=result.content,
            media_type=result.media_type,
            error=result.error
        )
        
    except Exception as e:
        logger.error(f"实时语音解析异常: {str(e)}")
        return MediaParseResponse(
            code=500,
            success=False,
            content="",
            media_type="audio",
            error=str(e)
        )
