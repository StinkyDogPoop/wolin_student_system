from pydantic import BaseModel, Field
from typing import Optional, List


class TeacherResponse(BaseModel):
    teacher_id: int
    name: str
    gender: Optional[str] = None
    phone: Optional[str] = None
    position: Optional[str] = None

    class Config:
        from_attributes = True


class TeacherListItem(BaseModel):
    teacher_id: int
    name: str
    gender: Optional[str] = None
    phone: Optional[str] = None
    position: Optional[str] = None

    class Config:
        from_attributes = True


class TeacherListResponse(BaseModel):
    code: int
    message: str
    data: Optional[List[TeacherListItem]] = None
    total: Optional[int] = None

    class Config:
        from_attributes = True


class CreateRes(BaseModel):
    code: int
    message: str
    data: Optional[TeacherResponse] = None

    class Config:
        from_attributes = True


class MessageResponse(BaseModel):
    code: int
    message: str
    data: Optional[dict] = None

    class Config:
        from_attributes = True
