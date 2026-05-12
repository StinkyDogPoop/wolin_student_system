"""
能力模型路由器：按意图选择最合适的模型。

与 LinDaiyuModelRouter（故障切换）不同，本模块根据任务类型做能力路由：
  - 中文文学/情感/闲聊 → qwen-plus
  - 数据分析/资源生成/批量操作 → deepseek-chat

同时保留 per-intent 故障计数，连续 3 次失败后切换到备选模型。
"""
import os
from collections import defaultdict
from typing import Tuple

from openai import OpenAI

from utils.logger import get_logger

logger = get_logger(__name__)

# ── 意图 → 首选模型映射 ─────────────────────────────────────────
INTENT_MODEL_MAP: dict[str, str] = {
    "chat":            "qwen-plus",
    "emotion_support": "qwen-plus",
    "career":          "qwen-plus",
    "knowledge_qa":    "qwen-plus",
    "data_query":      "deepseek-chat",
    "analysis":        "deepseek-chat",
    "resource_gen":    "deepseek-chat",
    "batch_ops":       "deepseek-chat",
}

# 每个模型的备选
FALLBACK_MODEL: dict[str, str] = {
    "qwen-plus":      "deepseek-chat",
    "deepseek-chat":  "qwen-plus",
}

# API 配置
MODEL_CONFIG: dict[str, dict] = {
    "qwen-plus": {
        "api_key_env": "DASHSCOPE_API_KEY",
        "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
    },
    "deepseek-chat": {
        "api_key_env": "DEEPSEEK_API_KEY",
        "base_url": "https://api.deepseek.com/v1",
    },
}


class IntentModelRouter:
    """按意图路由模型，带 per-intent 故障切换。"""

    def __init__(self):
        self._default_intent = "chat"
        # per-intent 连续失败计数
        self._failure_counts: dict[str, int] = defaultdict(int)
        self._max_failures = 3

    def get_model_for(self, intent: str) -> str:
        """返回该意图下的当前模型名。"""
        return INTENT_MODEL_MAP.get(intent, "deepseek-chat")

    def route(self, intent: str) -> Tuple[OpenAI, str]:
        """
        根据意图返回 (OpenAI client, model_name)。
        如果该意图下首选模型已连续失败 >=3 次，则使用备选模型。
        """
        preferred = self.get_model_for(intent)
        failures = self._failure_counts.get(intent, 0)
        model = FALLBACK_MODEL[preferred] if failures >= self._max_failures else preferred

        if model != preferred:
            logger.info(
                f"[ModelRouter] intent={intent} preferred={preferred} "
                f"failures={failures} → fallback={model}"
            )

        config = MODEL_CONFIG[model]
        api_key = os.environ.get(config["api_key_env"])
        if not api_key:
            logger.warning(
                f"[ModelRouter] 模型 {model} 的 API key 未设置 "
                f"({config['api_key_env']})"
            )

        client = OpenAI(api_key=api_key, base_url=config["base_url"])
        logger.info(f"[ModelRouter] intent={intent} → model={model}")
        return client, model

    def mark_success(self, intent: str):
        """标记成功，重置该意图的失败计数。"""
        if self._failure_counts.get(intent, 0) > 0:
            logger.info(f"[ModelRouter] intent={intent} 恢复，重置失败计数")
        self._failure_counts[intent] = 0

    def mark_failure(self, intent: str):
        """标记失败，累计该意图的失败计数。"""
        self._failure_counts[intent] += 1
        count = self._failure_counts[intent]
        logger.warning(
            f"[ModelRouter] intent={intent} 失败 {count}/{self._max_failures}"
        )
        if count >= self._max_failures:
            fallback = FALLBACK_MODEL[self.get_model_for(intent)]
            logger.warning(
                f"[ModelRouter] intent={intent} 切换至备选模型 {fallback}"
            )

    def reset(self, intent: str = None):
        """重置失败计数。不传 intent 则全部重置。"""
        if intent:
            self._failure_counts.pop(intent, None)
        else:
            self._failure_counts.clear()


# ── 全局单例 ─────────────────────────────────────────────────────
intent_model_router = IntentModelRouter()


def route_model(intent: str) -> Tuple[OpenAI, str]:
    """快捷函数：根据意图获取 (client, model_name)。"""
    return intent_model_router.route(intent)


def get_llm_client(intent: str = None):
    """
    获取 LLM 客户端。

    传入 intent 时使用能力路由；
    不传 intent 时回退到原有的 LinDaiyuModelRouter 行为（故障切换）。
    """
    if intent is not None:
        return intent_model_router.route(intent)

    # 兼容旧调用路径（不传 intent）
    from middleware.lin_daiyu_middleware import get_llm_client as _legacy
    return _legacy()
