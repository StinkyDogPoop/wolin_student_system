"""对话记忆与用户偏好服务"""
import json
import uuid
from typing import List, Optional
from sqlalchemy.orm import Session

from models.rag_conversation import RAGConversationSession, RAGConversationMessage
from models.user_preference import UserRAGPreference
from utils.logger import get_logger

logger = get_logger(__name__)


class MemoryService:
    """RAG 对话历史记忆 + 用户偏好管理"""

    # ==================== 对话会话 ====================

    def get_or_create_session(self, db: Session, session_id: str, user_id: str,
                              kb_id: str = None, title: str = None) -> RAGConversationSession:
        session = db.query(RAGConversationSession).filter(
            RAGConversationSession.session_id == session_id
        ).first()
        if not session:
            session = RAGConversationSession(
                session_id=session_id,
                user_id=user_id,
                kb_id=kb_id,
                title=title,
            )
            db.add(session)
            db.commit()
            db.refresh(session)
        return session

    def add_message(self, db: Session, session_id: str, user_id: str, role: str,
                    content: str, rewritten_query: str = None,
                    sources: list = None, kb_id: str = None) -> RAGConversationMessage:
        session = self.get_or_create_session(db, session_id, user_id, kb_id=kb_id)
        msg = RAGConversationMessage(
            session_fk=session.id,
            role=role,
            content=content,
            rewritten_query=rewritten_query,
            sources=json.dumps(sources, ensure_ascii=False) if sources else None,
        )
        db.add(msg)
        session.message_count = (session.message_count or 0) + 1
        db.commit()
        db.refresh(msg)
        return msg

    def get_recent_messages(self, db: Session, session_id: str, limit: int = 10):
        session = db.query(RAGConversationSession).filter(
            RAGConversationSession.session_id == session_id
        ).first()
        if not session:
            return []
        return (
            db.query(RAGConversationMessage)
            .filter(RAGConversationMessage.session_fk == session.id)
            .order_by(RAGConversationMessage.created_at.desc())
            .limit(limit)
            .all()[::-1]
        )

    def get_context_window(self, db: Session, session_id: str, max_messages: int = 10) -> str:
        """获取最近 N 轮对话作为上下文注入 Prompt"""
        messages = self.get_recent_messages(db, session_id, limit=max_messages)
        if not messages:
            return ""
        lines = []
        for m in messages:
            role_label = "用户" if m.role == "user" else "助手"
            lines.append(f"{role_label}: {m.content[:300]}")
        return "\n".join(lines)

    def list_sessions(self, db: Session, user_id: str):
        return (
            db.query(RAGConversationSession)
            .filter(RAGConversationSession.user_id == user_id)
            .order_by(RAGConversationSession.updated_at.desc())
            .all()
        )

    def get_session(self, db: Session, session_id: str) -> RAGConversationSession:
        return db.query(RAGConversationSession).filter(
            RAGConversationSession.session_id == session_id
        ).first()

    def delete_session(self, db: Session, session_id: str) -> bool:
        session = self.get_session(db, session_id)
        if not session:
            return False
        db.delete(session)
        db.commit()
        return True

    def generate_session_id(self) -> str:
        return f"rag_{uuid.uuid4().hex[:12]}"

    # ==================== 用户偏好 ====================

    def get_preferences(self, db: Session, user_id: str) -> UserRAGPreference:
        pref = db.query(UserRAGPreference).filter(
            UserRAGPreference.user_id == user_id
        ).first()
        if not pref:
            pref = UserRAGPreference(user_id=user_id)
            db.add(pref)
            db.commit()
            db.refresh(pref)
        return pref

    def update_preferences(self, db: Session, user_id: str, **kwargs) -> UserRAGPreference:
        pref = self.get_preferences(db, user_id)
        for k, v in kwargs.items():
            if hasattr(pref, k) and v is not None:
                if k == "preferred_kbs" and isinstance(v, list):
                    v = json.dumps(v, ensure_ascii=False)
                setattr(pref, k, v)
        db.commit()
        db.refresh(pref)
        return pref

    def get_default_kb(self, db: Session, user_id: str) -> Optional[str]:
        pref = self.get_preferences(db, user_id)
        return pref.default_kb_id
