from pydantic import BaseModel, Field,field_validator
from typing import Optional, List,Literal

# 创建教师请求体
# class CreateTeacher(BaseModel,):
#     name: str = Field(..., max_length=20, title='教师姓名')
#     gender: str= Field(None, pattern=r'^(男|女)?$', title='教师性别(可选：男、女)')
#     phone: str= Field(None, pattern=r'^(1[3-9]\d{9})?$', title='教师手机号')
#     position: str= Field(None, pattern=r'^(班主任|授课老师|咨询顾问)?$', title='教师职位(可选：班主任|授课老师|咨询顾问)')
#     if gender == '':
#         gender = None
#     if phone == '':
#         phone = None
#     if position == '':
#         position = None
    # # 自定义校验器，验证是否满足范式
    # @field_validator('phone', mode='before')
    # @classmethod
    # def validate_phone(cls, v):
    #     if v is None or v == '':
    #         return None
    #     return v
    # class Config:
    #     extra = 'forbid'


# # 更新教师请求体
# class UpdateTeacher(BaseModel):
#     name: Optional[str] = Field(None, max_length=20, title='教师姓名')
#     gender: Optional[str] = Field(None, pattern=r'^(男|女)?$', title='教师性别(可选：男、女)', example=None)
#     phone: Optional[str] = Field(None, pattern=r'^1([3-9]\d{9})?$', title='教师手机号', example=None)
#     position: Optional[str] = Field(None, pattern=r'^(班主任|授课老师|咨询顾问)?$', title='教师职位(可选：班主任|授课老师|咨询顾问)', example=None)
#
#     class Config:
#         extra = 'forbid'


# 教师响应体（单个教师信息）
class TeacherResponse(BaseModel):
    teacher_id: int
    name: str
    gender: Optional[str]=None
    phone: Optional[str]=None
    position: Optional[str]=None

    class Config:
        from_attributes = True


# 教师列表数据项
class TeacherListItem(BaseModel):
    teacher_id: int
    name: str
    gender: Optional[str]=None
    phone: Optional[str]=None
    position: Optional[str]=None

    class Config:
        from_attributes = True

# 教师列表响应体
class TeacherListResponse(BaseModel):
    code: int
    message: str
    data: Optional[List[TeacherListItem]] = None

    class Config:
        from_attributes = True


# 通用创建/更新响应体
class CreateRes(BaseModel):
    code: int
    message: str
    data: Optional[TeacherResponse] = None

    class Config:
        from_attributes = True


# 通用消息响应体
class MessageResponse(BaseModel):
    code: int
    message: str
    data: Optional[dict] = None

    class Config:
        from_attributes = True

