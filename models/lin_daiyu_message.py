"""
林黛玉Agent消息模型
"""

from sqlalchemy import Column, String, Integer, DateTime, Text, ForeignKey, Index
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base


class LinDaiyuMessage(Base):
    """林黛玉消息表"""
    __tablename__ = "lin_daiyu_messages"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(Integer, ForeignKey("lin_daiyu_sessions.id", ondelete="CASCADE"), nullable=False)
    role = Column(String(16), nullable=False, comment="角色: user/assistant")
    content = Column(Text, nullable=False, comment="消息内容")
    emotion = Column(String(16), nullable=True, comment="识别的情绪")
    tool_calls = Column(Text, nullable=True, comment="工具调用记录JSON")
    created_at = Column(DateTime, default=func.now(), nullable=False)

    # 关联会话
    session = relationship("LinDaiyuSession", back_populates="messages")

    __table_args__ = (
        Index("idx_session_created", "session_id", "created_at"),
    )

    def __repr__(self):
        return f"<LinDaiyuMessage(id={self.id}, role={self.role}, emotion={self.emotion})>"
