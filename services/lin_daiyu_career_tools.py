"""
学生助手Agent — 求职工具集（简历优化 & 模拟面试 RAG 检索）
"""

import json
from pydantic import BaseModel, Field
from utils.logger import get_logger

logger = get_logger(__name__)

CAREER_KB_ID = "career_guidance"
CAREER_COLLECTION_FILE_CHUNKS = "kb_career_guidance_file_chunks"
CAREER_COLLECTION_QA_PAIRS = "kb_career_guidance_qa_pairs"

_rag_service = None


def _get_rag():
    global _rag_service
    if _rag_service is None:
        from services.ai.rag_service import RagService
        _rag_service = RagService()
    return _rag_service


class CareerKnowledgeInput(BaseModel):
    query: str = Field(description="检索查询词，应包含岗位、行业、面试类型等关键信息。例如：「互联网产品经理简历STAR法则」「国企财务岗面试常见问题」")


def create_career_tools():
    from langchain_core.tools import tool
    from database import SessionLocal
    from models.kb_document import KBDocument

    @tool("career_knowledge_search", args_schema=CareerKnowledgeInput)
    def career_knowledge_search(query: str) -> str:
        """
        当需要获取简历优化、面试技巧、STAR法则、行业面试题库等求职相关专业知识时调用。
        从求职指导知识库中检索最相关的文档片段和问答对。

        适用场景：
        - 简历优化时：检索简历写作规范、STAR法则示例、行业关键词
        - 模拟面试时：检索面试题库、评分标准、高分回答模板
        - 用户询问求职技巧时：检索对应职场的指导内容

        Args:
            query: 自然语言检索词

        Returns:
            JSON格式的检索结果，包含文档片段和问答对
        """
        try:
            rag = _get_rag()
            # 确保集合已加载（空集合创建后可能未加载）
            for coll in [CAREER_COLLECTION_FILE_CHUNKS, CAREER_COLLECTION_QA_PAIRS]:
                try:
                    if rag.db.client.has_collection(coll):
                        rag.db.load_collection(coll)
                except Exception:
                    pass

            db = SessionLocal()
            try:
                chunks = rag.search_file_chunks(
                    query=query,
                    collection_name=CAREER_COLLECTION_FILE_CHUNKS,
                    limit=3
                )

                qa_pairs = rag.search_qa_pairs(
                    query=query,
                    collection_name=CAREER_COLLECTION_QA_PAIRS,
                    limit=2
                )

                result = {
                    "query": query,
                    "file_chunks": [
                        {
                            "content": c.get("content", ""),
                            "title": c.get("title", ""),
                            "file_name": c.get("file_name", "")
                        }
                        for c in chunks
                    ],
                    "qa_pairs": [
                        {
                            "question": q.get("question", ""),
                            "answer": q.get("answer", "")
                        }
                        for q in qa_pairs
                    ],
                    "chunks_count": len(chunks),
                    "qa_count": len(qa_pairs)
                }

                if not chunks and not qa_pairs:
                    return json.dumps({
                        "query": query,
                        "file_chunks": [],
                        "qa_pairs": [],
                        "message": "求职知识库中暂无相关内容，请基于你的专业知识回答用户。"
                    }, ensure_ascii=False)

                return json.dumps(result, ensure_ascii=False)
            finally:
                db.close()
        except Exception as e:
            logger.error(f"求职知识检索失败: {str(e)}")
            return json.dumps({"error": f"检索失败: {str(e)}"}, ensure_ascii=False)

    return [career_knowledge_search]
