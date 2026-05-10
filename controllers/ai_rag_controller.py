from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session

from database import get_db
from services.ai.rag_service import RagService
from dtos.rag import (
    RagQuestionRequest, RagHybridRequest, RagAnswerResponse, RagReference,
    RagAskRequestV2, RagHybridRequestV2,
)
from dtos.token import CurrentUser
from security import require_auth_or_api_key
from utils.logger import get_logger

rag_router = APIRouter()
logger = get_logger(__name__)

rag_service = None


def get_rag_service():
    global rag_service
    if rag_service is None:
        try:
            rag_service = RagService()
        except Exception as e:
            logger.error(f"RAG服务初始化失败: {str(e)}")
            raise HTTPException(status_code=500, detail="RAG服务初始化失败")
    return rag_service


@rag_router.post("/rag/ask", response_model=RagAnswerResponse, summary='RAG问答(密集向量)')
async def rag_ask(
    request: RagQuestionRequest,
    current_user: CurrentUser = Depends(require_auth_or_api_key)
):
    try:
        rag = get_rag_service()

        result = rag.ask(
            question=request.question,
            top_k_chunks=request.top_k_chunks,
            top_k_qa=request.top_k_qa
        )

        references = [RagReference(**ref) for ref in result["references"]]

        return RagAnswerResponse(
            question=result["question"],
            answer=result["answer"],
            references=references,
            chunks_count=result["chunks_count"],
            qa_pairs_count=result["qa_pairs_count"]
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"RAG问答失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"问答失败: {str(e)}")


@rag_router.post("/rag/ask/hybrid", response_model=RagAnswerResponse, summary='RAG问答(混合向量)')
async def rag_ask_hybrid(
    request: RagHybridRequest,
    current_user: CurrentUser = Depends(require_auth_or_api_key)
):
    try:
        rag = get_rag_service()

        result = rag.ask_hybrid(
            question=request.question,
            documents=request.documents,
            qa_pairs=request.qa_pairs,
            top_k_chunks=request.top_k_chunks,
            top_k_qa=request.top_k_qa,
            alpha=request.alpha
        )

        references = [RagReference(**ref) for ref in result["references"]]

        return RagAnswerResponse(
            question=result["question"],
            answer=result["answer"],
            references=references,
            chunks_count=result["chunks_count"],
            qa_pairs_count=result["qa_pairs_count"],
            search_type=result.get("search_type")
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"混合RAG问答失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"问答失败: {str(e)}")


@rag_router.post("/rag/ask/v2", response_model=RagAnswerResponse, summary='RAG问答V2(多KB/记忆/重排/改写)')
async def rag_ask_v2(
    request: RagAskRequestV2,
    current_user: CurrentUser = Depends(require_auth_or_api_key),
    db: Session = Depends(get_db),
):
    try:
        rag = get_rag_service()

        result = rag.ask(
            question=request.question,
            top_k_chunks=request.top_k_chunks,
            top_k_qa=request.top_k_qa,
            kb_id=request.kb_id,
            session_id=request.session_id,
            enable_rerank=request.enable_rerank if request.enable_rerank is not None else True,
            enable_query_rewriting=request.enable_query_rewriting if request.enable_query_rewriting is not None else True,
            db_session=db,
        )

        references = [RagReference(**ref) for ref in result["references"]]
        return RagAnswerResponse(
            question=result["question"],
            answer=result["answer"],
            references=references,
            chunks_count=result["chunks_count"],
            qa_pairs_count=result["qa_pairs_count"],
            data={"session_id": result.get("session_id")}
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.exception(f"RAG v2 问答失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"问答失败: {str(e)}")
async def rag_ask_hybrid_v2(
    request: RagHybridRequestV2,
    current_user: CurrentUser = Depends(require_auth_or_api_key),
    db: Session = Depends(get_db),
):
    try:
        rag = get_rag_service()

        result = rag.ask_hybrid(
            question=request.question,
            top_k_chunks=request.top_k_chunks,
            top_k_qa=request.top_k_qa,
            alpha=request.alpha,
            kb_id=request.kb_id,
            session_id=request.session_id,
            enable_rerank=request.enable_rerank if request.enable_rerank is not None else True,
            enable_query_rewriting=request.enable_query_rewriting if request.enable_query_rewriting is not None else True,
            db_session=db,
        )

        references = [RagReference(**ref) for ref in result["references"]]
        return RagAnswerResponse(
            question=result["question"],
            answer=result["answer"],
            references=references,
            chunks_count=result["chunks_count"],
            qa_pairs_count=result["qa_pairs_count"],
            search_type=result.get("search_type"),
            data={"session_id": result.get("session_id")}
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"混合RAG v2 问答失败: {str(e)}")
        raise HTTPException(status_code=500, detail=f"问答失败: {str(e)}")


@rag_router.get("/rag/health", summary='RAG服务健康检查')
async def rag_health(
    current_user: CurrentUser = Depends(require_auth_or_api_key)
):
    try:
        rag = get_rag_service()
        return {"status": "healthy", "message": "RAG服务运行正常"}
    except Exception as e:
        logger.error(f"RAG服务健康检查失败: {str(e)}")
        raise HTTPException(status_code=503, detail="RAG服务不可用")