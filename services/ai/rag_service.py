import os
from typing import List, Dict, Any, Optional
from openai import OpenAI
from dotenv import load_dotenv
from repositories.vector_db import VectorDatabase
from services.ai.embedding_service import EmbeddingService
from services.ai.bm25_service import SparseVectorGenerator

load_dotenv()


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
        self.llm_client = OpenAI(
            api_key=os.getenv('DASHSCOPE_API_KEY'),
            base_url="https://dashscope.aliyuncs.com/compatible-mode/v1"
        )
        self._load_collections()

    def _load_collections(self):
        collections = ["file_chunks", "qa_pairs"]
        for collection in collections:
            try:
                self.db.load_collection(collection_name=collection)
            except Exception:
                pass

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
                    results.append({
                        "id": hit.get("id"),
                        "content": hit.get("entity", {}).get("content", ""),
                        "title": hit.get("entity", {}).get("title", ""),
                        "file_name": hit.get("entity", {}).get("file_name", ""),
                        "chunk_index": hit.get("entity", {}).get("chunk_index", 0),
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
                    results.append({
                        "id": hit.get("id"),
                        "content": hit.get("entity", {}).get("content", ""),
                        "title": hit.get("entity", {}).get("title", ""),
                        "file_name": hit.get("entity", {}).get("file_name", ""),
                        "chunk_index": hit.get("entity", {}).get("chunk_index", 0),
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

    def build_prompt(
        self,
        query: str,
        file_chunks: List[Dict[str, Any]],
        qa_pairs: List[Dict[str, Any]]
    ) -> str:
        context_parts = []

        if file_chunks:
            context_parts.append("【相关文档切片】")
            for i, chunk in enumerate(file_chunks, 1):
                context_parts.append(
                    f"\n文档{i}（标题：{chunk.get('title', '无标题')}）：\n"
                    f"{chunk.get('content', '')}"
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

        prompt = f"""你是一个基于《三国演义》的知识问答助手。请根据以下参考内容回答用户的问题。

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

    def ask(
        self,
        question: str,
        top_k_chunks: int = 3,
        top_k_qa: int = 2
    ) -> Dict[str, Any]:
        file_chunks = self.search_file_chunks(
            query=question,
            collection_name="file_chunks",
            limit=top_k_chunks
        )

        qa_pairs = self.search_qa_pairs(
            query=question,
            collection_name="qa_pairs",
            limit=top_k_qa
        )

        prompt = self.build_prompt(question, file_chunks, qa_pairs)

        try:
            response = self.llm_client.chat.completions.create(
                model=self.llm_model,
                messages=[
                    {
                        "role": "system",
                        "content": "你是一个基于《三国演义》的知识问答助手，知识渊博，回答准确。"
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.7,
                max_tokens=2000
            )
            answer = response.choices[0].message.content
        except Exception as e:
            answer = f"调用大模型时发生错误: {str(e)}"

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
            "qa_pairs_count": len(qa_pairs)
        }

    def ask_hybrid(
        self,
        question: str,
        documents: List[str],
        qa_pairs: List[Dict[str, str]],
        top_k_chunks: int = 3,
        top_k_qa: int = 2,
        alpha: float = 0.7
    ) -> Dict[str, Any]:
        file_chunks = self.search_hybrid_file_chunks(
            query=question,
            documents=documents,
            collection_name="file_chunks",
            limit=top_k_chunks,
            alpha=alpha
        )

        qa_pairs_results = self.search_hybrid_qa_pairs(
            query=question,
            qa_pairs=qa_pairs,
            collection_name="qa_pairs",
            limit=top_k_qa,
            alpha=alpha
        )

        prompt = self.build_prompt(question, file_chunks, qa_pairs_results)

        try:
            response = self.llm_client.chat.completions.create(
                model=self.llm_model,
                messages=[
                    {
                        "role": "system",
                        "content": "你是一个基于《三国演义》的知识问答助手，知识渊博，回答准确。"
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.7,
                max_tokens=2000
            )
            answer = response.choices[0].message.content
        except Exception as e:
            answer = f"调用大模型时发生错误: {str(e)}"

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
            "search_type": "hybrid"
        }