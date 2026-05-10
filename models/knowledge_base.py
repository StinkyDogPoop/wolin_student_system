"""知识库元数据表"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime
from database import Base


class KnowledgeBase(Base):
    __tablename__ = "knowledge_bases"

    id = Column(Integer, primary_key=True, autoincrement=True)
    kb_id = Column(String(64), unique=True, nullable=False, index=True, comment="知识库唯一标识")
    name = Column(String(200), nullable=False, comment="知识库名称")
    domain = Column(String(200), nullable=True, comment="领域/主题")
    description = Column(Text, nullable=True, comment="描述")
    chunk_size = Column(Integer, default=1200, comment="分块大小")
    chunk_overlap = Column(Integer, default=120, comment="分块重叠")
    chunk_method = Column(String(20), default="recursive", comment="分块方法: recursive/sliding_window/ai")
    enable_hybrid = Column(Integer, default=1, comment="是否启用混合检索")
    embedding_model = Column(String(100), default="text-embedding-v4", comment="嵌入模型")
    vector_dim = Column(Integer, default=1024, comment="向量维度")
    doc_count = Column(Integer, default=0, comment="文档数量")
    chunk_count = Column(Integer, default=0, comment="切片数量")
    qa_count = Column(Integer, default=0, comment="QA对数量")
    status = Column(String(20), default="active", comment="状态: active/disabled")
    created_by = Column(String(64), nullable=False, comment="创建者")
    created_at = Column(DateTime, default=datetime.now, comment="创建时间")
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now, comment="更新时间")
