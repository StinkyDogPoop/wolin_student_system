"""RAG 问答服务 — 多知识库支持 + 查询改写 + 重排序 + 对话记忆"""
import os
from typing import List, Dict, Any, Optional
from dotenv import load_dotenv

load_dotenv()

from repositories.vector_db import VectorDatabase
from services.ai.embedding_service import EmbeddingService
from services.ai.bm25_service import SparseVectorGenerator
from services.rag.knowledge_base_service import KnowledgeBaseService
from services.rag.rerank_service import RerankService
from services.rag.memory_service import MemoryService
from services.rag.query_rewriting_service import QueryRewritingService
from utils.logger import get_logger

logger = get_logger(__name__)

DEFAULT_SYSTEM_PROMPT = "你是一个知识渊博、回答准确的AI知识问答助手。请根据参考内容回答用户的问题。"


class RagService:
    def __init__(
        self,
        db: Optional[VectorDatabase] = None,
        embedding_service: Optional[EmbeddingService] = None,
        llm_model: str = "qwen-plus"
    ):
        self.db = db or VectorDatabase()
        self.embedding_service = embedding_service or EmbeddingService()
        self.bm25_generator = SparseVectorGenerator()
        self.llm_model = llm_model
        from openai import OpenAI
        self.llm_client = OpenAI(
            api_key=os.getenv('DASHSCOPE_API_KEY'),
            base_url="https://dashscope.aliyuncs.com/compatible-mode/v1"
        )
        self.kb_service = KnowledgeBaseService(self.db)
        self.rerank_service = RerankService()
        self.memory_service = MemoryService()
        self.query_rewriting_service = QueryRewritingService()
        self._load_collections()

    def _load_collections(self):
        for collection in self.db.list_collections():
            try:
                self.db.load_collection(collection_name=collection)
            except Exception:
                pass

    def _get_kb_info(self, db_session, kb_id: str = None) -> dict:
        """获取 KB 信息用于构建 Prompt"""
        if not kb_id or not db_session:
            return None
        kb = self.kb_service.get_kb(db_session, kb_id)
        if kb:
            return {"name": kb.name, "domain": kb.domain, "description": kb.description}
        return None

    def _resolve_kb(self, db_session, kb_id: str = None) -> str:
        """解析目标 KB ID：指定则用指定，否则自动选第一个有数据的活跃 KB"""
        if kb_id:
            return kb_id
        if db_session:
            kbs = self.kb_service.list_kbs(db_session)
            if not kbs:
                return None
            # 优先选有实际向量数据的 KB，避免选中空 Collection
            for kb in kbs:
                stats = self.kb_service.get_kb_stats(kb.kb_id)
                if stats.get("chunk_count", 0) > 0 or stats.get("qa_count", 0) > 0:
                    logger.info(f"[RAG] 自动选择有数据的 KB: {kb.name} ({kb.kb_id}), "
                                f"chunks={stats['chunk_count']}, qa={stats['qa_count']}")
                    return kb.kb_id
            # 所有 KB 都为空，fallback 到第一个
            logger.warning(f"[RAG] 所有 KB 均无数据，fallback 到第一个: {kbs[0].name} ({kbs[0].kb_id})")
            return kbs[0].kb_id
        return None

    def _chunks_coll(self, kb_id: str) -> str:
        return self.kb_service._collection_name(kb_id, "file_chunks")

    def _qa_coll(self, kb_id: str) -> str:
        return self.kb_service._collection_name(kb_id, "qa_pairs")

    # ==================== 检索方法 ====================

    def search_file_chunks(
        self,
        query: str,
        collection_name: str = "file_chunks",
        limit: int = 3
    ) -> List[Dict[str, Any]]:
        query_vector = self.embedding_service.generate_embedding(query)
        if not query_vector:
            return []

        res = self.db.search(
            collection_name=collection_name,
            query_vectors=[query_vector],
            limit=limit
        )

        results = []
        if res:
            for hits in res:
                for hit in hits:
                    entity = hit.get("entity", {})
                    results.append({
                        "id": hit.get("id"),
                        "content": entity.get("content", ""),
                        "parent_content": entity.get("parent_content", ""),
                        "title": entity.get("title", ""),
                        "file_name": entity.get("file_name", ""),
                        "chunk_index": entity.get("chunk_index", 0),
                        "distance": hit.get("distance", 0)
                    })
        return results

    def search_qa_pairs(
        self,
        query: str,
        collection_name: str = "qa_pairs",
        limit: int = 2
    ) -> List[Dict[str, Any]]:
        query_vector = self.embedding_service.generate_embedding(query)
        if not query_vector:
            return []

        res = self.db.search(
            collection_name=collection_name,
            query_vectors=[query_vector],
            limit=limit
        )

        results = []
        if res:
            for hits in res:
                for hit in hits:
                    results.append({
                        "id": hit.get("id"),
                        "question": hit.get("entity", {}).get("question", ""),
                        "answer": hit.get("entity", {}).get("answer", ""),
                        "reasoning": hit.get("entity", {}).get("reasoning", ""),
                        "distance": hit.get("distance", 0)
                    })
        return results

    def search_hybrid_file_chunks(
        self,
        query: str,
        documents: List[str],
        collection_name: str = "file_chunks",
        limit: int = 3,
        alpha: float = 0.7
    ) -> List[Dict[str, Any]]:
        query_vector = self.embedding_service.generate_embedding(query)
        if not query_vector:
            return []

        sparse_vector = self.bm25_generator.generate_sparse_vector(query, documents)

        res = self.db.search_hybrid(
            collection_name=collection_name,
            dense_vectors=[query_vector],
            sparse_vectors=[sparse_vector],
            limit=limit,
            alpha=alpha
        )

        results = []
        if res:
            for hits in res:
                for hit in hits:
                    entity = hit.get("entity", {})
                    results.append({
                        "id": hit.get("id"),
                        "content": entity.get("content", ""),
                        "parent_content": entity.get("parent_content", ""),
                        "title": entity.get("title", ""),
                        "file_name": entity.get("file_name", ""),
                        "chunk_index": entity.get("chunk_index", 0),
                        "distance": hit.get("distance", 0),
                        "score_type": "hybrid"
                    })
        return results

    def search_hybrid_qa_pairs(
        self,
        query: str,
        qa_pairs: List[Dict[str, str]],
        collection_name: str = "qa_pairs",
        limit: int = 2,
        alpha: float = 0.7
    ) -> List[Dict[str, Any]]:
        query_vector = self.embedding_service.generate_embedding(query)
        if not query_vector:
            return []

        questions = [qa.get("question", "") for qa in qa_pairs]
        sparse_vector = self.bm25_generator.generate_sparse_vector(query, questions)

        res = self.db.search_hybrid(
            collection_name=collection_name,
            dense_vectors=[query_vector],
            sparse_vectors=[sparse_vector],
            limit=limit,
            alpha=alpha
        )

        results = []
        if res:
            for hits in res:
                for hit in hits:
                    results.append({
                        "id": hit.get("id"),
                        "question": hit.get("entity", {}).get("question", ""),
                        "answer": hit.get("entity", {}).get("answer", ""),
                        "reasoning": hit.get("entity", {}).get("reasoning", ""),
                        "distance": hit.get("distance", 0),
                        "score_type": "hybrid"
                    })
        return results

    # ==================== Prompt 构建 ====================

    def build_prompt(
        self,
        query: str,
        file_chunks: List[Dict[str, Any]],
        qa_pairs: List[Dict[str, Any]],
        kb_info: dict = None,
        conversation_history: str = None
    ) -> str:
        context_parts = []

        if file_chunks:
            context_parts.append("【相关文档切片】")
            for i, chunk in enumerate(file_chunks, 1):
                # 父子分块：优先用父块（完整上下文），fallback 到子块
                display_content = chunk.get("parent_content") or chunk.get("content", "")
                context_parts.append(
                    f"\n文档{i}（标题：{chunk.get('title', '无标题')}）：\n"
                    f"{display_content}"
                )

        if qa_pairs:
            context_parts.append("\n【相关问答对】")
            for i, qa in enumerate(qa_pairs, 1):
                context_parts.append(
                    f"\n问答{i}：\n"
                    f"问：{qa.get('question', '')}\n"
                    f"答：{qa.get('answer', '')}"
                )

        context = "\n".join(context_parts)

        # 动态系统提示
        if kb_info and kb_info.get("name"):
            domain_str = f"领域：{kb_info.get('domain')}" if kb_info.get("domain") else ""
            system_part = f"你是一个基于《{kb_info['name']}》的知识问答助手。{domain_str}"
        else:
            system_part = DEFAULT_SYSTEM_PROMPT

        conversation_part = ""
        if conversation_history:
            conversation_part = f"\n【对话历史】\n{conversation_history}\n"

        prompt = f"""{system_part}请根据以下参考内容回答用户的问题。

{conversation_part}
【参考内容】
{context}

【用户问题】
{query}

请根据参考内容给出准确、详细的回答。如果参考内容中没有相关信息，请如实说明。回答时需要：
1. 引用相关文档内容作为依据
2. 如有相关问答对参考，也请结合说明
3. 保持回答的准确性和一致性
"""
        return prompt

    # ==================== 问答主方法 ====================

    def _apply_rerank(self, query: str, chunks: List[Dict],
                      qa_pairs: List[Dict], top_k_chunks: int,
                      top_k_qa: int) -> tuple:
        """对检索结果进行重排序"""
        if chunks:
            chunk_texts = [c.get("content", "") for c in chunks]
            reranked = self.rerank_service.rerank(query, chunk_texts, top_k_chunks)
            indices = [r.get("index", 0) for r in reranked]
            chunks = [chunks[i] for i in indices if i < len(chunks)]
        if qa_pairs:
            qa_texts = [f"{q.get('question', '')} {q.get('answer', '')}" for q in qa_pairs]
            reranked = self.rerank_service.rerank(query, qa_texts, top_k_qa)
            indices = [r.get("index", 0) for r in reranked]
            qa_pairs = [qa_pairs[i] for i in indices if i < len(qa_pairs)]
        return chunks, qa_pairs

    def ask(
        self,
        question: str,
        top_k_chunks: int = 3,
        top_k_qa: int = 2,
        kb_id: str = None,
        session_id: str = None,
        enable_rerank: bool = True,
        enable_query_rewriting: bool = True,
        db_session=None
    ) -> Dict[str, Any]:
        """RAG 问答（稠密检索）。向后兼容：不传 kb_id 默认走 默认知识库（课外读物）。"""
        # 自行生成 session_id（如果前端未提供）
        if not session_id and db_session:
            session_id = self.memory_service.generate_session_id()

        target_kb = self._resolve_kb(db_session, kb_id)
        if not target_kb:
            return {"question": question, "answer": "暂无可用的知识库，请先在知识库管理页面创建一个。", "references": [], "chunks_count": 0, "qa_pairs_count": 0}
        chunks_coll = self._chunks_coll(target_kb)
        qa_coll = self._qa_coll(target_kb)

        kb_info = self._get_kb_info(db_session, target_kb)
        kb_name = kb_info["name"] if kb_info else "未知"
        milvus_collections = self.db.list_collections()
        logger.info(f"[RAG] 查询 KB: {kb_name} ({target_kb}), "
                    f"Milvus现有集合: {milvus_collections}, "
                    f"目标 chunks_coll={chunks_coll}, qa_coll={qa_coll}")

        # 防御：Milvus 重启后 Collection 可能丢失，查询前确保存在
        created_chunks = self.db.ensure_file_chunk_collection(chunks_coll, with_sparse=True)
        created_qa = self.db.ensure_qa_collection(qa_coll, with_sparse=True)
        if created_chunks or created_qa:
            logger.warning(f"[RAG] Collection 缺失，已重建空集合 (chunks={created_chunks}, qa={created_qa}) — "
                           f"Milvus 可能刚重启，原数据已丢失")
        self.db.ensure_hybrid_indexes(chunks_coll)
        self.db.ensure_hybrid_indexes(qa_coll)

        # 查询改写
        rewritten = question
        if enable_query_rewriting:
            try:
                if db_session and session_id:
                    history = self.memory_service.get_context_window(db_session, session_id)
                else:
                    history = ""
                rewrite_result = self.query_rewriting_service.rewrite_query(question, history)
                rewritten = rewrite_result.get("rewritten", question)
                logger.info(f"[RAG] 查询改写: '{question[:50]}...' → '{rewritten[:50]}...'")
            except Exception as e:
                logger.warning(f"[RAG] 查询改写失败，使用原始问题: {e}")

        # 检索
        file_chunks = self.search_file_chunks(query=rewritten, collection_name=chunks_coll, limit=top_k_chunks)
        qa_pairs = self.search_qa_pairs(query=rewritten, collection_name=qa_coll, limit=top_k_qa)

        logger.info(f"[RAG] 检索结果: chunks={len(file_chunks)}, qa_pairs={len(qa_pairs)}")

        # 重排序
        if enable_rerank:
            file_chunks, qa_pairs = self._apply_rerank(rewritten, file_chunks, qa_pairs, top_k_chunks, top_k_qa)

        # 对话历史
        conv_history = None
        if db_session and session_id:
            conv_history = self.memory_service.get_context_window(db_session, session_id)

        # 构建 Prompt（kb_info 已在检索前获取）
        prompt = self.build_prompt(question, file_chunks, qa_pairs, kb_info, conv_history)

        # 系统 Prompt
        if kb_info:
            domain_str = f"领域：{kb_info.get('domain')}" if kb_info.get("domain") else ""
            system_content = f"你是一个基于《{kb_info['name']}》的知识问答助手，知识渊博，回答准确。{domain_str}"
        else:
            system_content = DEFAULT_SYSTEM_PROMPT

        try:
            response = self.llm_client.chat.completions.create(
                model=self.llm_model,
                messages=[
                    {"role": "system", "content": system_content},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=2000
            )
            answer = response.choices[0].message.content
        except Exception as e:
            answer = f"调用大模型时发生错误: {str(e)}"

        # 保存记忆
        sources = []
        if db_session and session_id:
            self.memory_service.add_message(
                db_session, session_id, "anonymous", "user", question,
                rewritten_query=rewritten,
                kb_id=target_kb,
            )
            self.memory_service.add_message(
                db_session, session_id, "anonymous", "assistant", answer,
                sources=sources,
                kb_id=target_kb,
            )

        # 引用
        references = []
        for chunk in file_chunks:
            content = chunk.get("content", "")
            references.append({
                "type": "document",
                "title": chunk.get("title", ""),
                "content": content[:200] + "..." if len(content) > 200 else content,
                "source": chunk.get("file_name", ""),
                "chunk_index": chunk.get("chunk_index", 0)
            })
        for qa in qa_pairs:
            references.append({
                "type": "qa_pair",
                "question": qa.get("question", ""),
                "answer": qa.get("answer", ""),
                "reasoning": qa.get("reasoning", "")
            })

        return {
            "question": question,
            "answer": answer,
            "references": references,
            "chunks_count": len(file_chunks),
            "qa_pairs_count": len(qa_pairs),
            "session_id": session_id
        }

    def ask_hybrid(
        self,
        question: str,
        documents: List[str] = None,
        qa_pairs: List[Dict[str, str]] = None,
        top_k_chunks: int = 3,
        top_k_qa: int = 2,
        alpha: float = 0.7,
        kb_id: str = None,
        session_id: str = None,
        enable_rerank: bool = True,
        enable_query_rewriting: bool = True,
        db_session=None
    ) -> Dict[str, Any]:
        """RAG 混合检索问答。向后兼容：不传 kb_id 默认走 默认知识库（课外读物）。"""
        if not session_id and db_session:
            session_id = self.memory_service.generate_session_id()

        target_kb = self._resolve_kb(db_session, kb_id)
        if not target_kb:
            return {"question": question, "answer": "暂无可用的知识库，请先在知识库管理页面创建一个。", "references": [], "chunks_count": 0, "qa_pairs_count": 0}
        chunks_coll = self._chunks_coll(target_kb)
        qa_coll = self._qa_coll(target_kb)

        kb_info = self._get_kb_info(db_session, target_kb)
        kb_name = kb_info["name"] if kb_info else "未知"
        logger.info(f"[RAG-hybrid] 查询 KB: {kb_name} ({target_kb}), "
                    f"chunks_coll={chunks_coll}, qa_coll={qa_coll}")

        # 防御：Milvus 重启后 Collection 可能丢失，查询前确保存在
        created_chunks = self.db.ensure_file_chunk_collection(chunks_coll, with_sparse=True)
        created_qa = self.db.ensure_qa_collection(qa_coll, with_sparse=True)
        if created_chunks or created_qa:
            logger.warning(f"[RAG-hybrid] Collection 缺失，已重建空集合 (chunks={created_chunks}, qa={created_qa})")
        self.db.ensure_hybrid_indexes(chunks_coll)
        self.db.ensure_hybrid_indexes(qa_coll)

        # 查询改写
        rewritten = question
        if enable_query_rewriting:
            try:
                if db_session and session_id:
                    history = self.memory_service.get_context_window(db_session, session_id)
                else:
                    history = ""
                rewrite_result = self.query_rewriting_service.rewrite_query(question, history)
                rewritten = rewrite_result.get("rewritten", question)
            except Exception as e:
                logger.warning(f"[RAG] 查询改写失败，使用原始问题: {e}")

        # 混合检索：如果没有提供 documents/qa_pairs，尝试从结果中自动构建
        if documents is None:
            documents = []
        if qa_pairs is None:
            qa_pairs = []

        file_chunks = self.search_hybrid_file_chunks(
            query=rewritten, documents=documents, collection_name=chunks_coll,
            limit=top_k_chunks, alpha=alpha
        )
        qa_pairs_results = self.search_hybrid_qa_pairs(
            query=rewritten, qa_pairs=qa_pairs, collection_name=qa_coll,
            limit=top_k_qa, alpha=alpha
        )

        # 重排序
        if enable_rerank:
            file_chunks, qa_pairs_results = self._apply_rerank(
                rewritten, file_chunks, qa_pairs_results, top_k_chunks, top_k_qa
            )

        # 对话历史
        conv_history = None
        if db_session and session_id:
            conv_history = self.memory_service.get_context_window(db_session, session_id)

        # 构建 Prompt（kb_info 已在检索前获取）
        prompt = self.build_prompt(question, file_chunks, qa_pairs_results, kb_info, conv_history)

        if kb_info:
            domain_str = f"领域：{kb_info.get('domain')}" if kb_info.get("domain") else ""
            system_content = f"你是一个基于《{kb_info['name']}》的知识问答助手，知识渊博，回答准确。{domain_str}"
        else:
            system_content = DEFAULT_SYSTEM_PROMPT

        try:
            response = self.llm_client.chat.completions.create(
                model=self.llm_model,
                messages=[
                    {"role": "system", "content": system_content},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                max_tokens=2000
            )
            answer = response.choices[0].message.content
        except Exception as e:
            answer = f"调用大模型时发生错误: {str(e)}"

        # 保存记忆
        if db_session and session_id:
            self.memory_service.add_message(
                db_session, session_id, "anonymous", "user", question,
                rewritten_query=rewritten, kb_id=target_kb,
            )
            self.memory_service.add_message(
                db_session, session_id, "anonymous", "assistant", answer,
                kb_id=target_kb,
            )

        references = []
        for chunk in file_chunks:
            content = chunk.get("content", "")
            references.append({
                "type": "document",
                "title": chunk.get("title", ""),
                "content": content[:200] + "..." if len(content) > 200 else content,
                "source": chunk.get("file_name", ""),
                "chunk_index": chunk.get("chunk_index", 0),
                "score_type": "hybrid"
            })
        for qa in qa_pairs_results:
            references.append({
                "type": "qa_pair",
                "question": qa.get("question", ""),
                "answer": qa.get("answer", ""),
                "reasoning": qa.get("reasoning", ""),
                "score_type": "hybrid"
            })

        return {
            "question": question,
            "answer": answer,
            "references": references,
            "chunks_count": len(file_chunks),
            "qa_pairs_count": len(qa_pairs_results),
            "search_type": "hybrid",
            "session_id": session_id
        }
