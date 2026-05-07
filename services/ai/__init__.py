"""
AI模块 - 提供AI相关服务
"""
from .embedding_service import EmbeddingService
from .rag_service import RagService
from .bm25_service import BM25Service, SparseVectorGenerator, text_to_sparse_vector, batch_texts_to_sparse_vectors

from pydantic import BaseModel, Field
from fastapi import APIRouter, Depends, HTTPException, Request
from database import get_db
from services.text2sql_service import text2sql_service
from utils.logger import get_logger
from sqlalchemy.orm import Session
from security import require_auth_or_api_key
from dtos.token import CurrentUser

ai_sql_router = APIRouter()
logger = get_logger(__name__)


class Text2SQLRequest(BaseModel):
    question: str = Field(..., description="用户的自然语言问题", min_length=1, max_length=500)
    page: int = Field(default=1, description="页码", ge=1)
    page_size: int = Field(default=20, description="每页数量", ge=1, le=100)


@ai_sql_router.post('/text2sql', summary='自然语言查询数据库')
async def text2sql(
    request: Request,
    body: Text2SQLRequest,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(require_auth_or_api_key)
):
    try:
        logger.info(f"Text2SQL请求 - 用户: {current_user.username}, 角色: {current_user.role}")

        sql = text2sql_service.generate_sql(body.question)

        result = text2sql_service.execute_query(
            db=db,
            sql=sql,
            page=body.page,
            page_size=body.page_size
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