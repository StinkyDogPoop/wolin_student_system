"""
意图分类器：关键词快速匹配 + LLM 兜底

用于统一聊天入口 /ai/chat 的请求分流。
agent_type 参数约束有效意图空间，避免跨 Agent 的误分类。
"""
from dataclasses import dataclass
from typing import Optional

from utils.logger import get_logger

logger = get_logger(__name__)


@dataclass
class IntentResult:
    intent: str
    confidence: float
    source: str  # "keyword" | "llm" | "skip"


# ── 意图 → 关键词映射 ──────────────────────────────────────────
# 每个意图对应一组中文关键词/短句，按优先级排列。
# 匹配逻辑：遍历所有有效意图，返回第一个命中的；无命中则走 LLM 兜底。

INTENT_KEYWORDS: dict[str, list[str]] = {
    "data_query": [
        "有多少", "几个", "哪些", "哪个", "多少", "多少个",
        "成绩", "考了多少", "分数", "考了", "平均分", "最高分", "最低分",
        "就业", "就业率", "薪资", "工资", "offer",
        "排名", "分布", "人数", "名单",
        "男生", "女生", "性别比例",
        "查询", "统计一下", "帮我查", "查一下",
    ],
    "analysis": [
        "饼图", "柱状图", "直方图", "条形图", "折线图", "图表", "可视化",
        "画图", "作图", "生成图", "生成图表",
        "分析", "占比", "比例", "对比", "分布",
        "班级平均", "各班成绩", "哪个班",
        "年龄段", "分数段", "薪资排行", "工资排名",
        "性别分布", "男女比例",
        "就业薪资", "就业图表", "就业分析", "就业情况",
        "薪资图表", "薪资分析", "薪资分布", "工资图表",
    ],
    "resource_gen": [
        "教案", "PPT", "pptx", "PowerPoint", "幻灯片",
        "PDF", "Word", "docx", "Excel", "xlsx", "CSV",
        "练习题", "习题", "试卷", "板书", "课件",
        "互动游戏", "课堂活动", "教学设计",
        "家长信", "通知", "评语", "期末评语", "学生评语",
        "生成文件", "导出文件", "下载文件", "保存为文件",
        "生成ppt", "生成pdf", "生成word", "生成excel",
        "导出为", "做成ppt", "输出为",
    ],
    "emotion_support": [
        "难过", "想哭", "崩溃", "绝望", "抑郁",
        "焦虑", "迷茫", "委屈", "不开心", "心情不好",
        "压力大", "压力很大", "失眠", "睡不着", "孤独",
        "没人理解", "不被理解", "烦躁", "情绪",
        "不想活了", "自杀", "自残", "活着没意思",
    ],
    "career": [
        "简历", "面试", "求职", "找工作", "岗位",
        "STAR", "模拟面试", "自我介绍",
        "职业规划", "职业发展", "就业指导",
        "实习", "校招", "春招", "秋招",
        "任职要求", "岗位要求", "薪资待遇",
    ],
    "batch_ops": [
        "批量导入", "批量上传", "批量添加",
        "批量删除", "批量移除",
        "批量分配", "批量调整",
        "模板下载", "导入模板",
        "导入学生", "导入成绩", "导入就业", "导入教师",
    ],
    "chat": [
        # 文学/创作类
        "飞花令", "对联", "对下联", "上联",
        "写诗", "作诗", "诗词", "作词",
        "文章", "作文点评", "批改作文", "点评作文",
        "文学分析", "分析这篇文章", "鉴赏",
        "画一幅", "画一张", "生成一张", "生成图像", "画个",
        # 闲聊类
        "你好", "嗨", "早上好", "晚上好", "再见", "谢谢",
        "聊天", "闲聊", "讲故事", "笑话",
        "你是谁", "你能做什么", "有什么功能",
    ],
}


