"""查询改写服务 — 将口语化问题改写为适合向量检索的独立查询"""
import os
import json
from openai import OpenAI
from utils.logger import get_logger

logger = get_logger(__name__)

REWRITE_PROMPT = """你是一个查询改写助手。请根据对话历史和当前用户问题，将问题改写为一个自包含、精准的检索查询。

规则：
1. 将代词（"它""他""那个""这个"）替换为具体实体
2. 补充对话历史中提到的上下文信息
3. 提取核心关键词
4. 返回 JSON 格式：{"rewritten_query": "...", "keywords": ["...", "..."]}

对话历史：
{history}

当前问题：{question}

请返回 JSON："""


class QueryRewritingService:
    """使用 LLM 改写用户查询，提升向量检索命中率"""

    def __init__(self):
        self.api_key = os.getenv("DASHSCOPE_API_KEY")
        self.model = "qwen-plus"
        self.base_url = "https://dashscope.aliyuncs.com/compatible-mode/v1"
        self._client = None

    @property
    def client(self):
        if self._client is None:
            self._client = OpenAI(api_key=self.api_key, base_url=self.base_url)
        return self._client

    def rewrite_query(self, question: str, conversation_history: str = "") -> dict:
        """改写查询，返回 {original, rewritten, keywords}"""
        if not self.api_key:
            return {"original": question, "rewritten": question, "keywords": []}

        history_text = conversation_history or "（新对话）"
        # 避免 history/question 中的花括号被 .format() 误解析
        prompt = REWRITE_PROMPT.replace("{history}", history_text).replace("{question}", question)

        try:
            response = self.client.chat.completions.create(
                model=self.model,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.1,
                max_tokens=300,
            )
            raw = response.choices[0].message.content.strip()
            raw = raw.strip("```json").strip("```").strip()
            result = json.loads(raw)
            return {
                "original": question,
                "rewritten": result.get("rewritten_query", question),
                "keywords": result.get("keywords", []),
            }
        except Exception as e:
            logger.exception(f"[QueryRewrite] 改写失败: {e}")
            return {"original": question, "rewritten": question, "keywords": []}
