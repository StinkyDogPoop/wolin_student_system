"""知识库文档表"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, BigInteger
from database import Base


class KBDocument(Base):
    __tablename__ = "kb_documents"

    id = Column(Integer, primary_key=True, autoincrement=True)
    doc_id = Column(String(64), unique=True, nullable=False, index=True, comment="文档唯一标识")
    kb_id = Column(String(64), nullable=False, index=True, comment="所属知识库ID")
    original_filename = Column(String(500), nullable=False, comment="原始文件名")
    stored_filename = Column(String(500), nullable=False, comment="存储文件名")
    file_path = Column(String(1000), nullable=False, comment="文件路径")
    file_type = Column(String(50), nullable=False, comment="文件类型: pdf/docx/md/txt")
    file_size = Column(BigInteger, default=0, comment="文件大小(字节)")
    file_md5 = Column(String(64), nullable=True, comment="文件MD5用于去重")
    chunk_method = Column(String(20), default="recursive", comment="分块方法")
    chunk_size = Column(Integer, default=1200, comment="分块大小")
    chunk_count = Column(Integer, default=0, comment="切片数量")
    status = Column(String(20), default="uploaded", comment="状态: uploaded/parsing/chunking/embedding/completed/failed")
    error_message = Column(Text, nullable=True, comment="错误信息")
    progress = Column(Integer, default=0, comment="进度 0-100")
    created_by = Column(String(64), nullable=False, comment="上传者")
    created_at = Column(DateTime, default=datetime.now, comment="创建时间")
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now, comment="更新时间")
