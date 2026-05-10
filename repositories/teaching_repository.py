"""
教学助手Agent仓储层
管理会话和消息的CRUD操作
"""

from typing import List, Optional
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import and_

from models.teaching_session import TeachingSession
from models.teaching_message import TeachingMessage
from utils.logger import get_logger

logger = get_logger(__name__)


class TeachingRepository:
    """教学助手对话仓储"""

    def __init__(self, db: Session):
        self.db = db

    def get_or_create_session(self, session_id: str, user_id: str) -> TeachingSession:
        session = self.db.query(TeachingSession).filter(
            TeachingSession.session_id == session_id
        ).first()

        if not session:
            session = TeachingSession(
                session_id=session_id,
                user_id=user_id
            )
            self.db.add(session)
            self.db.commit()
            self.db.refresh(session)
            logger.info(f"[Teaching] 创建新会话: {session_id}, 用户: {user_id}")

        return session

    def add_message(
        self,
        session_id: str,
        user_id: str,
        role: str,
        content: str,
        tool_calls: Optional[str] = None
    ) -> TeachingMessage:
        session = self.get_or_create_session(session_id, user_id)

        message = TeachingMessage(
            session_id=session.id,
            role=role,
            content=content,
            tool_calls=tool_calls
        )
        self.db.add(message)
        self.db.commit()
        self.db.refresh(message)

        return message

    def get_messages(self, session_id: str, user_id: str, limit: int = 20) -> List[TeachingMessage]:
        session = self.db.query(TeachingSession).filter(
            and_(
                TeachingSession.session_id == session_id,
                TeachingSession.user_id == user_id
            )
        ).first()

        if not session:
            return []

        return self.db.query(TeachingMessage).filter(
            TeachingMessage.session_id == session.id
        ).order_by(TeachingMessage.created_at.asc()).limit(limit).all()

    def get_message_count(self, session_id: str, user_id: str) -> int:
        session = self.db.query(TeachingSession).filter(
            and_(
                TeachingSession.session_id == session_id,
                TeachingSession.user_id == user_id
            )
        ).first()

        if not session:
            return 0

        return self.db.query(TeachingMessage).filter(
            TeachingMessage.session_id == session.id
        ).count()

    def update_summary(self, session_id: str, user_id: str, summary: str):
        session = self.db.query(TeachingSession).filter(
            and_(
                TeachingSession.session_id == session_id,
                TeachingSession.user_id == user_id
            )
        ).first()

        if session:
            session.summary = summary
            session.updated_at = datetime.now()
            self.db.commit()
            logger.info(f"[Teaching] 更新会话摘要: {session_id}")

    def get_summary(self, session_id: str, user_id: str) -> Optional[str]:
        session = self.db.query(TeachingSession).filter(
            and_(
                TeachingSession.session_id == session_id,
                TeachingSession.user_id == user_id
            )
        ).first()

        return session.summary if session else None

    def get_conversation_for_summary(self, session_id: str, user_id: str) -> List[dict]:
        messages = self.get_messages(session_id, user_id, limit=100)
        result = []
        for msg in messages:
            result.append({
                "role": msg.role,
                "content": msg.content,
            })
        return result

    def cleanup_expired_sessions(self):
        expired = self.db.query(TeachingSession).filter(
            TeachingSession.expires_at < datetime.now()
        ).all()

        count = len(expired)
        for session in expired:
            self.db.delete(session)

        self.db.commit()
        if count > 0:
            logger.info(f"[Teaching] 清理过期会话: {count}条")

        return count

    def delete_session(self, session_id: str, user_id: str):
        session = self.db.query(TeachingSession).filter(
            and_(
                TeachingSession.session_id == session_id,
                TeachingSession.user_id == user_id
            )
        ).first()

        if session:
            self.db.delete(session)
            self.db.commit()
            logger.info(f"[Teaching] 删除会话: {session_id}")
