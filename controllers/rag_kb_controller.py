"""RAG 知识库管理 API 控制器"""
import json
from typing import List, Optional
from fastapi import APIRouter, HTTPException, Depends, UploadFile, File, Form, BackgroundTasks
from sqlalchemy.orm import Session

from database import get_db
from services.ai.rag_service import RagService
from services.rag.knowledge_base_service import KnowledgeBaseService
from services.rag.document_ingestion_service import DocumentIngestionService
from services.rag.memory_service import MemoryService
from dtos.rag import (
    KnowledgeBaseCreateRequest, KnowledgeBaseUpdateRequest, KnowledgeBaseResponse,
    DocumentUploadResponse, DocumentStatusResponse,
    QAPairCreateRequest, QAPairBatchCreateRequest,
    RagAskRequestV2, RagHybridRequestV2, RagAnswerResponse, RagReference,
    ConversationSessionResponse, ConversationMessageResponse,
    UserPreferenceResponse, UserPreferenceUpdateRequest,
)
from dtos.token import CurrentUser
from security import require_auth_or_api_key
from utils.logger import get_logger

rag_kb_router = APIRouter()
logger = get_logger(__name__)

rag_service = None
ingestion_service = None


def _get_rag():
    global rag_service
    if rag_service is None:
        rag_service = RagService()
    return rag_service


def _get_ingestion():
    global ingestion_service
    if ingestion_service is None:
        ingestion_service = DocumentIngestionService()
    return ingestion_service


# ==================== 知识库管理 ====================

