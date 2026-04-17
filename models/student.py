from sqlalchemy import Column, Integer,ForeignKey,func,String,DATETIME,DateTime
from database import Base
from sqlalchemy.orm import relationship
from models.class_ import ClassInfo
from models.teacher import Teacher
class Student(Base):
    __tablename__="student"
    stu_id = Column(Integer, primary_key = True,autoincrement=True , comment="学生ID")
    class_id = Column(Integer, ForeignKey("class_info.class_id"), nullable = False , comment="班级ID")
    name = Column(String(20), nullable = False , comment="学生姓名")
    origin = Column(String(10), nullable = False , comment="籍贯")
    graduate_school = Column(String(20), comment="毕业院校")
    major = Column(String(10), nullable = False , comment="专业")
    enroll_time = Column(DATETIME, nullable = False , comment="入学时间")
    graduate_time = Column(DATETIME, comment="毕业时间")
    education = Column(String(10),nullable = False , comment="学历")
    advisor_id = Column(Integer, ForeignKey('teacher.teacher_id'),comment="顾问ID")
    age = Column(Integer, comment="年龄")
    gender = Column(String, comment="性别")
    is_deleted = Column(Integer, comment="是否删除——(0:删除，1:保留)")
    score = relationship("Score",back_populates="student")
    employments = relationship("Employment",back_populates="student")
    class_info = relationship("ClassInfo",back_populates="student")
    def __repr__(self):
        return f"学生姓名 : {self.name} 班级信息:"

    # ???
