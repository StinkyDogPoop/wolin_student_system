from sqlalchemy import Column, Integer, String, ForeignKey, DateTime
from database import Base
class Envent(Base):
    __tablename__ = 'envent'
    id = Column(Integer, primary_key=True, autoincrement=True)
    envent_content = Column(String(200), nullable=False, comment='事件类型')
    envent_time = Column(String(50), nullable=False, comment='事件时间')
    is_deleted = Column(Integer, default=0, nullable=False, comment="逻辑删除标记 0=未删除 1=已删除")
    create_time = Column(DateTime, nullable=True, comment="创建时间")
    update_time = Column(DateTime, nullable=True, comment="更新时间")
