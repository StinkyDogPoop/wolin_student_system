from pydantic import BaseModel, Field
from typing import Optional, List, Union
from datetime import datetime,date


# 成绩响应体模型
class StatisticsRespond(BaseModel):
    code: int
    message: str
    data: Optional[Union[list, dict]] = None



# ==================== 超过18岁学生统计响应模型 ====================

class StudentOver18Item(BaseModel):
    """单个超过18岁学生的信息"""
    stu_id: int = Field(..., description="学生ID")
    class_id: int = Field(..., description="班级ID")
    name: str = Field(..., description="学生姓名")
    origin: Optional[str] = Field(None, description="籍贯")
    graduate_school: Optional[str] = Field(None, description="毕业院校")
    major: Optional[str] = Field(None, description="专业")
    enroll_time: Optional[date] = Field(None, description="入学时间，格式：YYYY-MM-DD")
    graduate_time: Optional[date] = Field(None, description="毕业时间，格式：YYYY-MM-DD")
    education: Optional[str] = Field(None, description="学历")
    advisor_id: Optional[int] = Field(None, description="顾问ID")
    age: Optional[int] = Field(None, description="年龄")
    gender: Optional[str] = Field(None, description="性别")


class StudentOver18Response(BaseModel):
    """超过18岁学生统计响应"""
    code: int = Field(..., description="状态码")
    message: str = Field(..., description="提示信息")
    count: int = Field(..., description="超过18岁的学生总人数")
    data: Optional[List[StudentOver18Item]] = Field(None, description="学生详细信息列表")