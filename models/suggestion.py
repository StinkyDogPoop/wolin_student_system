"""
校长信箱 — 意见建议数据模型
"""
from database import Base
from sqlalchemy import Column, Integer, String, Text, DateTime
from datetime import datetime


class Suggestion(Base):
    __tablename__ = 'suggestions'

    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String(64), nullable=False, comment="提交者账号")
    user_name = Column(String(50), nullable=False, comment="提交者姓名（冗余存储）")
    user_role = Column(String(20), nullable=False, comment="提交者角色: student/teacher")
    content = Column(Text, nullable=False, comment="建议内容")
    is_anonymous = Column(Integer, default=0, comment="0=实名, 1=匿名")
    is_sent = Column(Integer, default=0, comment="0=未发送, 1=已汇总发送")
    sent_time = Column(DateTime, nullable=True, comment="汇总发送时间")
    create_time = Column(DateTime, default=datetime.now, comment="创建时间")

    def __repr__(self):
        return f'Suggestion(id={self.id}, user_id={self.user_id}, is_sent={self.is_sent})'
