"""
工具筛选器：按意图只暴露 3-5 个相关工具给 Agent。

意图路由后，Agent 不再拿到全量 11-13 个工具，而是只看到与当前意图
直接相关的工具子集。这从根本上提升 Agent 的工具调用准确率。
"""
from typing import List

from utils.logger import get_logger

logger = get_logger(__name__)

# ── LinDaiyu 意图 → 工具名映射 ───────────────────────────────────
TOOL_MAP_LIN: dict[str, list[str]] = {
    "chat": [
        "flying_flower_game", "couplet_game", "essay_critique", "literature_analysis", "image_generation",
    ],
    "emotion_support": [
        "emotion_recognition", "score_alert", "behavior_anomaly_detection", "send_red_flag_alert",
    ],
    "analysis": [
        "smart_analysis",
    ],
    "career": [
        "career_knowledge_search",
    ],
    "data_query": [
        "principal_mailbox",
    ],
}

# ── Teaching 意图 → 工具名映射 ──────────────────────────────────
TOOL_MAP_TEACHING: dict[str, list[str]] = {
    "data_query": [
        "ai_data_query", "class_stats",
    ],
    "analysis": [
        "smart_analysis",
    ],
    "resource_gen": [
        "resource_generation", "admin_document",
    ],
    "batch_ops": [
        "batch_import_students", "batch_import_scores", "batch_import_employment", "batch_import_teachers",
        "batch_assign_class", "batch_delete_students", "batch_delete_scores", "template_download",
    ],
    "chat": [
        # 教学助手的闲聊：给一组轻量工具做兜底
        "ai_data_query", "class_stats", "resource_generation",
    ],
}


def filter_tools(all_tools: List, intent: str, agent_type: str) -> List:
    """
    从全量工具中筛选出与意图相关的子集。

    Args:
        all_tools: 全量工具列表（LangChain BaseTool 对象）
        intent: 分类后的意图标签
        agent_type: "lin" | "teaching"

    Returns:
        筛选后的工具列表（3-5 个）。未匹配到的工具不会静默丢弃，会 warn。
    """
    if agent_type == "lin":
        tool_map = TOOL_MAP_LIN
    elif agent_type == "teaching":
        tool_map = TOOL_MAP_TEACHING
    else:
        logger.warning(f"[ToolFilter] 未知 agent_type={agent_type}，返回全量工具")
        return all_tools

    allowed_names = tool_map.get(intent)
    if not allowed_names:
        logger.warning(
            f"[ToolFilter] intent={intent} agent={agent_type} 无工具映射，"
            f"返回空列表"
        )
        return []

    # 构建 name→tool 索引
    name_to_tool = {}
    for t in all_tools:
        tool_name = getattr(t, "name", None)
        if tool_name:
            name_to_tool[tool_name] = t

    filtered = []
    missing = []
    for name in allowed_names:
        tool = name_to_tool.get(name)
        if tool:
            filtered.append(tool)
        else:
            missing.append(name)

    if missing:
        logger.warning(
            f"[ToolFilter] intent={intent} agent={agent_type} "
            f"以下工具未在全量列表中找到: {missing}"
        )

    tool_names = [getattr(t, "name", "?") for t in filtered]
    logger.info(
        f"[ToolFilter] intent={intent} agent={agent_type} "
        f"全量 {len(all_tools)} → 筛选 {len(filtered)} 个: {tool_names}"
    )

    return filtered
