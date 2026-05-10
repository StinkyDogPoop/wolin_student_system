"""RAG对话会话与消息表"""
from datetime import datetime
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, func
from sqlalchemy.orm import relationship
from database import Base


class RAGConversationSession(Base):
    __tablename__ = "rag_conversation_sessions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String(64), unique=True, nullable=False, index=True, comment="会话唯一标识")
    user_id = Column(String(64), nullable=False, index=True, comment="用户账号")
    kb_id = Column(String(64), nullable=True, index=True, comment="使用的知识库ID")
    title = Column(String(200), nullable=True, comment="会话标题")
    summary = Column(Text, nullable=True, comment="对话摘要")
    message_count = Column(Integer, default=0, comment="消息数量")
    created_at = Column(DateTime, default=func.now(), comment="创建时间")
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), comment="更新时间")

    messages = relationship("RAGConversationMessage", back_populates="session", cascade="all, delete-orphan")


class RAGConversationMessage(Base):
    __tablename__ = "rag_conversation_messages"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_fk = Column(Integer, ForeignKey("rag_conversation_sessions.id", ondelete="CASCADE"), nullable=False)
    role = Column(String(16), nullable=False, comment="角色: user/assistant/system")
    content = Column(Text, nullable=False, comment="消息内容")
    rewritten_query = Column(Text, nullable=True, comment="改写后的查询")
    sources = Column(Text, nullable=True, comment="检索来源JSON")
    created_at = Column(DateTime, default=func.now(), comment="创建时间")

    session = relationship("RAGConversationSession", back_populates="messages")
