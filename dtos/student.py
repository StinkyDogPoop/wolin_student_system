from typing import Optional, List, Union
from pydantic import BaseModel, Field


class StudentCreate(BaseModel):
    class_id: int = Field(..., description="班级编号")
    name: str = Field(..., description="学生姓名")
    origin: Optional[str] = Field('', description="籍贯")
    graduate_school: Optional[str] = Field('', description="毕业院校")
    major: Optional[str] = Field('', description="专业")
    enroll_time: Optional[str] = Field(None, description="入学时间")
    graduate_time: Optional[str] = Field(None, description="毕业时间")
    education: Optional[str] = Field('', description="学历")
    advisor_id: Optional[int] = Field(..., description="顾问ID")
    age: Optional[int] = Field(None, description="年龄")
    gender: Optional[str] = Field(None, description="性别")


class StudentRespond(BaseModel):
    code: int
    message: str
    data: Optional[Union[list, dict]] = None
