import os
from dotenv import load_dotenv
from typing import List, Optional

load_dotenv()


class EmbeddingService:
    def __init__(self, api_key: Optional[str] = None, model: str = 'text-embedding-v4'):
        self.api_key = api_key or os.getenv('DASHSCOPE_API_KEY')
        if not self.api_key:
            raise ValueError('未找到API KEY，请设置环境变量 DASHSCOPE_API_KEY')

        self.model = model
        from openai import OpenAI
        self.client = OpenAI(
            api_key=self.api_key,
            base_url="https://dashscope.aliyuncs.com/compatible-mode/v1"
        )

    def generate_embedding(self, text: str) -> Optional[List[float]]:
        try:
            response = self.client.embeddings.create(
                model=self.model,
                input=text,
                encoding_format='float'
            )
            return response.data[0].embedding
        except Exception as e:
            return None

    def generate_embeddings_batch(self, texts: List[str], batch_size: int = 10) -> Optional[List[List[float]]]:
        if not texts:
            return []

        all_embeddings = []

        try:
            for i in range(0, len(texts), batch_size):
                batch = texts[i:i + batch_size]
                response = self.client.embeddings.create(
                    model=self.model,
                    input=batch,
                    encoding_format='float'
                )
                batch_embeddings = [item.embedding for item in response.data]
                all_embeddings.extend(batch_embeddings)

            return all_embeddings
        except Exception as e:
            from utils.logger import get_logger
            get_logger(__name__).error(f"[Embedding] 批量向量化失败 (batch {i//batch_size + 1}/{ (len(texts) + batch_size - 1)//batch_size }): {e}")
            return None

    def generate_embeddings_batch_with_progress(self, texts: List[str], batch_size: int = 10,
                                                 progress_callback=None) -> Optional[List[List[float]]]:
        """批量向量化，每完成一个 batch 回调 progress_callback(batch_num) 用于更新进度"""
        if not texts:
            return []

        all_embeddings = []
        try:
            for i in range(0, len(texts), batch_size):
                batch = texts[i:i + batch_size]
                response = self.client.embeddings.create(
                    model=self.model,
                    input=batch,
                    encoding_format='float'
                )
                batch_embeddings = [item.embedding for item in response.data]
                all_embeddings.extend(batch_embeddings)
                if progress_callback:
                    progress_callback(i // batch_size + 1)
            return all_embeddings
        except Exception as e:
            from utils.logger import get_logger
            get_logger(__name__).error(f"[Embedding] 批量向量化失败 (batch {i//batch_size + 1}/{ (len(texts) + batch_size - 1)//batch_size }): {e}")
            return None

    def generate_embeddings_from_chunks(self, chunks: List[dict], batch_size: int = 25) -> Optional[List[List[float]]]:
        if not chunks:
            return []

        texts = [chunk.get('content', '') for chunk in chunks]
        return self.generate_embeddings_batch(texts, batch_size)