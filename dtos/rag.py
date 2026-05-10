from pydantic import BaseModel
from typing import List, Optional, Dict, Any


class RagQuestionRequest(BaseModel):
    question: str
    top_k_chunks: Optional[int] = 3
    top_k_qa: Optional[int] = 2


class RagHybridRequest(BaseModel):
    question: str
    documents: List[str]
    qa_pairs: List[Dict[str, str]]
    top_k_chunks: Optional[int] = 3
    top_k_qa: Optional[int] = 2
    alpha: Optional[float] = 0.7


class RagReference(BaseModel):
    type: str
    title: Optional[str] = None
    content: Optional[str] = None
    source: Optional[str] = None
    chunk_index: Optional[int] = None
    question: Optional[str] = None
    answer: Optional[str] = None
    reasoning: Optional[str] = None
    score_type: Optional[str] = None


class RagAnswerResponse(BaseModel):
    code: int = 200
    message: str = "success"
    data: Optional[dict] = None
    question: str
    answer: str
    references: List[RagReference]
    chunks_count: int
    qa_pairs_count: int
    search_type: Optional[str] = None


# ==================== 知识库管理 DTO ====================

class KnowledgeBaseCreateRequest(BaseModel):
    name: str
    domain: Optional[str] = None
    description: Optional[str] = None
    chunk_size: Optional[int] = 1200
    chunk_overlap: Optional[int] = 120
    chunk_method: Optional[str] = "recursive"
    enable_hybrid: Optional[bool] = True


class KnowledgeBaseUpdateRequest(BaseModel):
    name: Optional[str] = None
    domain: Optional[str] = None
    description: Optional[str] = None
    chunk_size: Optional[int] = None
    chunk_overlap: Optional[int] = None


class KnowledgeBaseResponse(BaseModel):
    kb_id: str
    name: str
    domain: Optional[str] = None
    description: Optional[str] = None
    doc_count: int = 0
    chunk_count: int = 0
    qa_count: int = 0
    status: str = "active"
    created_at: Optional[str] = None


# ==================== 文档管理 DTO ====================

class DocumentUploadResponse(BaseModel):
    doc_id: str
    kb_id: str
    original_filename: str
    file_type: str
    file_size: int
    status: str
    progress: int


class DocumentStatusResponse(BaseModel):
    doc_id: str
    kb_id: str
    original_filename: str
    status: str
    progress: int
    chunk_count: int = 0
    error_message: Optional[str] = None
    created_at: Optional[str] = None


# ==================== QA 对 DTO ====================

class QAPairCreateRequest(BaseModel):
    question: str
    answer: str
    reasoning: Optional[str] = None


class QAPairBatchCreateRequest(BaseModel):
    qa_pairs: List[QAPairCreateRequest]


# ==================== 问答 V2 DTO ====================

class RagAskRequestV2(BaseModel):
    question: str
    kb_id: Optional[str] = None
    session_id: Optional[str] = None
    top_k_chunks: Optional[int] = 3
    top_k_qa: Optional[int] = 2
    enable_rerank: Optional[bool] = True
    enable_query_rewriting: Optional[bool] = True


class RagHybridRequestV2(BaseModel):
    question: str
    kb_id: Optional[str] = None
    session_id: Optional[str] = None
    top_k_chunks: Optional[int] = 3
    top_k_qa: Optional[int] = 2
    alpha: Optional[float] = 0.7
    enable_rerank: Optional[bool] = True
    enable_query_rewriting: Optional[bool] = True


# ==================== 对话会话 DTO ====================

class ConversationSessionResponse(BaseModel):
    session_id: str
    kb_id: Optional[str] = None
    title: Optional[str] = None
    message_count: int = 0
    created_at: Optional[str] = None
    updated_at: Optional[str] = None


class ConversationMessageResponse(BaseModel):
    role: str
    content: str
    rewritten_query: Optional[str] = None
    sources: Optional[List[dict]] = None
    created_at: Optional[str] = None


# ==================== 用户偏好 DTO ====================

class UserPreferenceResponse(BaseModel):
    default_kb_id: Optional[str] = None
    preferred_kbs: Optional[List[str]] = None
    search_top_k: int = 3
    search_alpha: float = 0.7
    enable_rerank: bool = True
    enable_query_rewriting: bool = True
    enable_memory: bool = True


class UserPreferenceUpdateRequest(BaseModel):
    default_kb_id: Optional[str] = None
    preferred_kbs: Optional[List[str]] = None
    search_top_k: Optional[int] = None
    search_alpha: Optional[float] = None
    enable_rerank: Optional[bool] = None
    enable_query_rewriting: Optional[bool] = None
    enable_memory: Optional[bool] = None