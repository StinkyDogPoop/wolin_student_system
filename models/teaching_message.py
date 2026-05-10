"""
教学助手Agent消息模型
"""

from sqlalchemy import Column, String, Integer, DateTime, Text, ForeignKey, Index
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base


class TeachingMessage(Base):
    """教学助手消息表"""
    __tablename__ = "teaching_messages"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(Integer, ForeignKey("teaching_sessions.id", ondelete="CASCADE"), nullable=False)
    role = Column(String(16), nullable=False, comment="角色: user/assistant")
    content = Column(Text, nullable=False, comment="消息内容")
    tool_calls = Column(Text, nullable=True, comment="工具调用记录JSON")
    created_at = Column(DateTime, default=func.now(), nullable=False)

    session = relationship("TeachingSession", back_populates="messages")

    __table_args__ = (
        Index("idx_teaching_session_created", "session_id", "created_at"),
    )

    def __repr__(self):
        return f"<TeachingMessage(id={self.id}, role={self.role})>"
