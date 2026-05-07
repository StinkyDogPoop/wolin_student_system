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