@rag_kb_router.post("/rag/knowledge-bases", summary="创建知识库")
async def create_kb(
    request: KnowledgeBaseCreateRequest,
    current_user: CurrentUser = Depends(require_auth_or_api_key),
    db: Session = Depends(get_db),
):
    try:
        kb_service = KnowledgeBaseService()
        kb = kb_service.create_kb(
            db=db,
            name=request.name,
            domain=request.domain,
            description=request.description,
            chunk_size=request.chunk_size or 1200,
            chunk_overlap=request.chunk_overlap or 120,
            chunk_method=request.chunk_method or "recursive",
            enable_hybrid=request.enable_hybrid if request.enable_hybrid is not None else True,
            created_by=current_user.username,
        )
        return {"code": 200, "message": "知识库创建成功", "data": {
            "kb_id": kb.kb_id, "name": kb.name, "domain": kb.domain,
            "description": kb.description, "status": kb.status,
        }}
    except Exception as e:
        logger.error(f"创建知识库失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@rag_kb_router.get("/rag/knowledge-bases", summary="列出知识库")
async def list_kbs(
    current_user: CurrentUser = Depends(require_auth_or_api_key),
    db: Session = Depends(get_db),
):
    kb_service = KnowledgeBaseService()
    kbs = kb_service.list_kbs(db)
    data = []
    for kb in kbs:
        data.append({
            "kb_id": kb.kb_id, "name": kb.name, "domain": kb.domain,
            "description": kb.description, "doc_count": kb.doc_count,
            "chunk_count": kb.chunk_count, "qa_count": kb.qa_count,
            "status": kb.status, "created_at": str(kb.created_at) if kb.created_at else None,
        })
    return {"code": 200, "message": "success", "data": data}


@rag_kb_router.get("/rag/knowledge-bases/{kb_id}", summary="获取知识库详情")
async def get_kb(
    kb_id: str,
    current_user: CurrentUser = Depends(require_auth_or_api_key),
    db: Session = Depends(get_db),
):
    kb_service = KnowledgeBaseService()
    kb = kb_service.get_kb(db, kb_id)
    if not kb:
        raise HTTPException(status_code=404, detail="知识库不存在")
    return {"code": 200, "message": "success", "data": {
        "kb_id": kb.kb_id, "name": kb.name, "domain": kb.domain,
        "description": kb.description, "doc_count": kb.doc_count,
        "chunk_count": kb.chunk_count, "qa_count": kb.qa_count,
        "status": kb.status, "created_at": str(kb.created_at) if kb.created_at else None,
    }}


@rag_kb_router.put("/rag/knowledge-bases/{kb_id}", summary="更新知识库")
async def update_kb(
    kb_id: str,
    request: KnowledgeBaseUpdateRequest,
    current_user: CurrentUser = Depends(require_auth_or_api_key),
    db: Session = Depends(get_db),
):
    kb_service = KnowledgeBaseService()
    kb = kb_service.update_kb(db, kb_id, **request.model_dump(exclude_none=True))
    if not kb:
        raise HTTPException(status_code=404, detail="知识库不存在")
    return {"code": 200, "message": "更新成功"}


@rag_kb_router.delete("/rag/knowledge-bases/{kb_id}", summary="删除知识库")
async def delete_kb(
    kb_id: str,
    current_user: CurrentUser = Depends(require_auth_or_api_key),
    db: Session = Depends(get_db),
):
    kb_service = KnowledgeBaseService()
    ok = kb_service.delete_kb(db, kb_id)
    if not ok:
        raise HTTPException(status_code=404, detail="知识库不存在")
    return {"code": 200, "message": "知识库已删除"}


@rag_kb_router.get("/rag/knowledge-bases/{kb_id}/stats", summary="知识库统计")
async def get_kb_stats(
    kb_id: str,
    current_user: CurrentUser = Depends(require_auth_or_api_key),
):
    kb_service = KnowledgeBaseService()
    stats = kb_service.get_kb_stats(kb_id)
    return {"code": 200, "message": "success", "data": stats}


# ==================== 文档管理 ====================

@rag_kb_router.post("/rag/knowledge-bases/{kb_id}/documents", summary="上传文档")
async def upload_document(
    kb_id: str,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    chunk_method: str = Form("recursive"),
    chunk_size: int = Form(1200),
    chunk_overlap: int = Form(120),
    current_user: CurrentUser = Depends(require_auth_or_api_key),
    db: Session = Depends(get_db),
):
    try:
        ingestion = _get_ingestion()
        file_content = await file.read()
        if not file_content:
            raise HTTPException(status_code=400, detail="文件为空")

        kb_service = KnowledgeBaseService()
        kb = kb_service.get_kb(db, kb_id)
        if not kb:
            raise HTTPException(status_code=404, detail="知识库不存在")

        # 同步保存文件 + 创建记录
        result = ingestion.ingest_document(
            db=db, kb_id=kb_id, file_content=file_content,
            original_filename=file.filename, user_id=current_user.username,
            chunk_method=chunk_method or kb.chunk_method,
            chunk_size=chunk_size, chunk_overlap=chunk_overlap,
            enable_hybrid=bool(kb.enable_hybrid),
        )
        if isinstance(result, dict) and "error" in result:
            raise HTTPException(status_code=400, detail=result["error"])

        doc_id = result["doc_id"]
        stored_path = result["file_path"]

        # 后台异步处理入库管线（解析→分块→向量化→入库）
        background_tasks.add_task(
            ingestion.run_pipeline_background,
            doc_id=doc_id,
            kb_id=kb_id,
            file_path=stored_path,
            chunk_method=chunk_method or kb.chunk_method,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            enable_hybrid=bool(kb.enable_hybrid),
        )

        return {"code": 200, "message": "文档已提交，后台处理中", "data": {"doc_id": doc_id}}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"上传文档失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@rag_kb_router.get("/rag/knowledge-bases/{kb_id}/documents", summary="列出文档")
async def list_documents(
    kb_id: str,
    current_user: CurrentUser = Depends(require_auth_or_api_key),
    db: Session = Depends(get_db),
):
    ingestion = _get_ingestion()
    docs = ingestion.list_documents(db, kb_id)
    data = []
    for d in docs:
        data.append({
            "doc_id": d.doc_id, "kb_id": d.kb_id,
            "original_filename": d.original_filename, "file_type": d.file_type,
            "file_size": d.file_size, "status": d.status, "progress": d.progress,
            "chunk_count": d.chunk_count, "error_message": d.error_message,
            "created_at": str(d.created_at) if d.created_at else None,
        })
    return {"code": 200, "message": "success", "data": data}


@rag_kb_router.get("/rag/knowledge-bases/{kb_id}/documents/{doc_id}", summary="文档状态")
async def get_document_status(
    kb_id: str,
    doc_id: str,
    current_user: CurrentUser = Depends(require_auth_or_api_key),
    db: Session = Depends(get_db),
):
    ingestion = _get_ingestion()
    doc = ingestion.get_document_status(db, doc_id)
    if not doc:
        raise HTTPException(status_code=404, detail="文档不存在")
    return {"code": 200, "message": "success", "data": {
        "doc_id": doc.doc_id, "kb_id": doc.kb_id,
        "original_filename": doc.original_filename,
        "status": doc.status, "progress": doc.progress,
        "chunk_count": doc.chunk_count, "error_message": doc.error_message,
        "created_at": str(doc.created_at) if doc.created_at else None,
    }}


@rag_kb_router.delete("/rag/knowledge-bases/{kb_id}/documents/{doc_id}", summary="删除文档")
async def delete_document(
    kb_id: str,
    doc_id: str,
    current_user: CurrentUser = Depends(require_auth_or_api_key),
    db: Session = Depends(get_db),
):
    ingestion = _get_ingestion()
    ok = ingestion.delete_document(db, doc_id)
    if not ok:
        raise HTTPException(status_code=404, detail="文档不存在")
    return {"code": 200, "message": "文档已删除"}


# ==================== QA 对管理 ====================

@rag_kb_router.post("/rag/knowledge-bases/{kb_id}/qa-pairs", summary="添加QA对")
async def add_qa_pairs(
    kb_id: str,
    request: QAPairBatchCreateRequest,
    current_user: CurrentUser = Depends(require_auth_or_api_key),
    db: Session = Depends(get_db),
):
    try:
        kb_service = KnowledgeBaseService()
        kb = kb_service.get_kb(db, kb_id)
        if not kb:
            raise HTTPException(status_code=404, detail="知识库不存在")

        rag = _get_rag()
        # 批量向量化并入库 QA 对
        questions = [qa.question for qa in request.qa_pairs]
        embeddings = rag.embedding_service.generate_embeddings_batch(questions, batch_size=25)
        if not embeddings:
            raise HTTPException(status_code=500, detail="向量化失败")

        qa_coll = kb_service._collection_name(kb_id, "qa_pairs")
        qa_data = []
        for i, qa in enumerate(request.qa_pairs):
            item = {
                "question": qa.question,
                "answer": qa.answer,
                "reasoning": qa.reasoning or "",
                "vector": embeddings[i],
            }
            if kb.enable_hybrid:
                sparse = rag.bm25_generator.generate_sparse_vector(qa.question, questions)
                item["sparse_vector"] = sparse
            qa_data.append(item)

        # 确保 Collection 存在（防止 Milvus 重启丢数据）
        rag.db.ensure_qa_collection(qa_coll, with_sparse=bool(kb.enable_hybrid))
        rag.db.insert_qa_pairs(qa_coll, qa_data)

        # 入库后确保索引存在
        rag.db.ensure_hybrid_indexes(qa_coll)

        kb.qa_count = (kb.qa_count or 0) + len(qa_data)
        db.commit()

        return {"code": 200, "message": f"已添加 {len(qa_data)} 个QA对"}
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"添加QA对失败: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ==================== 对话会话 ====================


# ==================== 对话会话 ====================

@rag_kb_router.post("/rag/sessions", summary="创建对话会话")
async def create_session(
    kb_id: Optional[str] = Form(None),
    title: Optional[str] = Form(None),
    current_user: CurrentUser = Depends(require_auth_or_api_key),
    db: Session = Depends(get_db),
):
    memory = MemoryService()
    sid = memory.generate_session_id()
    session = memory.get_or_create_session(db, sid, current_user.username, kb_id=kb_id, title=title)
    return {"code": 200, "message": "success", "data": {
        "session_id": session.session_id, "kb_id": session.kb_id,
        "title": session.title, "message_count": session.message_count,
    }}


@rag_kb_router.get("/rag/sessions", summary="列出会话")
async def list_sessions(
    current_user: CurrentUser = Depends(require_auth_or_api_key),
    db: Session = Depends(get_db),
):
    memory = MemoryService()
    sessions = memory.list_sessions(db, current_user.username)
    data = [{
        "session_id": s.session_id, "kb_id": s.kb_id, "title": s.title,
        "message_count": s.message_count,
        "created_at": str(s.created_at) if s.created_at else None,
        "updated_at": str(s.updated_at) if s.updated_at else None,
    } for s in sessions]
    return {"code": 200, "message": "success", "data": data}


@rag_kb_router.get("/rag/sessions/{session_id}", summary="获取会话消息")
async def get_session_messages(
    session_id: str,
    current_user: CurrentUser = Depends(require_auth_or_api_key),
    db: Session = Depends(get_db),
):
    memory = MemoryService()
    messages = memory.get_recent_messages(db, session_id, limit=50)
    data = [{
        "role": m.role, "content": m.content[:500],
        "rewritten_query": m.rewritten_query,
        "sources": json.loads(m.sources) if m.sources else None,
        "created_at": str(m.created_at) if m.created_at else None,
    } for m in messages]
    return {"code": 200, "message": "success", "data": data}


@rag_kb_router.delete("/rag/sessions/{session_id}", summary="删除会话")
async def delete_session(
    session_id: str,
    current_user: CurrentUser = Depends(require_auth_or_api_key),
    db: Session = Depends(get_db),
):
    memory = MemoryService()
    ok = memory.delete_session(db, session_id)
    if not ok:
        raise HTTPException(status_code=404, detail="会话不存在")
    return {"code": 200, "message": "会话已删除"}


# ==================== 用户偏好 ====================

@rag_kb_router.get("/rag/preferences", summary="获取用户偏好")
async def get_preferences(
    current_user: CurrentUser = Depends(require_auth_or_api_key),
    db: Session = Depends(get_db),
):
    memory = MemoryService()
    pref = memory.get_preferences(db, current_user.username)
    preferred = json.loads(pref.preferred_kbs) if pref.preferred_kbs else []
    return {"code": 200, "message": "success", "data": {
        "default_kb_id": pref.default_kb_id,
        "preferred_kbs": preferred,
        "search_top_k": pref.search_top_k,
        "search_alpha": pref.search_alpha,
        "enable_rerank": bool(pref.enable_rerank),
        "enable_query_rewriting": bool(pref.enable_query_rewriting),
        "enable_memory": bool(pref.enable_memory),
    }}


@rag_kb_router.put("/rag/preferences", summary="更新用户偏好")
async def update_preferences(
    request: UserPreferenceUpdateRequest,
    current_user: CurrentUser = Depends(require_auth_or_api_key),
    db: Session = Depends(get_db),
):
    memory = MemoryService()
    pref = memory.update_preferences(db, current_user.username, **request.model_dump(exclude_none=True))
    return {"code": 200, "message": "偏好已更新"}