def classify_intent(
    user_input: str,
    agent_type: str = "lin",
) -> IntentResult:
    """
    对用户输入做意图分类。

    Args:
        user_input: 用户原始消息
        agent_type: Agent 类型 ("lin" | "teaching" | "rag")，约束有效意图空间

    Returns:
        IntentResult(intent, confidence, source)
    """
    if not user_input or not user_input.strip():
        return IntentResult(intent="chat", confidence=1.0, source="keyword")

    text = user_input.strip()

    # RAG 不分类，直接透传
    if agent_type == "rag":
        return IntentResult(intent="knowledge_qa", confidence=1.0, source="skip")

    # 限定该 agent_type 下的有效意图
    valid_intents = _valid_intents_for(agent_type)

    # 关键词匹配
    for intent in valid_intents:
        keywords = INTENT_KEYWORDS.get(intent, [])
        for kw in keywords:
            if kw in text:
                logger.info(
                    f"[IntentClassifier] agent={agent_type} intent={intent} "
                    f"source=keyword matched='{kw}'"
                )
                return IntentResult(intent=intent, confidence=0.85, source="keyword")

    # 关键词未命中 → LLM 兜底
    return _llm_fallback(text, agent_type, valid_intents)


def _valid_intents_for(agent_type: str) -> list[str]:
    """返回该 agent_type 下有效的意图列表（按优先级排序）。"""
    if agent_type == "lin":
        return [
            "emotion_support",
            "career",
            "analysis",
            "data_query",
            "chat",
        ]
    elif agent_type == "teaching":
        return [
            "batch_ops",
            "resource_gen",
            "analysis",
            "data_query",
            "chat",
        ]
    return ["chat"]


# ── LLM 兜底 ────────────────────────────────────────────────────

FALLBACK_PROMPT = """你是一个意图分类器。请将用户消息分到以下类别之一：

{category_list}

规则：
- data_query: 询问具体数据、统计数字、名单（如"有多少""查询成绩"）
- analysis: 要求生成图表、做对比分析、可视化（如"画饼图""分析分布"）
- resource_gen: 要求生成教案/PPT/练习题/通知/评语等教学文档（如"写一份教案"）
- emotion_support: 表达负面情绪、心理困扰（如"好焦虑""压力大"）
- career: 求职、简历、面试相关（如"怎么改简历"）
- batch_ops: 批量导入/删除/分配数据（如"导入学生"）
- chat: 闲聊、问候、文学创作、不属于以上类别

只输出类别名称，不要解释。"""


def _llm_fallback(
    text: str,
    agent_type: str,
    valid_intents: list[str],
) -> IntentResult:
    """LLM 兜底分类（仅在关键词未命中时调用）。"""
    from middleware.lin_daiyu_middleware import get_llm_client

    category_labels = {
        "data_query": "data_query",
        "analysis": "analysis",
        "resource_gen": "resource_gen",
        "emotion_support": "emotion_support",
        "career": "career",
        "batch_ops": "batch_ops",
        "chat": "chat",
    }
    filtered = {k: v for k, v in category_labels.items() if k in valid_intents}
    category_list = "\n".join(f"- {v}" for v in filtered.values())

    prompt = FALLBACK_PROMPT.format(category_list=category_list)

    try:
        client, model = get_llm_client()
        response = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": prompt},
                {"role": "user", "content": text},
            ],
            temperature=0,
            max_tokens=20,
        )
        raw = response.choices[0].message.content.strip()
        # 清洗：只取有效意图名
        for intent in valid_intents:
            if intent in raw:
                logger.info(
                    f"[IntentClassifier] agent={agent_type} intent={intent} "
                    f"source=llm raw='{raw}'"
                )
                return IntentResult(intent=intent, confidence=0.7, source="llm")

        logger.warning(
            f"[IntentClassifier] LLM 返回无法解析: '{raw}'，fallback 到 chat"
        )
        return IntentResult(intent="chat", confidence=0.3, source="llm")
    except Exception as e:
        logger.error(f"[IntentClassifier] LLM 兜底失败: {e}，fallback 到 chat")
        return IntentResult(intent="chat", confidence=0.1, source="llm")
