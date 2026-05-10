from pydantic import BaseModel, Field
from datetime import date


class ClassCreate(BaseModel):
    class_name: str = Field(..., description="班级名称")
    start_time: date = Field(None, description="开班时间")
    head_teacher_id: int = Field(..., description="班主任ID")
    teacher_id: int = Field(..., description="授课老师ID")


class ClassResponse(BaseModel):
    message: str
    code: int
    data: list


class ClassListResponse(BaseModel):
    message: str
    code: int
    data: list
    total: int = 0
    page: int
    page_size: int
