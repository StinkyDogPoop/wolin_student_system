
from sqlalchemy import Column, String, Integer, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from database import Base


class ClassInfo(Base):
    __tablename__ = "class_info"
    class_id = Column(Integer, primary_key=True, autoincrement=True)
    class_name = Column(String(30), nullable=False, unique=True, comment="班级名称")
    start_time = Column(DateTime, comment="开班时间")
    head_teacher_id = Column(Integer, ForeignKey("teacher.teacher_id"), comment="班主任ID")
    teacher_id = Column(Integer, ForeignKey("teacher.teacher_id"), comment="授课老师ID")
    create_time = Column(DateTime, comment="创建时间")
    update_time = Column(DateTime, comment="更新时间")
    is_deleted = Column(Integer, default=0, nullable=True, comment="0=未删除，1=已删除")
    head_teacher = relationship('Teacher', foreign_keys=[head_teacher_id], back_populates='head_class_info')
    teacher = relationship('Teacher', foreign_keys=[teacher_id], back_populates='teacher_class_info')
    student = relationship('Student', back_populates='class_info')

    def __repr__(self):
        return f"班级id：{self.class_id}, 班级名称：{self.class_name}, " \
               f"开班时间：{self.start_time}, 班主任id：{self.head_teacher_id}, 老师id：{self.teacher_id}"
