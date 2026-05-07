from fastapi import Depends, HTTPException, APIRouter
from sqlalchemy.orm import Session
from database import get_db
from repositories.employment_repository import (
    get_employment_data, update_employment_data,
    delete_employment_data, restore_employment_data, add_employment_data
)
from dtos.employment import ReqEmpstu, ResEmpstu, ResEmp, GetEmp, GetEmpstuinfo
from dtos.token import CurrentUser
from middleware.permission import require_teacher
from security import require_auth_or_api_key

router = APIRouter()


@router.get("/emp_info", summary="就业信息多条件查询", response_model=GetEmp)
def stu_info(stu_id: int = None, name: str = None, company: str = None,
             salary: float = None, class_id: int = None, class_name: str = None,
             db: Session = Depends(get_db),
             current_user: CurrentUser = Depends(require_auth_or_api_key)):
    try:
        info = get_employment_data(db, stu_id, name, company, salary, class_id, class_name)
        if not info:
            raise HTTPException(status_code=404, detail="数据不存在或已删除")
        return {"code": 200, "message": "查询成功", "data": info}
    except HTTPException as e:
        raise e
    except Exception as e:
        raise HTTPException(status_code=500, detail="查询失败")


@router.post("/emp_add", summary="就业信息添加", response_model=ResEmp)
def emp_add(stu: ReqEmpstu, db: Session = Depends(get_db),
            current_user: CurrentUser = Depends(require_teacher)):
    try:
        info = add_employment_data(db, stu)
        if not info:
            raise HTTPException(status_code=400, detail="该学生已存在就业信息")
        data = ResEmpstu.model_validate(info)
        return {"code": 200, "message": "添加完成", "data": data}
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"添加失败：{str(e)}")


@router.put("/emp_update", summary="更新就业信息", response_model=ResEmp)
def emp_update(emp_update: ReqEmpstu, db: Session = Depends(get_db),
               current_user: CurrentUser = Depends(require_teacher)):
    try:
        info = update_employment_data(db, emp_update)
        data = ResEmpstu.model_validate(info)
        return {"code": 200, "message": "更新完成", "data": data}
    except Exception as e:
        raise HTTPException(status_code=404, detail='更新失败')


@router.delete('/emp_del', summary='删除就业信息', response_model=ResEmp)
def emp_delete(stu_id: int, db: Session = Depends(get_db),
               current_user: CurrentUser = Depends(require_teacher)):
    try:
        info = delete_employment_data(db, stu_id)
        data = ResEmpstu.model_validate(info)
        return {"code": 200, "message": "删除完成", "data": data}
    except Exception as e:
        raise HTTPException(status_code=404, detail='未找到信息，删除失败')


@router.post('/emp_restore', summary='就业信息恢复', response_model=ResEmp)
def emp_restore(stu_id: int, db: Session = Depends(get_db),
                current_user: CurrentUser = Depends(require_teacher)):
    try:
        info = restore_employment_data(db, stu_id)
        data = ResEmpstu.model_validate(info)
        return {"code": 200, "message": "恢复完成", "data": data}
    except Exception as e:
        raise HTTPException(status_code=404, detail='未找到恢复信息，恢复失败')
