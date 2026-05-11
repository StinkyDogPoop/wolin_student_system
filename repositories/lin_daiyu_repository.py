"""
林黛玉Agent仓储层
管理会话和消息的CRUD操作
"""

from typing import List, Optional, Tuple
from datetime import datetime
from sqlalchemy.orm import Session
from sqlalchemy import desc, and_

from models.lin_daiyu_session import LinDaiyuSession
from models.lin_daiyu_message import LinDaiyuMessage
from utils.logger import get_logger

logger = get_logger(__name__)


class LinDaiyuRepository:
    """林黛玉对话仓储"""

    def __init__(self, db: Session):
        self.db = db

    def get_or_create_session(self, session_id: str, user_id: str, persona: str = "lin_daiyu") -> LinDaiyuSession:
        """
        获取或创建会话

        Args:
            session_id: 会话ID
            user_id: 用户账号
            persona: 角色标识

        Returns:
            会话对象
        """
        session = self.db.query(LinDaiyuSession).filter(
            LinDaiyuSession.session_id == session_id
        ).first()

        if not session:
            session = LinDaiyuSession(
                session_id=session_id,
                user_id=user_id,
                persona=persona,
            )
            self.db.add(session)
            self.db.commit()
            self.db.refresh(session)
            logger.info(f"创建新会话: {session_id}, 用户: {user_id}, 角色: {persona}")

        return session

    def add_message(
        self,
        session_id: str,
        user_id: str,
        role: str,
        content: str,
        emotion: Optional[str] = None,
        tool_calls: Optional[str] = None
    ) -> LinDaiyuMessage:
        """
        添加消息
        
        Args:
            session_id: 会话ID
            user_id: 用户账号
            role: 角色 (user/assistant)
            content: 消息内容
            emotion: 情绪状态
            tool_calls: 工具调用记录
            
        Returns:
            消息对象
        """
        session = self.get_or_create_session(session_id, user_id)

        message = LinDaiyuMessage(
            session_id=session.id,
            role=role,
            content=content,
            emotion=emotion,
            tool_calls=tool_calls
        )
        self.db.add(message)
        self.db.commit()
        self.db.refresh(message)

        return message

    def get_messages(self, session_id: str, user_id: str, limit: int = 20) -> List[LinDaiyuMessage]:
        """
        获取会话消息
        
        Args:
            session_id: 会话ID
            user_id: 用户账号
            limit: 限制条数
            
        Returns:
            消息列表
        """
        session = self.db.query(LinDaiyuSession).filter(
            and_(
                LinDaiyuSession.session_id == session_id,
                LinDaiyuSession.user_id == user_id
            )
        ).first()

        if not session:
            return []

        return self.db.query(LinDaiyuMessage).filter(
            LinDaiyuMessage.session_id == session.id
        ).order_by(LinDaiyuMessage.created_at.asc()).limit(limit).all()

    def get_message_count(self, session_id: str, user_id: str) -> int:
        """获取消息数量"""
        session = self.db.query(LinDaiyuSession).filter(
            and_(
                LinDaiyuSession.session_id == session_id,
                LinDaiyuSession.user_id == user_id
            )
        ).first()

        if not session:
            return 0

        return self.db.query(LinDaiyuMessage).filter(
            LinDaiyuMessage.session_id == session.id
        ).count()

    def update_summary(self, session_id: str, user_id: str, summary: str):
        """更新会话摘要"""
        session = self.db.query(LinDaiyuSession).filter(
            and_(
                LinDaiyuSession.session_id == session_id,
                LinDaiyuSession.user_id == user_id
            )
        ).first()

        if session:
            session.summary = summary
            session.updated_at = datetime.now()
            self.db.commit()
            logger.info(f"更新会话摘要: {session_id}")

    def get_summary(self, session_id: str, user_id: str) -> Optional[str]:
        """获取会话摘要"""
        session = self.db.query(LinDaiyuSession).filter(
            and_(
                LinDaiyuSession.session_id == session_id,
                LinDaiyuSession.user_id == user_id
            )
        ).first()

        return session.summary if session else None

    def get_conversation_for_summary(self, session_id: str, user_id: str) -> List[dict]:
        """
        获取用于摘要的对话内容
        
        Returns:
            格式化的对话列表
        """
        messages = self.get_messages(session_id, user_id, limit=100)
        result = []
        for msg in messages:
            result.append({
                "role": msg.role,
                "content": msg.content,
                "emotion": msg.emotion
            })
        return result

    def get_recent_conversation_rounds(self, session_id: str, user_id: str, rounds: int = 10) -> list[dict]:
        """
        获取最近N轮对话（每轮 = 1条user消息 + 1条assistant回复）

        Args:
            session_id: 会话ID
            user_id: 用户账号
            rounds: 轮数（默认10轮 = 20条消息）

        Returns:
            [{round_num, user_msg, assistant_msg, user_emotion}, ...]
        """
        messages = self.get_messages(session_id, user_id, limit=rounds * 2 + 4)
        if not messages:
            return []

        # 按时间排序（已经是ASC），取最后 rounds*2 条并配对为轮次
        recent = messages[-(rounds * 2):]
        conversation_rounds = []
        round_num = 0

        i = 0
        while i < len(recent):
            user_msg = None
            assistant_msg = None
            user_emotion = None

            if recent[i].role == "user":
                user_msg = recent[i].content
                user_emotion = recent[i].emotion
                # 找紧随其后的assistant消息
                if i + 1 < len(recent) and recent[i + 1].role == "assistant":
                    assistant_msg = recent[i + 1].content
                    i += 2
                else:
                    i += 1
                round_num += 1
                conversation_rounds.append({
                    "round_num": round_num,
                    "user_msg": user_msg,
                    "assistant_msg": assistant_msg or "",
                    "user_emotion": user_emotion
                })
            elif recent[i].role == "assistant":
                # assistant消息前面没有user消息（可能是首条），跳过
                i += 1
            else:
                i += 1

        return conversation_rounds[-rounds:] if len(conversation_rounds) > rounds else conversation_rounds

    def cleanup_expired_sessions(self):
        """清理过期会话"""
        expired = self.db.query(LinDaiyuSession).filter(
            LinDaiyuSession.expires_at < datetime.now()
        ).all()

        count = len(expired)
        for session in expired:
            self.db.delete(session)

        self.db.commit()
        if count > 0:
            logger.info(f"清理过期会话: {count}条")

        return count

    def delete_session(self, session_id: str, user_id: str):
        """删除会话"""
        session = self.db.query(LinDaiyuSession).filter(
            and_(
                LinDaiyuSession.session_id == session_id,
                LinDaiyuSession.user_id == user_id
            )
        ).first()

        if session:
            self.db.delete(session)
            self.db.commit()
            logger.info(f"删除会话: {session_id}")
