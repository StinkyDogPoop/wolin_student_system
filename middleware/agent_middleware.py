"""
Agent 中间件 - 限制工具调用次数，防止 Agent 陷入无限循环

使用 LangChain 内置的 ToolCallLimitMiddleware 和 ModelCallLimitMiddleware，
通过 create_agent 的 middleware 参数注入。

配置环境变量:
  AGENT_TOOL_CALL_RUN_LIMIT: 单次调用最大工具调用次数 (默认 8)
  AGENT_MODEL_CALL_RUN_LIMIT: 单次调用最大模型调用次数/迭代轮数 (默认 12)
"""

import os

from langchain.agents.middleware import ToolCallLimitMiddleware, ModelCallLimitMiddleware
from utils.logger import get_logger

logger = get_logger(__name__)


def _env_int(key: str, default: int) -> int:
    val = os.getenv(key, str(default))
    try:
        return int(val)
    except ValueError:
        return default


def create_tool_call_limiter() -> ToolCallLimitMiddleware:
    """限制单次 Agent 调用中的工具调用次数。

    当达到限制时，后续工具调用会被阻止并返回错误消息给模型，
    模型可以基于已有的信息继续回复用户（exit_behavior="continue"）。
    """
    run_limit = _env_int("AGENT_TOOL_CALL_RUN_LIMIT", 8)
    middleware = ToolCallLimitMiddleware(
        run_limit=run_limit,
        exit_behavior="continue",
    )
    logger.info(f"[Agent中间件] 工具调用限制: 单次最多 {run_limit} 次")
    return middleware


def create_model_call_limiter() -> ModelCallLimitMiddleware:
    """限制单次 Agent 调用中的模型调用次数（迭代轮数），作为兜底保护。

    当达到限制时直接结束执行并注入说明消息（exit_behavior="end"）。
    """
    run_limit = _env_int("AGENT_MODEL_CALL_RUN_LIMIT", 12)
    middleware = ModelCallLimitMiddleware(
        run_limit=run_limit,
        exit_behavior="end",
    )
    logger.info(f"[Agent中间件] 模型调用限制: 单次最多 {run_limit} 轮")
    return middleware


def get_agent_middleware() -> tuple:
    """获取 Agent 中间件列表，可直接传给 create_agent(middleware=...)"""
    return (
        create_tool_call_limiter(),
        create_model_call_limiter(),
    )
