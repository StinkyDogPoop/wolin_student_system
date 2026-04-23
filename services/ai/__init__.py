"""
AI模块 - Text2SQL 自然语言查询接口
"""
from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException
from database import get_db
from services.text2sql_service import text2sql_service
from utils.logger import get_logger
from sqlalchemy.orm import Session

ai_sql_router = APIRouter()
logger = get_logger(__name__)


class Text2SQLRequest(BaseModel):
    """Text2SQL请求模型"""
    question: str = Field(..., description="用户的自然语言问题", min_length=1, max_length=500)
    page: int = Field(default=1, description="页码", ge=1)
    page_size: int = Field(default=20, description="每页数量", ge=1, le=100)


@ai_sql_router.post('/text2sql', summary='自然语言查询数据库')
async def text2sql(
    request: Text2SQLRequest,
    db: Session = Depends(get_db)
):
    """
    自然语言转SQL查询接口

    - 用户输入自然语言问题
    - 系统转换为SQL并执行查询
    - 返回分页结果

    示例问题：
    - "查询所有学生的姓名和年龄"
    - "查询成绩大于90分的学生"
    - "查询每个班级的学生数量"
    - "查询就业学生的公司名称和薪资"
    """
    try:
        # 生成SQL
        sql = text2sql_service.generate_sql(request.question)

        # 执行查询
        result = text2sql_service.execute_query(
            db=db,
            sql=sql,
            page=request.page,
            page_size=request.page_size
        )

        return {
            'code': 200,
            'message': '查询成功',
            'data': result
        }

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Text2SQL查询异常: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))
