from sqlalchemy import Column,Integer,String,DateTime
from sqlalchemy.orm import relationship
from database import Base
from models.class_ import ClassInfo
class Teacher(Base):
    __tablename__="teacher"
    teacher_id = Column(Integer, primary_key=True,autoincrement= True)
    # class_id = Column(Integer)
    name = Column(String(20))
    gender = Column(String(4))
    phone = Column(String(11))
    position = Column(String(30))
    is_deleted = Column(Integer, default=0)
    create_time = Column(DateTime())
    update_time = Column(DateTime())
    #通过head_teacher_id连接班级班主任（反索引）
    head_class_info=relationship('ClassInfo',foreign_keys=[ClassInfo.head_teacher_id],back_populates='head_teacher')
    # 通过head_teacher_id连接班级授课老师（反索引）
    teacher_class_info = relationship('ClassInfo', foreign_keys=[ClassInfo.teacher_id], back_populates='teacher')

