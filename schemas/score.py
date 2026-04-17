from fastapi import Query
from typing import Union, Optional
from pydantic import BaseModel,Field

# 成绩响应体模型
class ScoresRespond(BaseModel):
    code: int
    message: str
    data: Optional[Union[list, dict]] = None
#录入成绩请求体模型
class ScoreRegistration(BaseModel):
    stu_id: int=Field(...,description='录入学生id')
    exam_order: int=Field(...,description='考试次序')
    score: float=Field(...,le=100,description='考试成绩')
