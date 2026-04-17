
from sqlalchemy import Column, String, Integer, ForeignKey, DateTime
from sqlalchemy.orm import relationship
from database import Base
class ClassInfo(Base):
    __tablename__ = "class_info"
    class_id = Column(Integer, primary_key=True,autoincrement=True)
    class_name = Column(String(30), nullable=False,unique=True)
    start_time = Column(DateTime)
    head_teacher_id = Column(Integer, ForeignKey("teacher.teacher_id"))
    teacher_id = Column(Integer, ForeignKey("teacher.teacher_id"))
    create_time = Column(DateTime)
    update_time = Column(DateTime)
    is_deleted=Column(Integer,default=0,nullable=True)
    # 通过teacher_id连接老师表中班主任
    head_teacher = relationship('Teacher', foreign_keys=[head_teacher_id], back_populates='head_class_info')
    # 通过teacher_id连接老师表中任课老师
    teacher = relationship('Teacher', foreign_keys=[teacher_id], back_populates='teacher_class_info')

    student = relationship('Student', back_populates='class_info')

    def __repr__(self):
        return f"班级id：{self.class_id},班级名称：{self.class_name}," \
               f"开班时间：{self.start_time},班主任id：{self.head_teacher_id},老师id:{self.teacher_id}"
