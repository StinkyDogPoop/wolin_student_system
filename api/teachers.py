from database import get_db
from fastapi import APIRouter, Depends, HTTPException, Path, Query, Form
from dao import teacher
from models.teacher import Teacher,ClassInfo
from schemas.teacher import TeacherResponse, TeacherListResponse, CreateRes, MessageResponse, TeacherListItem
from schemas.Token import security
from fastapi.security import HTTPAuthorizationCredentials

# 4.3 老师管理模块 (/api/teachers)
# GET / : 获取老师列表（支持简单条件筛选及分页）
# POST / : 创建新老师记录
# GET /{id} : 获取特定老师详细信息（包含其带班信息）（路径参数要设置在最后）
# PUT /{id} : 更新指定老师信息
# 把参数校验与接收放在 API 层，把数据库操作放在 DAO 层
teacher_router = APIRouter()



# GET / : 获取老师列表（支持简单条件筛选及分页）
@teacher_router.get('/tc_query', name='老师多条件查询', response_model=TeacherListResponse)
async def get_teachers(
        name_search: str = Query('', description='搜索教师姓名，默认为空'),
        phone_search: str = Query('', description=r'筛选教师手机号，输入del搜索手机号为空，默认全部显示'),
        gender_search: str = Query('', pattern=r'^(男|女|del)?$', description='筛选教师性别(可选：男、女、del)，输入del搜索性别为空，默认全部显示'),
        position_search: str = Query('', pattern=r'^(班主任|授课老师|咨询顾问|del)?$', description='筛选教师职位(可选：班主任|授课老师|咨询顾问|del)，输入del搜索职位为空，默认全部显示'),
        page: int = Query(1, ge=1, description='页码，默认为1'),
        size: int = Query(3, ge=1, description='每页数量，默认为3'),
        db=Depends(get_db),
        token: HTTPAuthorizationCredentials = Depends(security)
):
    real_token = token.credentials
    try:
        # 调用DAO层，根据搜索条件查询教师列表
        teachers_list = teacher.get_teachers(db, phone_search, gender_search, position_search, name_search, page, size)
        # 判断是否有数据
        if teachers_list:
            return TeacherListResponse(
                message="响应成功",
                code=200,
                data=[
                    TeacherListItem(
                        teacher_id=t.teacher_id,
                        name=t.name,
                        gender=t.gender,
                        phone=t.phone,
                        position=t.position
                    )
                    for t in teachers_list
                ]
            )
        else:
            return TeacherListResponse(message="无数据", code=404, data=None)
    except Exception as e:
        # 查询失败则回滚数据
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()


# POST / : 创建新老师记录
@teacher_router.post('/tc_add', response_model=CreateRes, name='创建老师')
async def create_teacher(

        name: str = Form(..., max_length=20, description='教师姓名'),
        gender: str = Form('', description='教师性别(可选：男、女)', pattern=r'^(男|女)?$'),
        phone: str = Form('', pattern=r'^(1[3-9]\d{9})?$', description='教师手机号'),
        position: str = Form('', pattern=r'^(班主任|授课老师|咨询顾问)?$', description='教师职位(可选：班主任|授课老师|咨询顾问)'),
        db=Depends(get_db),
        token: HTTPAuthorizationCredentials = Depends(security)
):
    real_token = token.credentials
    # 空字符串转换为None
    if phone == '':
        phone = None
    if gender == '':
        gender = None
    if position == '':
        position = None
    try:
        # 调用DAO层检查手机号是否已存在
        if phone and teacher.check_phone_exists(db, phone):
            raise HTTPException(status_code=400, detail=f'手机号 {phone} 已存在')

        # 调用DAO层创建教师
        new_teacher = teacher.create_teacher(
            db=db,
            name=name,
            gender=gender,
            phone=phone,
            position=position
        )
        # 创建响应，展示创建成功的信息
        return CreateRes(
            message="创建成功",
            code=200,
            data=TeacherResponse(
                teacher_id=new_teacher.teacher_id,
                name=new_teacher.name,
                gender=new_teacher.gender,
                phone=new_teacher.phone,
                position=new_teacher.position
            )
        )
    except Exception as e:
        db.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        db.close()


