from sqlalchemy import Column, Integer,ForeignKey,func,String,DATETIME,DateTime,Float
from sqlalchemy.orm import relationship
from database import Base    # 绝对导入（正常）
class Score(Base):
    __tablename__ = "score"
    id=Column(Integer, nullable=False,primary_key=True)
    stu_id=Column(Integer,ForeignKey("student.stu_id"),nullable=False)
    exam_order=Column(Integer)
    score = Column(Float, nullable=False)
    is_deleted = Column(Integer,default=0)
    student=relationship('Student',back_populates='score')

    def __repr__(self):
        return f'Score(stu_id={self.stu_id},exam_order={self.exam_order},score={self.score})'