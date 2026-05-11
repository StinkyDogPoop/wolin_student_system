"""
林黛玉Agent会话模型
"""

from sqlalchemy import Column, String, Integer, DateTime, Text, ForeignKey, Index
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base
from datetime import datetime, timedelta


class LinDaiyuSession(Base):
    """林黛玉会话表"""
    __tablename__ = "lin_daiyu_sessions"

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String(64), unique=True, nullable=False, index=True, comment="会话ID")
    user_id = Column(String(64), nullable=False, index=True, comment="用户账号")
    summary = Column(Text, nullable=True, comment="上下文摘要")
    persona = Column(String(32), default="lin_daiyu", nullable=True, comment="角色标识")
    created_at = Column(DateTime, default=func.now(), nullable=False)
    updated_at = Column(DateTime, default=func.now(), onupdate=func.now(), nullable=False)
    expires_at = Column(DateTime, default=lambda: datetime.now() + timedelta(days=30), nullable=False)

    # 关联消息
    messages = relationship("LinDaiyuMessage", back_populates="session", cascade="all, delete-orphan")

    __table_args__ = (
        Index("idx_user_session", "user_id", "session_id"),
    )

    def __repr__(self):
        return f"<LinDaiyuSession(session_id={self.session_id}, user={self.user_id})>"
