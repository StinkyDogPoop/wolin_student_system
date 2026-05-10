"""用户RAG偏好表"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, Float, func
from database import Base


class UserRAGPreference(Base):
    __tablename__ = "user_rag_preferences"

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(64), unique=True, nullable=False, index=True, comment="用户账号")
    default_kb_id = Column(String(64), nullable=True, comment="默认知识库ID")
    preferred_kbs = Column(Text, nullable=True, comment="偏好知识库JSON数组")
    search_top_k = Column(Integer, default=3, comment="检索Top-K")
    search_alpha = Column(Float, default=0.7, comment="混合检索alpha权重")
    enable_rerank = Column(Integer, default=1, comment="是否启用重排序")
    enable_query_rewriting = Column(Integer, default=1, comment="是否启用查询改写")
    enable_memory = Column(Integer, default=1, comment="是否启用对话记忆")
    created_at = Column(DateTime, default=func.now(), comment="创建时间")
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), comment="更新时间")
