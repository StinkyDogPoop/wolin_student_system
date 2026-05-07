from database import get_db
from fastapi import APIRouter, HTTPException, Depends, Query, Path
from repositories.statistics_repository import (
    get_over18_students, get_count_by_class_gender,
    get_students_all_exams_above, get_lower60_students,
    get_avg_everyscore_by_class, get_employment_salary_rank,
    get_stu_employ_time, get_class_employment
)
from dtos.statistics import StatisticsRespond, StudentOver18Response
from dtos.token import CurrentUser
from middleware.permission import require_teacher
from security import require_auth_or_api_key

statistics_router = APIRouter()


@statistics_router.get("/age_obove18", summary='超过18岁学员统计', response_model=StudentOver18Response)
async def get_over18_students_api(
        db=Depends(get_db),
        class_id: int = Query(None, description="班级id"),
        current_user: CurrentUser = Depends(require_teacher)):
    data = get_over18_students(db, class_id)
    return {'code': 200, 'message': '查找成功', 'count': len(data), "data": data}


@statistics_router.get("/score_over", summary='每次考试高于某分学生')
async def get_students_all_exams_above_api(
        db=Depends(get_db),
        num: int = Query(70, description="分数"),
        current_user: CurrentUser = Depends(require_teacher)):
    data = get_students_all_exams_above(db, num)
    return {'code': 200, 'message': '查找成功', "data": data}


@statistics_router.get("/score_lower60", summary='有几次不及格的学生')
async def get_lower60_students_api(
        db=Depends(get_db),
        n: int = Query(2, description="不及格次数"),
        current_user: CurrentUser = Depends(require_teacher)):
    data = get_lower60_students(db, n)
    return {'code': 200, 'message': '查找成功', "data": data}


@statistics_router.get("/class_avg_score", summary='班级考试平均分')
async def get_avg_everyscore_by_class_api(
        db=Depends(get_db),
        exam_order: int = Query(None, description="考试次序"),
        current_user: CurrentUser = Depends(require_teacher)):
    data = get_avg_everyscore_by_class(db, exam_order)
    return {'code': 200, 'message': '查找成功', "data": data}


@statistics_router.get("/stu_count/{class_id}", summary='班级人数')
async def get_count_by_class_gender_api(
        db=Depends(get_db),
        class_id: int = Path(description="班级id"),
        current_user: CurrentUser = Depends(require_teacher)):
    data = get_count_by_class_gender(db, class_id)
    if data:
        return {'code': 200, 'message': '查找成功', "data": data}
    else:
        raise HTTPException(status_code=404, detail='班级不存在或已被删除')


@statistics_router.get('/salary_rank', response_model=StatisticsRespond, summary='就业薪资排序')
async def salary_statistics(
        db=Depends(get_db),
        rank: str = Query('desc', description='输入desc降序查询，asc升序查询'),
        ranking: int = Query(None, description='输入数字查询该名次前的学生信息'),
        current_user: CurrentUser = Depends(require_teacher)):
    result = get_employment_salary_rank(db, rank, ranking)
    if result:
        return {'code': 200, 'message': '查找成功', 'data': result}
    else:
        raise HTTPException(status_code=404, detail='查找失败')


@statistics_router.get('/emp_time', response_model=StatisticsRespond, summary='就业时长')
async def employ_time_statistics(
        db=Depends(get_db),
        stu_id: int = Query(None, description='输入学生id查询'),
        class_id: int = Query(None, description='输入班级id查询'),
        rank: str = Query('desc', description='输入desc降序查询，asc升序查询'),
        ranking: int = Query(None, description='输入数字查询该名次前的学生就业时间信息'),
        current_user: CurrentUser = Depends(require_teacher)):
    result = get_stu_employ_time(db, stu_id, class_id, rank, ranking)
    if result:
        return {'code': 200, 'message': '查找成功', 'data': result}
    else:
        raise HTTPException(status_code=404, detail='查找失败')


@statistics_router.get('/class_emp_time', response_model=StatisticsRespond, summary='班级平均就业时长')
async def class_employment_statistics(
        db=Depends(get_db),
        class_id: int = Query(None, description='输入班级查询'),
        current_user: CurrentUser = Depends(require_teacher)):
    result = get_class_employment(db, class_id)
    if result:
        return {'code': 200, 'message': '查找成功', 'data': result}
    else:
        raise HTTPException(status_code=404, detail='查找失败')
