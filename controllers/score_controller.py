from database import get_db
from fastapi import APIRouter, HTTPException, Path, Depends, Query
from services.score_service import get_score, score_registration, score_update, score_delete
from dtos.score import ScoresRespond, ScoreRegistration
from dtos.token import CurrentUser
from middleware.permission import require_teacher
from security import require_auth_or_api_key

score_router = APIRouter()


@score_router.get('/{stu_id}', summary='学生ID查询成绩', response_model=ScoresRespond)
async def get_score_api(
        db=Depends(get_db),
        stu_id: int = Path(..., title='输入学生id查询成绩'),
        current_user: CurrentUser = Depends(require_auth_or_api_key)):
    result = get_score(db, stu_id)
    if result:
        return {'code': 200, 'message': '查找成功', 'data': result}
    else:
        raise HTTPException(status_code=404, detail='对象不存在')


@score_router.post('/score_add', summary='成绩录入', response_model=ScoresRespond)
async def registration_score(
        sco: ScoreRegistration,
        db=Depends(get_db),
        current_user: CurrentUser = Depends(require_teacher)):
    result = score_registration(db, sco)
    if result:
        return {'code': 200, 'message': '创建成功', 'data': result}
    else:
        raise HTTPException(status_code=400, detail='添加对象不存在或重复添加')


@score_router.put('/score_update', summary='成绩修改', response_model=ScoresRespond)
async def score_update_api(
        sco: ScoreRegistration,
        db=Depends(get_db),
        current_user: CurrentUser = Depends(require_teacher)):
    result = score_update(db, sco)
    if result:
        return {'code': 200, 'message': '更新成功', 'data': result}
    else:
        raise HTTPException(status_code=404, detail='对象不存在')


@score_router.delete('/score_del', summary='删除成绩', response_model=ScoresRespond)
async def score_delete_api(
        stu_id: int = Query(..., description='输入学生id'),
        exam_order: int = Query(0, description='输入考试次序，0删除全部数据'),
        db=Depends(get_db),
        current_user: CurrentUser = Depends(require_teacher)):
    result = score_delete(db, stu_id, exam_order)
    if result:
        return {'code': 200, 'message': '删除成功', 'data': result}
    else:
        raise HTTPException(status_code=404, detail='对象不存在')
