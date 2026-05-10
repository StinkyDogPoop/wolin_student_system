"""知识库管理服务 — KB CRUD + Milvus Collection 管理"""
import uuid
from sqlalchemy.orm import Session

from models.knowledge_base import KnowledgeBase
from models.kb_document import KBDocument
from repositories.vector_db import VectorDatabase
from utils.logger import get_logger

logger = get_logger(__name__)

LEGACY_KB_ID = "default_extracurricular"


class KnowledgeBaseService:
    """知识库管理：MySQL 元数据 + Milvus Collection 生命周期"""

    def __init__(self, vector_db: VectorDatabase = None):
        self.vdb = vector_db or VectorDatabase()

    def _collection_name(self, kb_id: str, suffix: str) -> str:
        """生成 Collection 名称。legacy KB 返回原名称，新 KB 返回 kb_{id}_{suffix}"""
        if kb_id == LEGACY_KB_ID:
            return suffix  # "file_chunks" or "qa_pairs"
        safe_id = kb_id.replace("-", "_")
        return f"kb_{safe_id}_{suffix}"

    def _ensure_legacy_kb(self, db: Session):
        """确保默认知识库存在（MySQL 记录 + Milvus 集合）。首次启动或 KB 不存在时自动创建。"""
        existing = db.query(KnowledgeBase).filter(
            KnowledgeBase.kb_id == LEGACY_KB_ID
        ).first()
        if not existing:
            legacy = KnowledgeBase(
                kb_id=LEGACY_KB_ID,
                name="课外读物",
                domain="课外阅读",
                description="系统默认知识库，用于课外读物相关文档和问答对",
                created_by="system",
            )
            db.add(legacy)
            db.commit()
            logger.info("[RAG] 已创建默认知识库（课外读物）")

        # 确保 Milvus 集合存在
        try:
            self.vdb.ensure_file_chunk_collection("file_chunks", with_sparse=True)
            self.vdb.ensure_qa_collection("qa_pairs", with_sparse=True)
            self.vdb.ensure_hybrid_indexes("file_chunks")
            self.vdb.ensure_hybrid_indexes("qa_pairs")
            logger.info("[RAG] 默认知识库 Milvus 集合已就绪")
        except Exception as e:
            logger.warning(f"[RAG] 默认 KB Milvus 集合创建失败（可能已存在）: {e}")

    # ==================== CRUD ====================

    def create_kb(self, db: Session, name: str, domain: str = None,
                  description: str = None, chunk_size: int = 1200,
                  chunk_overlap: int = 120, chunk_method: str = "recursive",
                  enable_hybrid: bool = True, created_by: str = None) -> KnowledgeBase:
        kb_id = str(uuid.uuid4())[:12]
        kb = KnowledgeBase(
            kb_id=kb_id,
            name=name,
            domain=domain,
            description=description,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            chunk_method=chunk_method,
            enable_hybrid=1 if enable_hybrid else 0,
            created_by=created_by or "unknown",
        )
        db.add(kb)
        db.commit()
        db.refresh(kb)

        chunks_coll = self._collection_name(kb_id, "file_chunks")
        qa_coll = self._collection_name(kb_id, "qa_pairs")
        with_sparse = enable_hybrid

        try:
            self.vdb.create_file_chunk_collection(chunks_coll, with_sparse=with_sparse)
            self.vdb.create_qa_collection(qa_coll, with_sparse=with_sparse)
            # 不在此处建索引：IVF_FLAT 需要数据才能有效训练，索引将在文档/QA入库后重建
            logger.info(f"[RAG] 知识库创建成功: kb_id={kb_id}, name={name}")
        except Exception as e:
            logger.error(f"[RAG] 创建 Milvus Collection 失败: {e}")
            db.rollback()
            raise

        return kb

    def get_kb(self, db: Session, kb_id: str):
        return db.query(KnowledgeBase).filter(KnowledgeBase.kb_id == kb_id).first()

    def list_kbs(self, db: Session, user_id: str = None):
        q = db.query(KnowledgeBase).filter(KnowledgeBase.status == "active")
        if user_id:
            q = q.filter(KnowledgeBase.created_by == user_id)
        return q.order_by(KnowledgeBase.created_at.desc()).all()

    def update_kb(self, db: Session, kb_id: str, **kwargs) -> KnowledgeBase:
        kb = self.get_kb(db, kb_id)
        if not kb:
            return None
        allowed = ["name", "domain", "description", "chunk_size", "chunk_overlap"]
        for k, v in kwargs.items():
            if k in allowed and v is not None:
                setattr(kb, k, v)
        db.commit()
        db.refresh(kb)
        return kb

    def delete_kb(self, db: Session, kb_id: str) -> bool:
        kb = self.get_kb(db, kb_id)
        if not kb:
            return False

        chunks_coll = self._collection_name(kb_id, "file_chunks")
        qa_coll = self._collection_name(kb_id, "qa_pairs")
        self.vdb.delete_collection(chunks_coll)
        self.vdb.delete_collection(qa_coll)

        db.query(KBDocument).filter(KBDocument.kb_id == kb_id).delete()
        db.delete(kb)
        db.commit()
        logger.info(f"[RAG] 知识库已删除: kb_id={kb_id}")
        return True

    def get_kb_stats(self, kb_id: str) -> dict:
        chunks_coll = self._collection_name(kb_id, "file_chunks")
        qa_coll = self._collection_name(kb_id, "qa_pairs")
        return {
            "kb_id": kb_id,
            "chunk_count": self.vdb.get_collection_count(chunks_coll),
            "qa_count": self.vdb.get_collection_count(qa_coll),
        }