# PUT /{id} : 更新指定老师信息
@teacher_router.put('/tc_update/{teacher_id}', response_model=CreateRes, name='更新老师')
async def update_teacher(
        teacher_id: int = Path(..., description='请输入教师编号'),
        name: str = Form('', max_length=20, description='教师姓名'),
        gender: str = Form('', description='教师性别(可选：男、女,输入del清除已有字段)', pattern=r'^(男|女|del)?$'),
        phone: str = Form('', pattern=r'^(1[3-9]\d{9}|del)?$', description='教师手机号，输入del清除已有字段'),
        position: str = Form('', pattern=r'^(班主任|授课老师|咨询顾问|del)?$', description='可选教师职位：班主任|授课老师|咨询顾问（教师如已绑定班级或学生不能修改为其他职位，输入del清除已有字段）'),
        db=Depends(get_db),
        token: HTTPAuthorizationCredentials = Depends(security)
):
    real_token = token.credentials
    # 空字符串转换为None
    if phone == '':
        phone = None
    if gender == '':
        gender = None
    if position == '':
        position = None

    try:
        # 调用dao层检查老师是否存在且未被删除
        existing_teacher = teacher.check_teacher_exists(db, teacher_id)
        if not existing_teacher:
            raise HTTPException(status_code=404, detail=f'id {teacher_id} 不存在')

        newupdate = {}  # 将可以提交的信息添加到字典中，构建一个空字典newupdate

        if name and name != existing_teacher.name:  # 检查姓名是否需要更新（如果存在且提交的姓名和数据库中的姓名不一致）
            newupdate['name'] = name
        if gender and gender != existing_teacher.gender:  # 检查性别是否需要更新（如果存在且提交的性别和数据库中的性别不一致）
            if gender == 'del':
                gender = None
            newupdate['gender'] = gender
        if phone and phone != existing_teacher.phone:  # 检查手机号是否需要更新（如果存在且提交的手机号和数据库中的手机号不一致）
            # 调用dao层检查手机号是否重复
            existing_phone = teacher.check_phone_exists(db, phone)
            if existing_phone:
                raise HTTPException(status_code=400, detail=f'手机号 {phone} 已被占用，请重试')
            if phone == 'del':
                phone = None
            newupdate['phone'] = phone
        if position and position != existing_teacher.position:  # 检查职位是否需要更新（如果存在且提交的职位和数据库中的职位不一致）
            # 调用dao层检查是否可以修改职位，如果已经绑定班级或者学生则不可修改为其他职位
            can_change, reason = teacher.check_teacher_can_change_position(db, teacher_id)
            if not can_change:
                raise HTTPException(status_code=400, detail=f'教师 {teacher_id} {reason}')
            if position == 'del':
                position = None
            newupdate['position'] = position

        if not newupdate:  # 如果没有可以更新的字段
            return CreateRes(
                message="没有需要更新的字段",
                code=200,
                data=TeacherResponse(
                    teacher_id=existing_teacher.teacher_id,
                    name=existing_teacher.name,
                    gender=existing_teacher.gender,
                    phone=existing_teacher.phone,
                    position=existing_teacher.position
                )
            )
        # 调用DAO层更新教师信息
        updated_teacher = teacher.update_teacher(db, teacher_id, newupdate)

        if not updated_teacher:
            raise HTTPException(status_code=404, detail=f'教师 {teacher_id} 更新失败')

        return CreateRes(
            message="更新成功",
            code=200,
            data=TeacherResponse(
                teacher_id=updated_teacher.teacher_id,
                name=updated_teacher.name,
                gender=updated_teacher.gender,
                phone=updated_teacher.phone,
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


# GET /{id} : 获取特定老师详细信息（包含其带班信息）（路径参数要设置在最后）
@teacher_router.get('/{teacher_id}', name='老师ID查询', response_model=MessageResponse)
async def get_teacher(
        teacher_id: int = Path(..., title='请输入教师编号',description='老师编号'),
        db=Depends(get_db),
        token: HTTPAuthorizationCredentials = Depends(security)
):
    real_token = token.credentials
    try:
        # 调用DAO层查询教师详细信息
        teacher_info = teacher.get_teacher_by_id(db, teacher_id)
        if teacher_info and len(teacher_info) > 0:
            return MessageResponse(
                message="响应成功",
                code=200,
                data=teacher_info[0]
            )
        else:
            return MessageResponse(message="无此数据", code=404, data=None)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f'查询失败: {str(e)}')
    finally:
        db.close()



# DELETE /{id} : 删除老师
@teacher_router.delete('/tc_del/{teacher_id}', name='删除老师', response_model=MessageResponse)
async def delete_teacher(
        teacher_id: int = Path(..., title='请输入教师编号（教师如已绑定班级不能修改）'),
        db=Depends(get_db),
        token: HTTPAuthorizationCredentials = Depends(security)
):
    real_token = token.credentials
    try:
        # 调用dao层检查老师是否存在且未被删除
        existing_teacher = teacher.check_teacher_exists(db, teacher_id)
        if not existing_teacher:
            raise HTTPException(status_code=404, detail=f'id {teacher_id} 不存在')  # 已被删除或者不存在id

        # 调用dao层检查该老师是否已经绑定班级授课教师或班主任,如果已绑定则不能删除
        existing_teacherclass = teacher.check_teacher_bound_to_class(db, teacher_id)
        if existing_teacherclass:
            raise HTTPException(status_code=400, detail=f'教师 {teacher_id} 已经绑定班级，请勿删除')

        # 调用dao层检查该老师是否已经绑定学生咨询顾问,如果已绑定则不能删除
        existing_teacherstudent = teacher.check_teacher_bound_to_student(db, teacher_id)
        if existing_teacherstudent:
            raise HTTPException(status_code=400, detail=f'教师 {teacher_id} 已经绑定学生，请勿删除')

        # 以上条件均不满足，则可以删除，调用DAO层逻辑删除教师信息
        deleted_teacher = teacher.delete_teacher(db, teacher_id)
        if deleted_teacher:
            return MessageResponse(
                message="删除成功，以下资料已删除",
                code=200,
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

