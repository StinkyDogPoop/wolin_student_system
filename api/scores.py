from database import get_db
from fastapi import APIRouter, HTTPException, Path,Depends,Query
from dao import score
from schemas.score import ScoresRespond,ScoreRegistration
from fastapi.security import HTTPAuthorizationCredentials
from schemas.Token import security
# 创建子路由模型
# 创建成绩模块的路由对象
score_router = APIRouter()


# ===================== 1. 根据学生ID查询学生所有考试成绩接口 =====================
# 获取指定学生的全部考核成绩，响应包含：考试成绩、平均分、最高分、最低分
@score_router.get('/{stu_id}',summary='学生ID查询成绩', response_model=ScoresRespond)
async def get_score(
        db=Depends(get_db),  # 依赖注入，获取数据库连接
        stu_id: int = Path(..., title='输入学生id查询成绩'),  # 路径参数：学生ID，必传
        token: HTTPAuthorizationCredentials = Depends(security)
):
    real_token = token.credentials
    # 调用底层score模块的get_score函数，查询学生成绩及统计信息
    result = score.get_score(db, stu_id)

    # 判断是否查询到成绩数据
    if result:
        # 查询成功，返回200、成功信息和成绩数据
        return {'code': 200, 'message': '查找成功', 'data': result}
    else:
        # 未查询到学生/成绩，抛出404异常
        raise HTTPException(status_code=404, detail='对象不存在')


# ===================== 2. 学生成绩录入接口 =====================
@score_router.post('/score_add',summary='成绩录入', response_model=ScoresRespond)
async def registration_score(
        sco: ScoreRegistration,  # 请求体参数：接收前端传入的成绩信息
        db=Depends(get_db),
        token: HTTPAuthorizationCredentials = Depends(security)
):
    real_token = token.credentials
    # 调用底层函数，执行成绩录入操作
    result = score.score_registration(db, sco)

    if result:
        # 录入成功，返回200
        return {'code': 200, 'message': '创建成功', 'data': result}
    else:
        # 录入失败（重复/参数错误），抛出400异常
        raise HTTPException(status_code=400, detail='添加对象不存在或重复添加')


# ===================== 3. 学生成绩更新接口 =====================
@score_router.put('/score_update',summary='成绩修改', response_model=ScoresRespond)
async def score_update(
        sco: ScoreRegistration,  # 请求体：传入要更新的成绩数据
        db=Depends(get_db),
        token: HTTPAuthorizationCredentials = Depends(security)
):
    real_token = token.credentials
    # 调用底层函数，执行成绩更新
    result = score.score_update(db, sco)
    print(result)  # 打印结果，用于调试

    if result:
        # 更新成功，返回200
        return {'code': 200, 'message': '更新成功', 'data': result}
    else:
        # 未找到对应成绩记录，抛出404异常
        raise HTTPException(status_code=404, detail='对象不存在')


# ===================== 4. 学生成绩删除（软删除）接口 =====================
@score_router.delete('/score_del', summary='删除成绩',response_model=ScoresRespond)
async def score_delete(
        stu_id: int = Query(..., description='输入学生id'),  # 查询参数：学生ID，必传
        exam_order: int = Query(0, description='输入考试次序，0删除全部数据'),  # 考试序号，0删全部
        db=Depends(get_db),
        token: HTTPAuthorizationCredentials = Depends(security)
):
    real_token = token.credentials
    # 调用底层函数，执行成绩软删除
    result = score.score_delete(db, stu_id, exam_order)

    if result:
        # 删除成功，返回200
        return {'code': 200, 'message': '删除成功', 'data': result}
    else:
        # 未找到数据，抛出404异常
        raise HTTPException(status_code=404, detail='对象不存在')