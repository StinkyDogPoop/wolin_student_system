from fastapi import Depends, FastAPI, HTTPException, APIRouter
from sqlalchemy.orm import Session
from database import get_db
from dao.employment import (get_employment_data, update_employment_data,
                            delete_employment_data, restore_employment_data, add_employe_date)
from schemas.employment import Req_Empstu, Res_Empstu, ResEmp, GetEmp, Get_Empstuinfo
from fastapi.security import HTTPAuthorizationCredentials
from schemas.Token import security

router = APIRouter()


@router.get("/emp_info", summary="就业信息多条件查询", response_model=GetEmp)
def stu_info(stu_id: int = None
             , name: str = None
             , company: str = None
             , salary: float = None
             , class_id: int = None
             , class_name: str = None
             , db: Session = Depends(get_db),
             token: HTTPAuthorizationCredentials = Depends(security)):
    real_token = token.credentials
    try:
        info = get_employment_data(db, stu_id, name, company, salary, class_id, class_name)
        if not info:
            raise HTTPException(status_code=404, detail="数据不存在或已删除")

        return {"code": 200, "message": "查询成功", "data": info}
    except HTTPException as e:
        raise e
    except Exception as e:
        # 打印真实错误到控制台，同时返回给前端
        raise HTTPException(status_code=500, detail="查询失败")


@router.post("/emp_add", summary="就业信息添加", response_model=ResEmp)
def emp_add(stu: Req_Empstu, db: Session = Depends(get_db),
            token: HTTPAuthorizationCredentials = Depends(security)):
    real_token = token.credentials
    try:
        info = add_employe_date(db, stu)
        if not info:
            raise HTTPException(status_code=400, detail="该学生已存在就业信息")
        data = Res_Empstu.from_orm(info)
        return {
            "code": 200,
            "message": "添加完成",
            "data": data
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"添加失败：{str(e)}")


@router.put("/emp_update", summary="更新就业信息", response_model=ResEmp)
def emp_update(emp_update: Req_Empstu, db: Session = Depends(get_db),
               token: HTTPAuthorizationCredentials = Depends(security)):
    real_token = token.credentials
    try:
        info = update_employment_data(db, emp_update)
        #把 ORM 对象转成 Pydantic 模型
        data = Res_Empstu.from_orm(info)
        return {"code": 200, "message": "更新完成", "data": data}

    except Exception as e:
        raise HTTPException(status_code=404, detail='更新失败')


@router.delete('/emp_del', summary='删除就业信息', response_model=ResEmp)
def emp_delete(stu_id: int, db: Session = Depends(get_db),
               token: HTTPAuthorizationCredentials = Depends(security)):
    real_token = token.credentials
    try:
        info = delete_employment_data(db, stu_id)
        data = Res_Empstu.from_orm(info)
        return {"code": 200, "message": "删除完成", "data": data}
    except Exception as e:
        raise HTTPException(status_code=404, detail='未找到信息，删除失败')


@router.post('/emp_restore', summary='就业信息恢复', response_model=ResEmp)
def emp_restore(stu_id: int, db: Session = Depends(get_db),
                token: HTTPAuthorizationCredentials = Depends(security)):
    real_token = token.credentials
    try:
        info = restore_employment_data(db, stu_id)
        data = Res_Empstu.from_orm(info)
        return {"code": 200, "message": "恢复完成", "data": data}
    except Exception as e:
        raise HTTPException(status_code=404, detail='未找到恢复信息，恢复失败')
