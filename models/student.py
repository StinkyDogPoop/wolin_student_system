from sqlalchemy import Column, Integer, ForeignKey, String, DateTime
from database import Base
from sqlalchemy.orm import relationship
from models.class_ import ClassInfo
from models.teacher import Teacher


class Student(Base):
    __tablename__ = "student"
    stu_id = Column(Integer, primary_key=True, autoincrement=True, comment="学生ID")
    class_id = Column(Integer, ForeignKey("class_info.class_id"), nullable=False, comment="班级ID")
    name = Column(String(20), nullable=False, comment="学生姓名")
    origin = Column(String(50), default='', comment="籍贯")
    graduate_school = Column(String(50), default='', comment="毕业院校")
    major = Column(String(30), default='', comment="专业")
    enroll_time = Column(DateTime, comment="入学时间")
    graduate_time = Column(DateTime, comment="毕业时间")
    education = Column(String(10), default='', comment="学历")
    advisor_id = Column(Integer, ForeignKey('teacher.teacher_id'), comment="顾问ID")
    age = Column(Integer, comment="年龄")
    gender = Column(String(4), comment="性别")
    is_deleted = Column(Integer, default=0, comment="是否删除——(0:未删除，1:已删除)")
    create_time = Column(DateTime, comment="创建时间")
    update_time = Column(DateTime, comment="更新时间")
    score = relationship("Score", back_populates="student")
    employments = relationship("Employment", back_populates="student")
    class_info = relationship("ClassInfo", back_populates="student")

    def __repr__(self):
        return f"学生姓名: {self.name}"

    def to_dict(self):
        return {
            'stu_id': self.stu_id,
            'class_id': self.class_id,
            'name': self.name,
            'origin': self.origin,
            'graduate_school': self.graduate_school,
            'major': self.major,
            'enroll_time': str(self.enroll_time) if self.enroll_time else None,
            'graduate_time': str(self.graduate_time) if self.graduate_time else None,
            'education': self.education,
            'advisor_id': self.advisor_id,
            'age': self.age,
            'gender': self.gender,
            'is_deleted': self.is_deleted,
        }
