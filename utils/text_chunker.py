from langchain_text_splitters import RecursiveCharacterTextSplitter
from typing import List, Dict, Any, Callable, Optional
import os
import json
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()


class TextChunker:
    def __init__(
        self,
        chunk_size: int = 1200,
        chunk_overlap: int = 120,
        separators: List[str] = None,
        ai_chunking_model: Optional[Callable] = None,
        window_size: int = 800,
        window_step: int = 400,
        api_key: Optional[str] = None,
        model_name: str = "qwen-plus",
        base_url: str = "https://dashscope.aliyuncs.com/compatible-mode/v1"
    ):
        if separators is None:
            separators = ["\n\n", "\n", "。", "！", "？", "；", "，", " ", ""]

        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.separators = separators
        self.ai_chunking_model = ai_chunking_model
        self.window_size = window_size
        self.window_step = window_step
        self.metadata = {}

        self.api_key = api_key or os.getenv('DASHSCOPE_API_KEY')
        self.model_name = model_name
        self.base_url = base_url

        self.text_splitter = RecursiveCharacterTextSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
            length_function=len,
            separators=separators
        )

    def set_metadata(self, **kwargs):
        self.metadata = kwargs

    def chunk_text(self, text: str, metadata: Dict[str, Any] = None) -> List[Dict[str, Any]]:
        if not text or not text.strip():
            return []

        if metadata:
            self.metadata = metadata

        chunks = self.text_splitter.split_text(text)

        result = []
        for i, chunk in enumerate(chunks):
            chunk_data = {
                "content": chunk,
                "chunk_index": i,
                "total_chunks": len(chunks),
                "chunk_method": "recursive",
                **self.metadata
            }
            result.append(chunk_data)

        return result

    def sliding_window_chunk(
        self,
        text: str,
        metadata: Dict[str, Any] = None,
        window_size: Optional[int] = None,
        window_step: Optional[int] = None
    ) -> List[Dict[str, Any]]:
        if not text or not text.strip():
            return []

        if metadata:
            self.metadata = metadata

        if window_size is None:
            window_size = self.window_size
        if window_step is None:
            window_step = self.window_step

        chunks = []
        start = 0
        text_length = len(text)

        while start < text_length:
            end = min(start + window_size, text_length)
            chunk = text[start:end]

            chunk_data = {
                "content": chunk,
                "chunk_index": len(chunks),
                "total_chunks": -1,
                "start_pos": start,
                "end_pos": end,
                "chunk_method": "sliding_window",
                **self.metadata
            }
            chunks.append(chunk_data)

            start += window_step

        for chunk in chunks:
            chunk["total_chunks"] = len(chunks)

        return chunks

    def ai_chunk(
        self,
        text: str,
        metadata: Dict[str, Any] = None,
        max_chunks: int = None
    ) -> List[Dict[str, Any]]:
        if not text or not text.strip():
            return []

        if metadata:
            self.metadata = metadata

        total_length = len(text)

        if max_chunks is None:
            max_chunks = max(1, total_length // self.chunk_size + 1)

        try:
            if self.ai_chunking_model:
                split_points = self.ai_chunking_model(text, max_chunks)
                titles = []
            else:
                split_points, titles = self._call_ai_api(text, max_chunks)
        except Exception:
            return self.chunk_text(text, metadata)

        chunks = []
        if split_points:
            if split_points[0] != 0:
                split_points.insert(0, 0)

            title_idx = 0
            for i, start in enumerate(split_points):
                end = split_points[i + 1] if i < len(split_points) - 1 else total_length
                chunk = text[start:end].strip()

                if chunk:
                    chunk_data = {
                        "content": chunk,
                        "chunk_index": len(chunks),
                        "total_chunks": -1,
                        "start_pos": start,
                        "end_pos": end,
                        "chunk_method": "ai",
                        "title": titles[title_idx] if title_idx < len(titles) else "",
                        **self.metadata
                    }
                    chunks.append(chunk_data)
                    title_idx += 1

            for chunk in chunks:
                chunk["total_chunks"] = len(chunks)
        else:
            return self.chunk_text(text, metadata)

        return chunks

    def _call_ai_api(self, text: str, max_chunks: int) -> tuple:
        if not self.api_key:
            raise ValueError('未找到API KEY，请设置环境变量 DASHSCOPE_API_KEY')

        openai_client = OpenAI(
            api_key=self.api_key,
            base_url=self.base_url
        )

        prompt = f'''请分析该文本{text[:500]}...，找出{max_chunks}个语义边界（最合适切分的位置），同时按语义给每个段生成一个标题，
                请按以下 JSON 格式返回切分点（每个切分点是段落在文本中的起始索引位置）：
        {{
            "split_points": [位置 1, 位置 2, ...],
            "titles": ["标题 1", "标题 2", ...],
            "reasons": ["为什么在这里切分的原因 1", "原因 2", ...]
        }}
        注意：
        1. 切分点应该是段落或主题的边界
        2. 保持每个切片的语义完整性
        3. 返回纯 JSON，不要其他解释
        4. 第一个切分点应该是 0
        5. 最后一个切分点之后的内容应包含到文本末尾
        '''

        try:
            completion = openai_client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {
                        "role": "system",
                        "content": '你是一个文本处理大师，能准确的按照我的要求分离出文本中的语义边界'
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ]
            )

            response_text = completion.choices[0].message.content
            response_text = response_text.strip().strip('`')
            if response_text.startswith('```json'):
                response_text = response_text[7:]
            elif response_text.startswith('```'):
                response_text = response_text[3:]
            response_text = response_text.strip('`').strip()

            response = json.loads(response_text)
            split_points = response.get("split_points", [])
            titles = response.get("titles", [])

            valid_chunks = []
            valid_titles = []
            if split_points:
                if split_points[0] != 0:
                    split_points.insert(0, 0)
                for i, start in enumerate(split_points):
                    end = split_points[i + 1] if i < len(split_points) - 1 else len(text)
                    chunk = text[start:end].strip()
                    if chunk:
                        valid_chunks.append(chunk)
                        if i < len(titles):
                            valid_titles.append(titles[i])
            else:
                paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
                valid_chunks = paragraphs
                valid_titles = []

            return split_points, valid_titles
        except Exception:
            paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
            split_points = [0]
            for p in paragraphs[1:]:
                pos = text.find(p)
                if pos != -1:
                    split_points.append(pos)
            return split_points, []

    def hybrid_chunk(
        self,
        text: str,
        metadata: Dict[str, Any] = None,
        primary_method: str = "recursive"
    ) -> List[Dict[str, Any]]:
        if primary_method == "recursive":
            return self.chunk_text(text, metadata)
        elif primary_method == "sliding_window":
            return self.sliding_window_chunk(text, metadata)
        elif primary_method == "ai":
            return self.ai_chunk(text, metadata)
        else:
            return self.chunk_text(text, metadata)


def chunk_text(text: str, metadata: Dict[str, Any] = None, **kwargs) -> List[Dict[str, Any]]:
    chunker = TextChunker(**kwargs)
    return chunker.chunk_text(text, metadata)


def sliding_window_chunk(text: str, metadata: Dict[str, Any] = None, **kwargs) -> List[Dict[str, Any]]:
    chunker = TextChunker(**kwargs)
    return chunker.sliding_window_chunk(text, metadata, **kwargs)


def ai_chunk(text: str, metadata: Dict[str, Any] = None, **kwargs) -> List[Dict[str, Any]]:
    chunker = TextChunker(**kwargs)
    return chunker.ai_chunk(text, metadata, **kwargs)