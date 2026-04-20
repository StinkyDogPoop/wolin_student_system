from sqlalchemy import Column, Integer, String, ForeignKey, DateTime
from database import Base
from sqlalchemy.orm import relationship


class Employment(Base):
    __tablename__ = 'employment'
    id = Column(Integer, primary_key=True, autoincrement=True)
    stu_id = Column(Integer, ForeignKey('student.stu_id'), nullable=False, comment='学生id')
    employ_open_time = Column(DateTime, nullable=False, comment='求职开放时间')
    offer_time = Column(DateTime, nullable=False, comment='offer发放时间')
    company = Column(String(50), nullable=True, comment="就业公司名称")
    salary = Column(Integer, nullable=True, comment="薪资（元/月）")
    is_deleted = Column(Integer, default=0, nullable=False, comment="逻辑删除标记 0=未删除 1=已删除")
    create_time = Column(DateTime, nullable=True, comment="创建时间")
    update_time = Column(DateTime, nullable=True, comment="更新时间")
    student = relationship("Student", back_populates="employments")

    def __repr__(self):
        return f'Employment(stu_id={self.stu_id}, company={self.company}, salary={self.salary})'



