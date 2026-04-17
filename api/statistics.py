from dao import statistics
from database import get_db
from fastapi import APIRouter, HTTPException,Depends,Query,Path
from dao.statistics import employment_information,stu_employ_time,class_employment
from schemas.statistics import StatisticsRespond,StudentOver18Response
from fastapi.security import HTTPAuthorizationCredentials
from schemas.Token import security

statistics_router=APIRouter()




@statistics_router.get("/age_obove18",summary='超过18岁学员统计',response_model=StudentOver18Response)
async def get_over18_students(db=Depends(get_db),class_id:int=Query(None,description="班级id"),token: HTTPAuthorizationCredentials = Depends(security)):
    real_token = token.credentials
    data=statistics.get_over18_students(db,class_id)
    return {'code':200,'message':'查找成功','count':len(data),"data":data}

@statistics_router.get("/score_over", summary='每次考试高于某分学生')
async def get_students_all_exams_above(db=Depends(get_db),num:int=Query(70,description="分数"),token: HTTPAuthorizationCredentials = Depends(security)):
    real_token = token.credentials
    data = statistics.get_students_all_exams_above(db,num)
    return {'code':200,'message':'查找成功',"data": data}

@statistics_router.get("/score_lower60", summary='有几次不及格的学生')
async def get_lower60_students(db=Depends(get_db),n:int=Query(2,description="不及格次数"),token: HTTPAuthorizationCredentials = Depends(security)):
    real_token = token.credentials
    data=statistics.get_lower60_students(db,n)
    return {'code':200,'message':'查找成功',"data":data}
        # statics=db.query(Student).filter(Student.age>30).all()

@statistics_router.get("/class_avg_score",summary='班级考试平均分')
async def get_avg_everyscore_by_class(db=Depends(get_db),exam_order:int=Query(None,description="考试次序"),token: HTTPAuthorizationCredentials = Depends(security)):
    real_token = token.credentials
    data=statistics.get_avg_everyscore_by_class(db,exam_order)
    return {'code':200,'message':'查找成功',"data":data}



@statistics_router.get("/stu_count/{class_id}",summary='班级人数')
async def get_count_by_class_gender(db=Depends(get_db),class_id:int=Path(description="班级id"),token: HTTPAuthorizationCredentials = Depends(security)):
    real_token = token.credentials
    data=statistics.get_count_by_class_gender(db,class_id)
    if data:
        return {'code':200,'message':'查找成功',"data":data}
    else:
        raise HTTPException(status_code=404,detail='班级不存在或已被删除')



# ===================== 1. 根据就业薪资排序查询接口 =====================
@statistics_router.get('/salary_rank', response_model=StatisticsRespond,summary='就业薪资排序')
async def salary_statistics(
        db=Depends(get_db),  # 依赖注入：获取数据库连接
        rank: str = Query('desc', description='输入desc降序查询，asc升序查询'),  # 排序方式，默认降序
        ranking: int = Query(None, description='输入数字查询该名次前的学生信息'),
        token: HTTPAuthorizationCredentials = Depends(security)
):
    real_token = token.credentials
    """
    接口功能：根据就业薪资高低排序，查询学生就业信息（支持薪资排名截取）
    """
    # 调用底层函数，传入db、排序方式、截取条数，获取查询结果
    result = employment_information(db, rank, ranking)

    # 判断结果是否存在
    if result:
        # 存在：返回成功响应（状态码200+提示信息+数据）
        return {'code': 200, 'message': '查找成功', 'data': result}
    else:
        # 不存在：抛出404异常，提示查找失败
        raise HTTPException(status_code=404, detail='查找失败')


# ===================== 2. 根据学生/班级查询就业时长接口 =====================
@statistics_router.get('/emp_time', response_model=StatisticsRespond,summary='就业时长')
async def employ_time_statistics(
        db=Depends(get_db),  # 获取数据库连接
        stu_id: int = Query(None, description='输入学生id查询'),  # 学生id，默认为空（可不传）
        class_id: int = Query(None, description='输入班级id查询'),  # 班级id，默认为空（可不传）
        rank: str = Query('desc', description='输入desc降序查询，asc升序查询'),  # 就业时长排序
        ranking: int = Query(None, description='输入数字查询该名次前的学生就业时间信息'),
        token: HTTPAuthorizationCredentials = Depends(security)
):
    real_token = token.credentials
    """
    接口功能：按学生id、班级任意条件查询就业时长，支持排序+截取排名
    """
    # 调用底层函数，按条件查询学生就业时长数据
    result = stu_employ_time(db, stu_id, class_id, rank, ranking)

    if result:
        return {'code': 200, 'message': '查找成功', 'data': result}
    else:
        raise HTTPException(status_code=404, detail='查找失败')


# ===================== 3. 统计单个班级平均就业时长接口 =====================
@statistics_router.get('/class_emp_time', response_model=StatisticsRespond,summary='班级平均就业时长')
async def class_employment_statistics(
        db=Depends(get_db),
        class_id: int = Query(None, description='输入班级查询'),
        token: HTTPAuthorizationCredentials = Depends(security)
):
    real_token = token.credentials
    """
    接口功能：统计指定班级的平均就业时长（只统计进入就业阶段、有offer的学生）
    """
    # 调用底层函数，查询班级平均就业时长
    result = class_employment(db, class_id)

    if result:
        return {'code': 200, 'message': '查找成功', 'data': result}
    else:
        raise HTTPException(status_code=404, detail='查找失败')