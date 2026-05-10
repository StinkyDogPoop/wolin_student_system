"""文档入库服务 — 解析→分块→向量化→入 Milvus"""
import os
import uuid
import hashlib
from typing import List, Optional
from sqlalchemy.orm import Session

from models.kb_document import KBDocument
from repositories.vector_db import VectorDatabase
from services.ai.embedding_service import EmbeddingService
from services.ai.bm25_service import SparseVectorGenerator
from services.rag.knowledge_base_service import KnowledgeBaseService
from utils.text_chunker import TextChunker, clean_text
from utils.logger import get_logger

logger = get_logger(__name__)


class DocumentIngestionService:
    """文档离线入库流水线"""

    SUPPORTED_TYPES = {".pdf", ".docx", ".doc", ".md", ".txt", ".markdown"}

    def __init__(self, vector_db: VectorDatabase = None):
        self.vdb = vector_db or VectorDatabase()
        self.embedding_service = EmbeddingService()
        self.sparse_generator = SparseVectorGenerator()
        self.kb_service = KnowledgeBaseService(self.vdb)

    # ==================== 主流程 ====================

    def ingest_document(self, db: Session, kb_id: str, file_content: bytes,
                        original_filename: str, user_id: str,
                        chunk_method: str = "recursive",
                        chunk_size: int = 1200,
                        chunk_overlap: int = 120,
                        enable_hybrid: bool = True) -> str:
        """上传文档（同步部分）：保存文件 + 创建 MySQL 记录。返回 doc_id。
        管线处理（解析→分块→向量化→入库）需通过 background_tasks 调用 run_pipeline_background。
        """
        doc_id = str(uuid.uuid4())[:16]

        # 1. 保存文件到本地
        from services.file_storage_service import file_storage_service
        try:
            file_info = file_storage_service.save_file(file_content, original_filename, user_id)
        except ValueError as e:
            logger.error(f"[Ingest] 文件验证失败: {e}")
            return {"error": str(e)}
        except Exception as e:
            logger.error(f"[Ingest] 文件保存失败: {e}")
            return {"error": f"文件保存失败: {e}"}

        # 2. 记录 MySQL（状态: uploaded，等待后台处理）
        ext = os.path.splitext(original_filename)[1].lower()
        file_md5 = hashlib.md5(file_content).hexdigest()
        doc = KBDocument(
            doc_id=doc_id,
            kb_id=kb_id,
            original_filename=original_filename,
            stored_filename=file_info.stored_path.split(os.sep)[-1],
            file_path=file_info.stored_path,
            file_type=ext.lstrip("."),
            file_size=file_info.size,
            file_md5=file_md5,
            chunk_method=chunk_method,
            chunk_size=chunk_size,
            status="uploaded",
            progress=0,
            created_by=user_id,
        )
        db.add(doc)
        db.commit()
        return {"doc_id": doc_id, "file_path": file_info.stored_path}

    def run_pipeline_background(self, doc_id: str, kb_id: str, file_path: str,
                                chunk_method: str, chunk_size: int,
                                chunk_overlap: int, enable_hybrid: bool):
        """后台执行入库管线。创建独立 DB 会话，避免阻塞 HTTP 请求。"""
        from database import SessionLocal
        db = SessionLocal()
        try:
            doc = db.query(KBDocument).filter(KBDocument.doc_id == doc_id).first()
            if not doc:
                logger.error(f"[Ingest] 后台任务找不到文档: {doc_id}")
                return
            self._run_pipeline(db, doc, file_path, kb_id, chunk_method,
                               chunk_size, chunk_overlap, enable_hybrid)
        except Exception as e:
            logger.exception(f"[Ingest] 后台管线异常: {e}")
            try:
                doc = db.query(KBDocument).filter(KBDocument.doc_id == doc_id).first()
                if doc:
                    self._update_status(db, doc, "failed", error_message=str(e))
            except Exception:
                pass
        finally:
            db.close()

    def _run_pipeline(self, db: Session, doc: KBDocument, file_path: str,
                      kb_id: str, chunk_method: str, chunk_size: int,
                      chunk_overlap: int, enable_hybrid: bool):
        """执行完整的入库流水线：解析 → 清洗 → 分块 → 向量化 → 入库"""

        # Step 1: 解析
        self._update_status(db, doc, "parsing", progress=5)
        try:
            text = self._parse_file_to_text(file_path, doc.file_type)
            if not text or not text.strip():
                raise ValueError("文件解析后为空")
        except Exception as e:
            logger.error(f"[Ingest] 文件解析失败: {e}")
            self._update_status(db, doc, "failed", error_message=str(e))
            return

        # Step 1.5: 数据清洗
        text_before = len(text)
        text = clean_text(text)
        logger.info(f"[Ingest] 清洗前 {text_before} 字符 → 清洗后 {len(text)} 字符 (去除 {text_before - len(text)} 字符噪声)")

        # Step 2: 分块
        self._update_status(db, doc, "chunking", progress=10)
        chunker = TextChunker(chunk_size=chunk_size, chunk_overlap=chunk_overlap)
        chunks = chunker.hybrid_chunk(
            text,
            metadata={
                "file_name": doc.original_filename,
                "file_path": file_path,
                "source_type": doc.file_type,
                "author": doc.created_by,
            },
            primary_method=chunk_method,
        )
        logger.info(f"[Ingest] 分块完成: {len(chunks)} 块")
        if not chunks:
            self._update_status(db, doc, "failed", error_message="分块后无内容")
            return

        # Step 3: 向量化（最耗时，按 batch 更新进度 20→85）
        self._update_status(db, doc, "embedding", progress=20)
        chunk_texts = [c["content"] for c in chunks]
        total_batches = (len(chunk_texts) + 9) // 10
        logger.info(f"[Ingest] 开始向量化: {len(chunk_texts)} 文本, {total_batches} batches")
        embeddings = self.embedding_service.generate_embeddings_batch_with_progress(
            chunk_texts, batch_size=10,
            progress_callback=lambda batch_num: self._update_status(
                db, doc, "embedding",
                progress=20 + int((batch_num / total_batches) * 65)
            )
        )
        if not embeddings:
            self._update_status(db, doc, "failed", error_message="向量化失败，请查看日志")
            return

        # Step 4: 构建入库数据
        chunk_data = []
        for i, chunk in enumerate(chunks):
            item = {
                "content": chunk["content"],
                "title": chunk.get("title", f"{doc.original_filename} - 片段{i+1}"),
                "keywords": chunk.get("keywords", ""),
                "file_name": doc.original_filename,
                "file_path": file_path,
                "chunk_index": i,
                "total_chunks": len(chunks),
                "source_type": doc.file_type,
                "author": doc.created_by,
                "version": "1.0",
                "vector": embeddings[i],
            }
            if enable_hybrid:
                sparse_vec = self.sparse_generator.generate_sparse_vector(
                    chunk["content"], chunk_texts
                )
                item["sparse_vector"] = sparse_vec
            if "parent_content" in chunk:
                item["parent_content"] = chunk["parent_content"]
            chunk_data.append(item)

        # Step 5: 入库 + 重建索引（先确保 Collection 存在，防止 Milvus 重启丢数据）
        self._update_status(db, doc, "embedding", progress=90)
        collection_name = self.kb_service._collection_name(kb_id, "file_chunks")
        self.vdb.ensure_file_chunk_collection(collection_name, with_sparse=enable_hybrid)
        self.vdb.insert_file_chunks(collection_name, chunk_data)

        # 入库后确保索引存在（首次建索引，后续跳过）
        self.vdb.ensure_hybrid_indexes(collection_name)

        # Step 6: 更新统计
        self._update_status(db, doc, "completed", progress=100,
                            chunk_count=len(chunks))
        kb = self.kb_service.get_kb(db, kb_id)
        if kb:
            kb.doc_count = (kb.doc_count or 0) + 1
            kb.chunk_count = (kb.chunk_count or 0) + len(chunks)
            db.commit()

        logger.info(f"[Ingest] 文档入库完成: {doc.doc_id} → {len(chunks)} 切片")

    # ==================== 文件解析 ====================

    def _parse_file_to_text(self, file_path: str, file_type: str) -> str:
        ext = file_type.lower().lstrip(".")

        if ext in ("md", "markdown", "txt"):
            with open(file_path, "r", encoding="utf-8") as f:
                return f.read()

        if ext == "pdf":
            return self._parse_pdf(file_path)

        if ext in ("docx", "doc"):
            return self._parse_docx(file_path)

        raise ValueError(f"不支持的文件类型: {ext}")

    def _parse_pdf(self, file_path: str) -> str:
        try:
            from langchain_community.document_loaders import PyPDFLoader
            loader = PyPDFLoader(file_path)
            pages = loader.load()
            return "\n\n".join(p.page_content for p in pages if p.page_content.strip())
        except Exception:
            # Fallback: try pypdf directly
            try:
                from pypdf import PdfReader
                reader = PdfReader(file_path)
                pages = []
                for page in reader.pages:
                    text = page.extract_text()
                    if text:
                        pages.append(text)
                return "\n\n".join(pages)
            except Exception as e:
                raise ValueError(f"PDF 解析失败: {e}")

    def _parse_docx(self, file_path: str) -> str:
        try:
            from langchain_community.document_loaders import Docx2txtLoader
            loader = Docx2txtLoader(file_path)
            docs = loader.load()
            return "\n\n".join(d.page_content for d in docs if d.page_content.strip())
        except Exception:
            try:
                from docx import Document
                doc = Document(file_path)
                paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
                return "\n\n".join(paragraphs)
            except Exception as e:
                raise ValueError(f"DOCX 解析失败: {e}")

    # ==================== 状态管理 ====================

    def _update_status(self, db: Session, doc: KBDocument, status: str,
                       progress: int = None, error_message: str = None,
                       chunk_count: int = None):
        doc.status = status
        if progress is not None:
            doc.progress = progress
        if error_message is not None:
            doc.error_message = error_message
        if chunk_count is not None:
            doc.chunk_count = chunk_count
        db.commit()
        db.refresh(doc)

    def get_document_status(self, db: Session, doc_id: str) -> KBDocument:
        return db.query(KBDocument).filter(KBDocument.doc_id == doc_id).first()

    def list_documents(self, db: Session, kb_id: str):
        return (
            db.query(KBDocument)
            .filter(KBDocument.kb_id == kb_id)
            .order_by(KBDocument.created_at.desc())
            .all()
        )

    def delete_document(self, db: Session, doc_id: str) -> bool:
        doc = self.get_document_status(db, doc_id)
        if not doc:
            return False
        # 删除本地文件
        if doc.file_path and os.path.exists(doc.file_path):
            os.remove(doc.file_path)
        # 更新 KB 统计
        kb = self.kb_service.get_kb(db, doc.kb_id)
        if kb:
            kb.doc_count = max(0, (kb.doc_count or 0) - 1)
            kb.chunk_count = max(0, (kb.chunk_count or 0) - (doc.chunk_count or 0))
        db.delete(doc)
        db.commit()
        return True
