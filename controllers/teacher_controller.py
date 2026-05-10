from database import get_db
from fastapi import APIRouter, Depends, HTTPException, Path, Query, Form
from repositories.teacher_repository import (
    check_teacher_exists, check_phone_exists,
    get_teachers as repo_get_teachers,
    create_teacher as repo_create_teacher,
    get_teacher_by_id as repo_get_teacher_by_id,
    update_teacher as repo_update_teacher,
    delete_teacher as repo_delete_teacher
)
from services.teacher_service import (
    check_teacher_bound_to_class,
    check_teacher_bound_to_student,
    check_teacher_can_change_position
)
from dtos.teacher import (
    TeacherResponse, TeacherListResponse, CreateRes,
    MessageResponse, TeacherListItem
)
from dtos.token import CurrentUser
from middleware.permission import require_teacher
from security import require_auth_or_api_key

teacher_router = APIRouter()


@teacher_router.get('/tc_query', name='老师多条件查询', response_model=TeacherListResponse)
async def get_teachers(
        name_search: str = Query('', description='搜索教师姓名，默认为空'),
        phone_search: str = Query('', description=r'筛选教师手机号，输入del搜索手机号为空，默认全部显示'),
        gender_search: str = Query('', pattern=r'^(男|女|del)?$', description='筛选教师性别(可选：男、女、del)，输入del搜索性别为空，默认全部显示'),
        position_search: str = Query('', pattern=r'^(班主任|授课老师|咨询顾问|del)?$', description='筛选教师职位(可选：班主任|授课老师|咨询顾问|del)，输入del搜索职位为空，默认全部显示'),
        page: int = Query(1, ge=1, description='页码，默认为1'),
        size: int = Query(3, ge=1, description='每页数量，默认为3'),
        db=Depends(get_db),
        current_user: CurrentUser = Depends(require_auth_or_api_key)):
    try:
        teachers_list, total = repo_get_teachers(
            db, phone_search, gender_search, position_search, name_search, page, size
        )
        if teachers_list:
            return TeacherListResponse(
                message="响应成功", code=200,
                data=[TeacherListItem(
                    teacher_id=t.teacher_id, name=t.name,
                    gender=t.gender, phone=t.phone, position=t.position
                ) for t in teachers_list],
                total=total
            )
        else:
            return TeacherListResponse(message="无数据", code=404, data=None, total=0)
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()


@teacher_router.post('/tc_add', response_model=CreateRes, name='创建老师')
async def create_teacher(
        name: str = Form(..., max_length=20, description='教师姓名'),
        gender: str = Form('', description='教师性别(可选：男、女)', pattern=r'^(男|女)?$'),
        phone: str = Form('', pattern=r'^(1[3-9]\d{9})?$', description='教师手机号'),
        position: str = Form('', pattern=r'^(班主任|授课老师|咨询顾问)?$', description='教师职位'),
        db=Depends(get_db),
        current_user: CurrentUser = Depends(require_teacher)):
    if phone == '':
        phone = None
    if gender == '':
        gender = None
    if position == '':
        position = None
    try:
        if phone and check_phone_exists(db, phone):
            raise HTTPException(status_code=400, detail=f'手机号 {phone} 已存在')
        new_teacher = repo_create_teacher(
            db=db, name=name, gender=gender, phone=phone, position=position
        )
        return CreateRes(
            message="创建成功", code=200,
            data=TeacherResponse(
                teacher_id=new_teacher.teacher_id, name=new_teacher.name,
                gender=new_teacher.gender, phone=new_teacher.phone, position=new_teacher.position
            )
        )
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()


