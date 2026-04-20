from sqlalchemy import Column, Integer, ForeignKey, Float, DateTime
from sqlalchemy.orm import relationship
from database import Base


class Score(Base):
    __tablename__ = "score"
    id = Column(Integer, primary_key=True, autoincrement=True)
    stu_id = Column(Integer, ForeignKey("student.stu_id"), nullable=False)
    exam_order = Column(Integer, nullable=False, comment="考试次序")
    score = Column(Float, nullable=False, comment="考试成绩")
    is_deleted = Column(Integer, default=0, comment="0=未删除，1=已删除")
    student = relationship('Student', back_populates='score')

    def __repr__(self):
        return f'Score(stu_id={self.stu_id}, exam_order={self.exam_order}, score={self.score})'