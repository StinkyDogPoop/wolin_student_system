from sqlalchemy import Column, Integer, String, DateTime
from sqlalchemy.orm import relationship
from database import Base
from models.class_ import ClassInfo


class Teacher(Base):
    __tablename__ = "teacher"
    teacher_id = Column(Integer, primary_key=True, autoincrement=True)
    name = Column(String(20), comment="姓名")
    gender = Column(String(4), comment="性别")
    phone = Column(String(11), comment="联系电话")
    position = Column(String(30), comment="职位")
    is_deleted = Column(Integer, default=0, comment="0=未删除，1=已删除")
    create_time = Column(DateTime, comment="创建时间")
    update_time = Column(DateTime, comment="更新时间")
    head_class_info = relationship('ClassInfo', foreign_keys=[ClassInfo.head_teacher_id], back_populates='head_teacher')
    teacher_class_info = relationship('ClassInfo', foreign_keys=[ClassInfo.teacher_id], back_populates='teacher')

