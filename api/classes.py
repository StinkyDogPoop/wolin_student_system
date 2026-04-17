from fastapi import APIRouter, Depends,Path,Query,Form
from sqlalchemy.orm import Session
from database import get_db
from dao import class_
from schemas.class_ import ClassCreate,ClassListResponse,ClassResponse
from datetime import date
from models.teacher import Teacher
from models.class_ import ClassInfo
from typing import Optional
from fastapi.security import HTTPAuthorizationCredentials
from schemas.Token import security
#子路由
cla_router=APIRouter()
#获取班级列表
@cla_router.get("/cls_query",response_model=ClassListResponse,summary="班级多条件查询")
def get_class(
        class_name: str = Query(None, description="班级名称"),
        head_teacher_id: int = Query(None, description="班主任ID"),
        teacher_id: int = Query(None, description="授课老师ID"),
        start_time: date = Query(None, description="开班时间，格式：YYYY-MM-DD"),
        skip: int = Query(0, ge=0, description='跳过行数'),
        limit: int = Query(10, ge=1, description='获取班级数'),
        db=Depends(get_db),
        token: HTTPAuthorizationCredentials = Depends(security)
                         ):
    real_token = token.credentials
    try:
        filters = {
            'class_name': class_name,
            'head_teacher_id': head_teacher_id,
            'teacher_id': teacher_id,
            'start_time': start_time}
#这里调用dao层数据
        ls = class_.get_class(db, skip, limit, filters)
        page = skip // limit + 1
        page_size = limit
        if ls and len(ls) > 0:
            return {
                "message": "查询成功",
                "code": 200,
                "data": ls,
                "page": page,
                "page_size":page_size}
        else:
            return {
                "message": "无数据",
                "code": 404,
                "data": [],
                "page": 0,
                "page_size":0}
    except Exception as e:
        db.rollback()
        return {
            "message": f"查询失败：{str(e)}",
            "code": 500,
            "data": [],
            "page": 0,
            "page_size": 0}


#创建班级
@cla_router.post("/cls_add",summary="创建班级")
def create_class(
    class_info: ClassCreate,
    db: Session = Depends(get_db),
    token: HTTPAuthorizationCredentials = Depends(security)):
    real_token = token.credentials

    result1=db.query(Teacher.position).filter(Teacher.teacher_id == class_info.head_teacher_id).first()
    result2 = db.query(Teacher.position).filter(Teacher.teacher_id == class_info.teacher_id).first()
    result3 = db.query(ClassInfo.class_name).filter(ClassInfo.class_name == class_info.class_name).first()
    if (result1 and result1[0] == '班主任') and (result2 and result2[0] == '授课老师'):
        pass
    else:
        return {"Code":400, 'message':'老师的身份不符，请重新调配'}
    if result3 and result3[0] == class_info.class_name:
        return {"Code":400, 'message':'班级已存在'}
    else:
        pass

    try:
        #调用dao层方法
        res = class_.create_class(db, class_info=class_info)
        return {
            "code": 200,
            "message": "创建班级成功",
            "data": res}
    except Exception as e:
        db.rollback()  # 发生错误时回滚事务
        return {
            "code": 500,
            "message": f"创建失败",
            "data": []}


#根据ID获取单个班级
@cla_router.get("/{class_id}",response_model=ClassResponse,summary="班级ID查询")
def get_class_by_id(
    class_id: int = Path(...,ge=0,description='班级ID'),
    db: Session = Depends(get_db),
    token: HTTPAuthorizationCredentials = Depends(security)
):
    real_token = token.credentials
    # 调用dao层方法
    data = class_.get_class_by_id(db, class_id=class_id)
    if not data:
        return  {
            "code": 404,
            "message": "班级不存在",
            "data": []
        }
    return {
            "code": 200,
            "message": "查询成功",
            "data": data
        }

#更新班级(班主任和授课老师)
@cla_router.put("/cls_update/{class_id}",summary="更新班级")
def update_class(
        class_id: int=Path(...,ge=0,description='指定班级id更新'),
        class_name: str = Form(None, description="班级名称"),
        start_time: date = Form(None, description="开班时间，格式：YYYY-MM-DD"),
        head_teacher_id: Optional[int] = Form(None, description="班主任ID"),
        teacher_id: Optional[int] = Form(None, description="授课老师ID"),
        db: Session = Depends(get_db),
        token: HTTPAuthorizationCredentials = Depends(security)
):
    real_token = token.credentials
    try:
        current_class = class_.get_class_by_id(db, class_id)
        if not current_class:
            return {
                "code": 404,
                "message": "班级不存在",
                "data": []}

        result = db.query(ClassInfo.class_name).filter(ClassInfo.class_name == class_name).first()
        if result and result[0] == class_name:
            return "Code:400 message:班级重复"
        if head_teacher_id is not None and head_teacher_id !=0:
            teacher = db.query(Teacher).filter(Teacher.teacher_id == head_teacher_id).first()
            if not teacher:
                return {"code": 400, "message": "班主任ID不存在", "data": None}
            if teacher.position != "班主任":
                return {"code": 400, "message": "老师身份不符，请重新调配", "data": None}

# 3. 校验授课老师（如果传了）
        if teacher_id is not None and teacher_id !=0:
            teacher = db.query(Teacher).filter(Teacher.teacher_id == teacher_id).first()
            if not teacher:
                return {"code": 400, "message": "授课老师ID不存在", "data": None}
            if teacher.position != "授课老师":
                return {"code": 400, "message": "老师身份不符，请重新调配", "data": None}


        # 调用DAO层的更新方法
        updated_class = class_.update_class_info(
            db,
            class_id=class_id,
            class_name=class_name,
            start_time=start_time,
            head_teacher_id=head_teacher_id,
            teacher_id=teacher_id)
        return {
            "code": 200,
            "message": "更新班级成功",
            "data": updated_class}
    except Exception as e:
        print(f'错误{e}')
        db.rollback()
        return {
            "code": 500,
            "message": f"更新失败",
            "data": []
        }



#逻辑删除班级
@cla_router.delete("/cls_del/{class_id}",summary="删除班级")
def delete_class_api(
        class_id: int = Path(..., ge=0, description='指定班级id删除'),
        db: Session = Depends(get_db),
        token: HTTPAuthorizationCredentials = Depends(security)
):
    real_token = token.credentials
    try:
        deleted_class = class_.delete_class(db, class_id)
        if not deleted_class:
            return {
                "code": 404,
                "message": "班级不存在或已被删除",
                "data": []}

        return {
            "code": 200,
            "message": "删除班级成功",
            "data": deleted_class}
    except Exception as e:
        db.rollback()
        return {
            "code": 500,
            "message": f"删除失败：{str(e)}",
            "data": []}