@teacher_router.put('/tc_update/{teacher_id}', response_model=CreateRes, name='更新老师')
async def update_teacher(
        teacher_id: int = Path(..., description='请输入教师编号'),
        name: str = Form('', max_length=20, description='教师姓名'),
        gender: str = Form('', description='教师性别(可选：男、女,输入del清除已有字段)', pattern=r'^(男|女|del)?$'),
        phone: str = Form('', pattern=r'^(1[3-9]\d{9}|del)?$', description='教师手机号，输入del清除已有字段'),
        position: str = Form('', pattern=r'^(班主任|授课老师|咨询顾问|del)?$', description='可选教师职位'),
        db=Depends(get_db),
        current_user: CurrentUser = Depends(require_teacher)):
    if phone == '':
        phone = None
    if gender == '':
        gender = None
    if position == '':
        position = None
    try:
        existing_teacher = check_teacher_exists(db, teacher_id)
        if not existing_teacher:
            raise HTTPException(status_code=404, detail=f'id {teacher_id} 不存在')

        newupdate = {}
        if name and name != existing_teacher.name:
            newupdate['name'] = name
        if gender and gender != existing_teacher.gender:
            if gender == 'del':
                gender = None
            newupdate['gender'] = gender
        if phone and phone != existing_teacher.phone:
            existing_phone = check_phone_exists(db, phone)
            if existing_phone:
                raise HTTPException(status_code=400, detail=f'手机号 {phone} 已被占用，请重试')
            if phone == 'del':
                phone = None
            newupdate['phone'] = phone
        if position and position != existing_teacher.position:
            can_change, reason = check_teacher_can_change_position(db, teacher_id)
            if not can_change:
                raise HTTPException(status_code=400, detail=f'教师 {teacher_id} {reason}')
            if position == 'del':
                position = None
            newupdate['position'] = position

        if not newupdate:
            return CreateRes(
                message="没有需要更新的字段", code=200,
                data=TeacherResponse(
                    teacher_id=existing_teacher.teacher_id, name=existing_teacher.name,
                    gender=existing_teacher.gender, phone=existing_teacher.phone,
                    position=existing_teacher.position
                )
            )
        updated_teacher = repo_update_teacher(db, teacher_id, newupdate)
        if not updated_teacher:
            raise HTTPException(status_code=404, detail=f'教师 {teacher_id} 更新失败')
        return CreateRes(
            message="更新成功", code=200,
            data=TeacherResponse(
                teacher_id=updated_teacher.teacher_id, name=updated_teacher.name,
                gender=updated_teacher.gender, phone=updated_teacher.phone,
                position=updated_teacher.position
            )
        )
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f'更新失败：{str(e)}')
    finally:
        db.close()


@teacher_router.get('/{teacher_id}', name='老师ID查询', response_model=MessageResponse)
async def get_teacher(
        teacher_id: int = Path(..., title='请输入教师编号', description='老师编号'),
        db=Depends(get_db),
        current_user: CurrentUser = Depends(require_auth_or_api_key)):
    try:
        teacher_info = repo_get_teacher_by_id(db, teacher_id)
        if teacher_info and len(teacher_info) > 0:
            return MessageResponse(message="响应成功", code=200, data=teacher_info[0])
        else:
            return MessageResponse(message="无此数据", code=404, data=None)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'查询失败: {str(e)}')
    finally:
        db.close()


@teacher_router.delete('/tc_del/{teacher_id}', name='删除老师', response_model=MessageResponse)
async def delete_teacher(
        teacher_id: int = Path(..., title='请输入教师编号（教师如已绑定班级不能修改）'),
        db=Depends(get_db),
        current_user: CurrentUser = Depends(require_teacher)):
    try:
        existing_teacher = check_teacher_exists(db, teacher_id)
        if not existing_teacher:
            raise HTTPException(status_code=404, detail=f'id {teacher_id} 不存在')
        existing_teacherclass = check_teacher_bound_to_class(db, teacher_id)
        if existing_teacherclass:
            raise HTTPException(status_code=400, detail=f'教师 {teacher_id} 已经绑定班级，请勿删除')
        existing_teacherstudent = check_teacher_bound_to_student(db, teacher_id)
        if existing_teacherstudent:
            raise HTTPException(status_code=400, detail=f'教师 {teacher_id} 已经绑定学生，请勿删除')
        deleted_teacher = repo_delete_teacher(db, teacher_id)
        if deleted_teacher:
            return MessageResponse(
                message="删除成功，以下资料已删除", code=200,
                data={
                    "teacher_id": deleted_teacher.teacher_id,
                    "name": deleted_teacher.name,
                    "gender": deleted_teacher.gender,
                    "phone": deleted_teacher.phone,
                    "position": deleted_teacher.position
                }
            )
    except HTTPException:
        raise
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=f'删除失败: {str(e)}')
    finally:
        db.close()
