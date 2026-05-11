"""重排序服务 — DashScope gte-rerank"""
import os
import requests
from typing import List, Dict, Any
from utils.logger import get_logger

logger = get_logger(__name__)


class RerankService:
    """使用 DashScope rerank API 对检索结果进行 Cross-Encoder 重排序"""

    def __init__(self, api_key: str = None, model: str = "gte-rerank"):
        self.api_key = api_key or os.getenv("DASHSCOPE_API_KEY")
        self.model = model
        self.base_url = "https://dashscope.aliyuncs.com/compatible-mode/v1"

    def rerank(self, query: str, documents: List[str], top_n: int = 3) -> List[Dict[str, Any]]:
        """对候选文档重排序，返回 top_n 结果"""
        if not documents:
            return []
        if not self.api_key:
            logger.warning("[Rerank] 未配置 DASHSCOPE_API_KEY，跳过重排序")
            return [{"index": i, "relevance_score": 0.0, "document": doc}
                    for i, doc in enumerate(documents[:top_n])]

        try:
            response = requests.post(
                f"{self.base_url}/rerank",
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={
                    "model": self.model,
                    "input": {
                        "query": query,
                        "documents": documents,
                    },
                    "parameters": {
                        "top_n": min(top_n, len(documents)),
                    },
                },
            )
            result = response.json()
            results = result.get("results", [])
            return results
        except Exception as e:
            logger.error(f"[Rerank] 重排序失败: {e}")
            return [{"index": i, "relevance_score": 0.0, "document": doc}
                    for i, doc in enumerate(documents[:top_n])]
