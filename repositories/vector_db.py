import os
from typing import List, Dict, Any, Optional
from pymilvus import MilvusClient, DataType
from pymilvus.milvus_client.index import IndexParams
from dotenv import load_dotenv

load_dotenv()


class VectorDatabase:
    def __init__(self, host="127.0.0.1", port="19530"):
        self.host = host
        self.port = port
        self.client = None
        self.connect()

    def connect(self):
        try:
            self.client = MilvusClient(url=f"http://{self.host}:{self.port}")
        except Exception as e:
            raise ConnectionError(f"连接Milvus失败: {e}")

    def create_file_chunk_collection(self, collection_name="file_chunks", with_sparse=False):
        if self.client.has_collection(collection_name):
            self.client.drop_collection(collection_name)

        schema = MilvusClient.create_schema(
            auto_id=True,
            enable_dynamic_field=True
        )

        schema.add_field(field_name="id", datatype=DataType.INT64, is_primary=True, auto_id=True, description="主键")
        schema.add_field(field_name="content", datatype=DataType.VARCHAR, max_length=65535, description="切片内容")
        schema.add_field(field_name="title", datatype=DataType.VARCHAR, max_length=500, description="切片语义标题")
        schema.add_field(field_name="keywords", datatype=DataType.VARCHAR, max_length=1000, description="关键词列表，逗号分隔")
        schema.add_field(field_name="file_name", datatype=DataType.VARCHAR, max_length=255, description="原始文件名")
        schema.add_field(field_name="file_path", datatype=DataType.VARCHAR, max_length=500, description="文件路径")
        schema.add_field(field_name="chunk_index", datatype=DataType.INT64, description="切片序号")
        schema.add_field(field_name="total_chunks", datatype=DataType.INT64, description="总切片数")
        schema.add_field(field_name="source_type", datatype=DataType.VARCHAR, max_length=50, description="来源类型")
        schema.add_field(field_name="author", datatype=DataType.VARCHAR, max_length=100, description="作者")
        schema.add_field(field_name="version", datatype=DataType.VARCHAR, max_length=20, description="版本号")
        schema.add_field(field_name="vector", datatype=DataType.FLOAT_VECTOR, dim=1024, description="密集向量")

        if with_sparse:
            schema.add_field(field_name="sparse_vector", datatype=DataType.SPARSE_FLOAT_VECTOR, description="稀疏向量(BM25)")

        self.client.create_collection(
            collection_name=collection_name,
            schema=schema,
            description="文件切片集合"
        )
        return True

    def create_qa_collection(self, collection_name="qa_pairs", with_sparse=False):
        if self.client.has_collection(collection_name):
            self.client.drop_collection(collection_name)

        schema = MilvusClient.create_schema(
            auto_id=True,
            enable_dynamic_field=True
        )

        schema.add_field(field_name="id", datatype=DataType.INT64, is_primary=True, auto_id=True, description="主键")
        schema.add_field(field_name="question", datatype=DataType.VARCHAR, max_length=1000, description="问题")
        schema.add_field(field_name="answer", datatype=DataType.VARCHAR, max_length=65535, description="答案")
        schema.add_field(field_name="reasoning", datatype=DataType.VARCHAR, max_length=10000, description="推理过程")
        schema.add_field(field_name="vector", datatype=DataType.FLOAT_VECTOR, dim=1024, description="密集向量")

        if with_sparse:
            schema.add_field(field_name="sparse_vector", datatype=DataType.SPARSE_FLOAT_VECTOR, description="稀疏向量(BM25)")

        self.client.create_collection(
            collection_name=collection_name,
            schema=schema,
            description="问答对集合"
        )
        return True

    def ensure_file_chunk_collection(self, collection_name="file_chunks", with_sparse=False):
        """安全创建文件切片集合：仅当不存在时创建，不删除已有数据"""
        if self.client.has_collection(collection_name):
            return False
        return self.create_file_chunk_collection(collection_name, with_sparse)

    def ensure_qa_collection(self, collection_name="qa_pairs", with_sparse=False):
        """安全创建QA集合：仅当不存在时创建，不删除已有数据"""
        if self.client.has_collection(collection_name):
            return False
        return self.create_qa_collection(collection_name, with_sparse)

    def create_index(self, collection_name, field_name="vector", index_type="IVF_FLAT", metric_type="IP"):
        try:
            self.client.release_collection(collection_name=collection_name)
        except:
            pass

        index_params = IndexParams()
        index_params.add_index(
            field_name=field_name,
            index_type=index_type,
            metric_type=metric_type,
            params={"nlist": 128}
        )

        self.client.create_index(
            collection_name=collection_name,
            index_params=index_params
        )

        self.client.load_collection(collection_name=collection_name)
        return True

    def create_sparse_index(self, collection_name, field_name="sparse_vector"):
        try:
            self.client.release_collection(collection_name=collection_name)
        except:
            pass

        index_params = IndexParams()
        index_params.add_index(
            field_name=field_name,
            index_type="SPARSE_INVERTED_INDEX",
            metric_type="IP",
            params={}
        )

        self.client.create_index(
            collection_name=collection_name,
            index_params=index_params
        )

        self.client.load_collection(collection_name=collection_name)
        return True

    def create_indexes(self, collections=None):
        if collections is None:
            collections = ["file_chunks", "qa_pairs"]

        for collection in collections:
            self.create_index(collection)

        return True

    def create_hybrid_indexes(self, collection_name):
        try:
            self.create_index(collection_name, field_name="vector")
            self.create_sparse_index(collection_name, field_name="sparse_vector")
        except Exception as e:
            print(f"创建混合索引失败: {e}")
        return True

    def ensure_hybrid_indexes(self, collection_name):
        """确保混合索引存在（已存在则跳过）。用于首次数据入库后建索引。"""
        existing = self.client.list_indexes(collection_name)
        if "vector" in existing and "sparse_vector" in existing:
            return False  # 索引已存在，新数据会被自动索引

        # 必须先释放才能操作索引
        try:
            self.client.release_collection(collection_name)
        except Exception:
            pass

        # 创建 dense + sparse 索引（不加载，否则 sparse 未建时报错）
        try:
            if "vector" not in existing:
                idx_dense = IndexParams()
                idx_dense.add_index(field_name="vector", index_type="IVF_FLAT",
                                    metric_type="IP", params={"nlist": 128})
                self.client.create_index(collection_name=collection_name, index_params=idx_dense)
        except Exception as e:
            print(f"创建 dense 索引失败: {e}")

        try:
            if "sparse_vector" not in existing:
                idx_sparse = IndexParams()
                idx_sparse.add_index(field_name="sparse_vector", index_type="SPARSE_INVERTED_INDEX",
                                     metric_type="IP", params={})
                self.client.create_index(collection_name=collection_name, index_params=idx_sparse)
        except Exception as e:
            print(f"创建 sparse 索引失败: {e}")

        self.client.load_collection(collection_name=collection_name)
        return True

    def get_collection_stats(self, collection_name):
        return self.client.get_collection_stats(collection_name)

    def insert_file_chunks(self, collection_name, chunks_data):
        result = self.client.insert(
            collection_name=collection_name,
            data=chunks_data
        )
        self.client.flush(collection_name=collection_name)
        return result

    def insert_qa_pairs(self, collection_name, qa_data):
        result = self.client.insert(
            collection_name=collection_name,
            data=qa_data
        )
        self.client.flush(collection_name=collection_name)
        return result

    def search(self, collection_name, query_vectors, limit=3, search_params=None, anns_field="vector"):
        if search_params is None:
            search_params = {}

        res = self.client.search(
            collection_name=collection_name,
            data=query_vectors,
            limit=limit,
            search_params=search_params,
            anns_field=anns_field,
            output_fields=["*"],
        )
        return res

    def search_dense(
        self,
        collection_name: str,
        query_vectors: List[List[float]],
        limit: int = 3,
        field_name: str = "vector"
    ) -> List[List[Dict[str, Any]]]:
        search_params = {
            "metric_type": "IP",
            "params": {"nprobe": 10},
        }

        res = self.client.search(
            collection_name=collection_name,
            data=query_vectors,
            limit=limit,
            search_params=search_params,
            anns_field=field_name,
            output_fields=["*"]
        )
        return res

    def search_sparse(
        self,
        collection_name: str,
        query_vectors: List[Dict[int, float]],
        limit: int = 3,
        field_name: str = "sparse_vector"
    ) -> List[List[Dict[str, Any]]]:
        search_params = {
            "metric_type": "IP",
            "params": {},
        }

        res = self.client.search(
            collection_name=collection_name,
            data=query_vectors,
            limit=limit,
            search_params=search_params,
            anns_field=field_name,
            output_fields=["*"]
        )
        return res

    def search_hybrid(
        self,
        collection_name: str,
        dense_vectors: List[List[float]],
        sparse_vectors: List[Dict[int, float]],
        limit: int = 3,
        alpha: float = 0.7
    ) -> List[List[Dict[str, Any]]]:
        if not dense_vectors or not sparse_vectors:
            return []

        dense_results = self.search_dense(
            collection_name=collection_name,
            query_vectors=dense_vectors,
            limit=limit
        )

        sparse_results = self.search_sparse(
            collection_name=collection_name,
            query_vectors=sparse_vectors,
            limit=limit
        )

        fused_results = self._rrf_fusion(dense_results, sparse_results, limit, alpha)
        return fused_results

    def _rrf_fusion(
        self,
        dense_results: List[List[Dict[str, Any]]],
        sparse_results: List[List[Dict[str, Any]]],
        limit: int,
        alpha: float = 0.7
    ) -> List[List[Dict[str, Any]]]:
        if not dense_results:
            return sparse_results
        if not sparse_results:
            return dense_results

        fused = []
        for dense_hits, sparse_hits in zip(dense_results, sparse_results):
            scores = {}
            dense_scores = {hit["id"]: hit.get("distance", 0) for hit in dense_hits}
            sparse_scores = {hit["id"]: hit.get("distance", 0) for hit in sparse_hits}

            all_ids = set(dense_scores.keys()) | set(sparse_scores.keys())

            for doc_id in all_ids:
                d_score = dense_scores.get(doc_id, 0)
                s_score = sparse_scores.get(doc_id, 0)
                scores[doc_id] = alpha * d_score + (1 - alpha) * s_score

            sorted_ids = sorted(scores.keys(), key=lambda x: scores[x], reverse=True)

            fused_hits = []
            for rid in sorted_ids[:limit]:
                hit = next((h for h in dense_hits if h["id"] == rid), None)
                if hit:
                    fused_hits.append(hit)
                else:
                    hit = next((h for h in sparse_hits if h["id"] == rid), None)
                    if hit:
                        fused_hits.append(hit)

            fused.append(fused_hits)

        return fused

    def delete_collection(self, collection_name):
        """删除Collection"""
        if self.client.has_collection(collection_name):
            self.client.drop_collection(collection_name)
            return True
        return False

    def delete_by_ids(self, collection_name, ids):
        """按ID列表删除"""
        if not ids:
            return 0
        result = self.client.delete(collection_name=collection_name, ids=ids)
        return result.get("delete_count", 0) if result else 0

    def list_collections(self) -> list:
        """列出所有Collection名称"""
        return self.client.list_collections()

    def get_collection_count(self, collection_name) -> int:
        """获取Collection行数"""
        try:
            stats = self.client.get_collection_stats(collection_name)
            return stats.get("row_count", 0) if stats else 0
        except Exception:
            return 0

    def load_collection(self, collection_name):
        self.client.load_collection(collection_name=collection_name)

    def release_collection(self, collection_name):
        self.client.release_collection(collection_name=collection_name)