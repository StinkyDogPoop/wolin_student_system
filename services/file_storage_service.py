"""
文件存储服务
处理用户上传文件的本地存储
"""

import os
import uuid
import shutil
from datetime import datetime
from typing import Optional, List
from dataclasses import dataclass
from enum import Enum

from utils.logger import get_logger

logger = get_logger(__name__)


class FileType(Enum):
    """支持的文件类型"""
    IMAGE = "image"
    VIDEO = "video"
    AUDIO = "audio"
    DOCUMENT = "document"
    OTHER = "other"


@dataclass
class FileInfo:
    """文件信息"""
    file_id: str
    original_name: str
    stored_path: str
    file_type: FileType
    size: int
    mime_type: str
    user_id: str
    created_at: datetime


class FileStorageService:
    """文件存储服务"""
    
    BASE_DIR = "users_file"
    
    # 文件大小限制（字节）
    MAX_IMAGE_SIZE = 10 * 1024 * 1024  # 10MB
    MAX_VIDEO_SIZE = 100 * 1024 * 1024  # 100MB
    MAX_AUDIO_SIZE = 50 * 1024 * 1024  # 50MB
    MAX_DOCUMENT_SIZE = 20 * 1024 * 1024  # 20MB
    
    # 支持的文件扩展名
    IMAGE_EXTENSIONS = {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp'}
    VIDEO_EXTENSIONS = {'.mp4', '.avi', '.mov', '.mkv', '.wmv', '.flv'}
    AUDIO_EXTENSIONS = {'.mp3', '.wav', '.m4a', '.ogg', '.aac', '.flac'}
    DOCUMENT_EXTENSIONS = {'.txt', '.pdf', '.doc', '.docx', '.md', '.ppt', '.pptx', '.xls', '.xlsx', '.csv'}
    
    def __init__(self):
        """初始化存储目录"""
        self.base_dir = self.BASE_DIR
        self._ensure_directory(self.base_dir)
    
    def _ensure_directory(self, path: str):
        """确保目录存在"""
        os.makedirs(path, exist_ok=True)
    
    def _get_file_type_by_ext(self, ext: str) -> FileType:
        """根据文件扩展名判断文件类型（不包含点号）"""
        ext = ext.lower() if ext.startswith('.') else '.' + ext.lower()
        
        if ext in self.IMAGE_EXTENSIONS:
            return FileType.IMAGE
        elif ext in self.VIDEO_EXTENSIONS:
            return FileType.VIDEO
        elif ext in self.AUDIO_EXTENSIONS:
            return FileType.AUDIO
        elif ext in self.DOCUMENT_EXTENSIONS:
            return FileType.DOCUMENT
        else:
            return FileType.OTHER
    
    def _get_file_type(self, filename: str) -> FileType:
        """根据文件扩展名判断文件类型"""
        ext = os.path.splitext(filename)[1].lower()
        
        if ext in self.IMAGE_EXTENSIONS:
            return FileType.IMAGE
        elif ext in self.VIDEO_EXTENSIONS:
            return FileType.VIDEO
        elif ext in self.AUDIO_EXTENSIONS:
            return FileType.AUDIO
        elif ext in self.DOCUMENT_EXTENSIONS:
            return FileType.DOCUMENT
        else:
            return FileType.OTHER
    
    def _get_mime_type(self, filename: str) -> str:
        """根据文件扩展名获取MIME类型"""
        ext = os.path.splitext(filename)[1].lower()
        
        mime_types = {
            '.jpg': 'image/jpeg',
            '.jpeg': 'image/jpeg',
            '.png': 'image/png',
            '.gif': 'image/gif',
            '.bmp': 'image/bmp',
            '.webp': 'image/webp',
            '.mp4': 'video/mp4',
            '.avi': 'video/x-msvideo',
            '.mov': 'video/quicktime',
            '.mkv': 'video/x-matroska',
            '.mp3': 'audio/mpeg',
            '.wav': 'audio/wav',
            '.m4a': 'audio/mp4',
            '.ogg': 'audio/ogg',
            '.pdf': 'application/pdf',
            '.doc': 'application/msword',
            '.docx': 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
            '.ppt': 'application/vnd.ms-powerpoint',
            '.pptx': 'application/vnd.openxmlformats-officedocument.presentationml.presentation',
            '.xls': 'application/vnd.ms-excel',
            '.xlsx': 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
            '.csv': 'text/csv',
            '.txt': 'text/plain',
            '.md': 'text/markdown',
        }
        
        return mime_types.get(ext, 'application/octet-stream')
    
    def _validate_file_size(self, file_type: FileType, size: int) -> tuple:
        """验证文件大小，返回(is_valid, max_size)"""
        limits = {
            FileType.IMAGE: self.MAX_IMAGE_SIZE,
            FileType.VIDEO: self.MAX_VIDEO_SIZE,
            FileType.AUDIO: self.MAX_AUDIO_SIZE,
            FileType.DOCUMENT: self.MAX_DOCUMENT_SIZE,
            FileType.OTHER: self.MAX_DOCUMENT_SIZE,
        }
        
        max_size = limits.get(file_type, self.MAX_DOCUMENT_SIZE)
        return size <= max_size, max_size
    
    def _generate_file_id(self) -> str:
        """生成唯一文件ID"""
        return str(uuid.uuid4())
    
    def save_file(self, file_content: bytes, original_filename: str, user_id: str) -> FileInfo:
        """
        保存上传的文件
        
        Args:
            file_content: 文件内容（字节）
            original_filename: 原始文件名
            user_id: 用户ID
            
        Returns:
            FileInfo: 文件信息对象
            
        Raises:
            ValueError: 文件类型或大小不符合要求
        """
        file_type = self._get_file_type(original_filename)
        size = len(file_content)
        
        # 验证大小
        is_valid, max_size = self._validate_file_size(file_type, size)
        if not is_valid:
            raise ValueError(
                f"文件大小超过限制。当前大小: {size / 1024 / 1024:.2f}MB，"
                f"最大允许: {max_size / 1024 / 1024:.2f}MB"
            )
        
        # 验证文件类型
        if file_type == FileType.OTHER:
            raise ValueError(f"不支持的文件类型: {original_filename}")
        
        # 生成唯一文件名
        file_id = self._generate_file_id()
        ext = os.path.splitext(original_filename)[1]
        new_filename = f"{file_id}{ext}"
        
        # 创建用户目录
        user_dir = os.path.join(self.base_dir, user_id)
        self._ensure_directory(user_dir)
        
        # 保存文件
        file_path = os.path.join(user_dir, new_filename)
        with open(file_path, 'wb') as f:
            f.write(file_content)
        
        file_info = FileInfo(
            file_id=file_id,
            original_name=original_filename,
            stored_path=file_path,
            file_type=file_type,
            size=size,
            mime_type=self._get_mime_type(original_filename),
            user_id=user_id,
            created_at=datetime.now()
        )
        
        logger.info(f"文件保存成功: {file_info}")
        return file_info
    
    def get_file_path(self, file_id: str, user_id: str) -> Optional[str]:
        """根据文件ID获取文件路径"""
        user_dir = os.path.join(self.base_dir, user_id)
        
        if not os.path.exists(user_dir):
            return None
        
        # 遍历用户目录查找文件
        for filename in os.listdir(user_dir):
            if filename.startswith(file_id):
                return os.path.join(user_dir, filename)
        
        return None
    
    def delete_file(self, file_id: str, user_id: str) -> bool:
        """删除文件"""
        file_path = self.get_file_path(file_id, user_id)
        
        if file_path and os.path.exists(file_path):
            os.remove(file_path)
            logger.info(f"文件删除成功: {file_path}")
            return True
        
        return False
    
    def list_user_files(self, user_id: str, file_type: Optional[FileType] = None) -> List[FileInfo]:
        """列出用户的所有文件"""
        user_dir = os.path.join(self.base_dir, user_id)
        
        if not os.path.exists(user_dir):
            return []
        
        files = []
        for filename in os.listdir(user_dir):
            file_path = os.path.join(user_dir, filename)
            
            if os.path.isfile(file_path):
                original_ext = os.path.splitext(filename)[1]
                file_type_detected = self._get_file_type(filename)
                
                if file_type and file_type_detected != file_type:
                    continue
                
                stat = os.stat(file_path)
                files.append(FileInfo(
                    file_id=filename.split('.')[0],
                    original_name=filename,
                    stored_path=file_path,
                    file_type=file_type_detected,
                    size=stat.st_size,
                    mime_type=self._get_mime_type(filename),
                    user_id=user_id,
                    created_at=datetime.fromtimestamp(stat.st_ctime)
                ))
        
        return files


# 全局单例
file_storage_service = FileStorageService()
