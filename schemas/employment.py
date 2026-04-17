from datetime import date
from typing import Optional
from pydantic import BaseModel, Field,field_validator,model_validator, ValidationInfo

#响应体
class Res_Empstu(BaseModel):
    stu_id:int
    employ_open_time: Optional[date] = None
    offer_time: Optional[date] = None
    company: Optional[str] = None
    salary: Optional[int] = None
    model_config = {
        "from_attributes": True
    }
class ResEmp(BaseModel):
    code: int
    message: str
    data: Res_Empstu

#请求体
class Req_Empstu(BaseModel):
    stu_id: int=Field(...)
    employ_open_time: date=Field(None,format="%Y-%m-%d")
    offer_time:date= Field(None,format="%Y-%m-%d")
    company: str=Field(None,min_length=1,max_length=10)
    salary: int=Field(None,ge=1000)


    # 单个字段校验：日期必须是 YYYY-MM-DD 格式
    @field_validator('employ_open_time', 'offer_time', mode='before')
    def check_date_format(cls, v,info: ValidationInfo):
        if v is None:
            return v
        try:
            #严格校验是否为 YYYY-MM-DD
            date.fromisoformat(v)
            return v
        except ValueError:
            raise ValueError('时间格式不正确，请使用 YYYY-MM-DD')

    @model_validator(mode='after')
    #-> 'Req_Empstu'告诉 Pydantic：这个方法执行完后，要返回一个 Req_Empstu 类型的对象
    def check_offer_after_employ(self) -> 'Req_Empstu':
        # 只有两个日期都不为 None 时才校验大小
        if self.employ_open_time is not None and self.offer_time is not None:
            if self.offer_time <= self.employ_open_time:
                raise ValueError("录用通知时间(offer_time)必须大于入职时间(employ_open_time)")
        return self
#查询模型响应体
class Get_Empstuinfo(BaseModel):
    stu_id:int
    stu_name: Optional[str] = None
    employ_open_time: Optional[date] = None
    offer_time: Optional[date] = None
    company: Optional[str] = None
    salary: Optional[int] = None
    class_id: Optional[int] = None
    class_name: Optional[str] = None
    model_config = {
        "from_attributes": True
    }
class GetEmp(BaseModel):
    code: int
    message: str
    data:list[Get_Empstuinfo]