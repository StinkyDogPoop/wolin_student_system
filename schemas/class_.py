from pydantic import BaseModel,Field
from datetime import date


# 创建班级用的 Pydantic 模型（接收前端数据）
class ClassCreate(BaseModel):
    class_name: str = Field(..., description="班级名称")
    start_time: date = Field(None, description="开班时间")
    head_teacher_id: int = Field(..., description="班主任ID")
    teacher_id: int = Field(..., description="授课老师ID")

# 班级列表响应体（给前端看的标准格式）
class ClassResponse(BaseModel):
    message: str
    code: int
    data: list

class ClassListResponse(BaseModel):
    message: str
    code: int
    data: list
    page: int
    page_size: int

