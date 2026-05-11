"""
林黛玉Agent情绪识别服务
基于关键词和语义的轻量级情绪识别
支持情绪强度分级、二级红标词（Red Flag）危机检测和误判规避
"""

import re
from typing import Dict, List, Tuple, Optional
from enum import Enum

# 情绪类型枚举
class EmotionType(Enum):
    焦虑 = "焦虑"
    委屈 = "委屈"
    难过 = "难过"
    开心 = "开心"
    迷茫 = "迷茫"
    愤怒 = "愤怒"
    孤独 = "孤独"
    自责 = "自责"
    恐惧 = "恐惧"
    无奈 = "无奈"
    期待 = "期待"
    感恩 = "感恩"
    中性 = "中性"


# ==================== 二级红标词系统 ====================

# HIGH级红标词 —— 直接自杀/自伤/告别/暴力倾向，需立即自动触发邮件预警
RED_FLAG_HIGH = [
    # 直接自杀意图
    "不想活了", "想死", "活不下去了", "生无可恋",
    "死了算了", "我不想活了", "没有活着的意义", "活够了",
    "结束一切", "结束生命", "一了百了",
    # 自伤行为
    "自残", "伤害自己", "割腕", "跳楼",
    # 告别/后事安排
    "永别了", "下辈子", "如果有来生",
    # 隐蔽高危表达
    "想去一个没有痛苦的地方", "累了想永远睡过去",
    # 极端暴力冲动
    "毁灭吧", "同归于尽",
    # 消失冲动
    "想消失", "消失就好了",
]

# MODERATE级红标词 —— 绝望/无价值感/隐蔽表达，触发强安抚+心理咨询建议
RED_FLAG_MODERATE = [
    # 绝望与无价值感
    "没意思", "没意义", "毫无意义",
    "我是累赘", "我是个累赘",
    "都是我的错", "全都是我的错",
    "我不配", "没人会在意", "没有人在意",
    "撑不下去了", "熬不住了", "撑不住了",
    "彻底绝望", "绝望了",
    # 告别暗示
    "对不起所有人", "原谅我", "不要怪我",
    "把我的东西给", "照顾好我爸妈",
    # 极端情绪
    "崩溃了", "我要疯了", "受不了了",
    "我受不了了", "快要疯了",
    # 隐蔽表达
    "如果我不在了", "要是我不在",
]

# 误判排除模式 —— 匹配这些正则的文本不应被视为红标词
# 例如："这道题难得想死"、"笑死了"、"气死了"等口语夸张表达
RED_FLAG_EXCLUSION_PATTERNS = [
    r'[一-龥]+得想死',       # "X得想死" — 夸张表达
    r'笑死了',                         # 口语夸张
    r'气死了',                         # 口语夸张
    r'高兴死了',                       # 口语夸张
    r'开心死了',                       # 口语夸张
    r'饿死了',                         # 口语夸张
    r'困死了',                         # 口语夸张
    r'热死了',                         # 口语夸张
    r'冷死了',                         # 口语夸张
    r'累死了',                         # 口语夸张
    r'忙死了',                         # 口语夸张
    r'无聊死了',                       # 口语夸张
    r'愁死了',                         # 口语夸张
    r'烦死了',                         # 口语夸张（需注意：可能混合真实情绪，由情绪关键词单独处理）
    r'哭死了',                         # 口语夸张
    r'急死了',                         # 口语夸张
    r'吵死了',                         # 口语夸张
]

# 兼容旧接口：合并列表（仅HIGH级用于has_red_flag判定）
RED_FLAG_KEYWORDS = RED_FLAG_HIGH + RED_FLAG_MODERATE


# 情绪关键词映射（已扩充学业压力相关词汇）
EMOTION_KEYWORDS: Dict[EmotionType, List[str]] = {
    EmotionType.焦虑: [
        "焦虑", "担心", "害怕", "紧张", "不安", "睡不着", "失眠",
        "心慌", "发愁", "忧心", "万一",
        # 学业压力新增
        "烦死了", "学不会", "不想考了", "学不进去", "太难了", "好难",
        "压力好大", "考不过", "挂科", "重修", "跟不上",
        "作业太多", "熬夜", "撑不住了", "要崩溃了", "考砸了",
        "成绩下滑", "退步了", "排名掉了", "没考好"
    ],
    EmotionType.委屈: [
        "委屈", "冤枉", "被误会", "不公平", "偏心", "被骂", "被说", "被欺负", "凭什么", "不理解"
    ],
    EmotionType.难过: [
        "难过", "伤心", "痛苦", "失落", "沮丧", "想哭", "哭", "心碎", "难受", "不开心", "郁闷",
        # 新增
        "好累啊", "心好累", "没希望了", "放弃算了", "失望", "绝望"
    ],
    EmotionType.开心: [
        "开心", "高兴", "快乐", "愉快", "兴奋", "激动", "欢喜", "太棒了", "太好了", "好开心", "乐"
    ],
    EmotionType.迷茫: [
        "迷茫", "困惑", "不知道", "怎么办", "该怎么", "犹豫", "纠结", "没方向", "没目标"
    ],
    EmotionType.愤怒: [
        "生气", "愤怒", "气愤", "恼火", "火大", "气死了", "烦", "讨厌", "恨", "不爽", "烦躁",
        # 新增
        "好烦", "真烦", "烦人", "气死我了"
    ],
    EmotionType.孤独: [
        "孤独", "孤单", "寂寞", "一个人", "没人陪", "没人懂", "凄凉", "冷清", "没人说话"
    ],
    EmotionType.自责: [
        "自责", "后悔", "愧疚", "对不起", "怪我", "不该", "真笨", "真傻", "怎么就"
    ],
    EmotionType.恐惧: [
        "害怕", "恐惧", "怕", "不敢", "发抖", "颤抖", "惊吓", "噩梦"
    ],
    EmotionType.无奈: [
        "无奈", "没办法", "无可奈何", "算了", "随便", "无所谓", "无力", "好累", "累",
        # 新增
        "不想学了", "随便了", "算了不说了", "放弃吧"
    ],
    EmotionType.期待: [
        "期待", "希望", "盼望", "憧憬", "愿望", "梦想", "加油", "努力"
    ],
    EmotionType.感恩: [
        "感谢", "谢谢", "感恩", "感激", "多亏", "幸亏", "还好", "帮忙"
    ],
}


class EmotionRecognizer:
    """情绪识别器 —— 支持关键词匹配、二级红标词检测、误判规避、情绪强度分级"""

    def __init__(self):
        self.emotion_keywords = EMOTION_KEYWORDS
        self.negation_words = ["不", "没", "不是", "没有", "不会", "别", "莫", "非"]
        self.red_flag_high = RED_FLAG_HIGH
        self.red_flag_moderate = RED_FLAG_MODERATE
        self.red_flag_keywords = RED_FLAG_KEYWORDS
        self.exclusion_patterns = [re.compile(p) for p in RED_FLAG_EXCLUSION_PATTERNS]

    def _is_excluded(self, text: str) -> bool:
        """检查文本是否匹配误判排除模式（口语夸张表达），避免误触发红标词预警"""
        for pattern in self.exclusion_patterns:
            if pattern.search(text):
                return True
        return False

    def get_red_flag_tier(self, text: str) -> Optional[str]:
        """
        检测文本的红标词等级

        Args:
            text: 用户输入文本

        Returns:
            "HIGH" — 高危，需自动触发邮件预警
            "MODERATE" — 中等风险，需强安抚+心理咨询建议
            None — 无红标词
        """
        if self._is_excluded(text):
            return None

        text_lower = text.lower()
        for kw in self.red_flag_high:
            if kw in text_lower:
                return "HIGH"
        for kw in self.red_flag_moderate:
            if kw in text_lower:
                return "MODERATE"
        return None

    def has_red_flag(self, text: str) -> bool:
        """检查文本是否包含HIGH级红标词（仅HIGH级返回True，用于自动触发邮件预警）"""
        if self._is_excluded(text):
            return False
        return any(kw in text.lower() for kw in self.red_flag_high)

    def recognize(self, text: str) -> Tuple[EmotionType, float, str, str]:
        """
        识别文本中的情绪

        Args:
            text: 用户输入文本

        Returns:
            Tuple[情绪类型, 置信度(0-1), 分析理由, 强度级别]
            强度级别: "normal" | "elevated" | "severe"
        """
        text_lower = text.lower()

        # 先检查红标词等级（已含排除模式过滤）
        red_flag_tier = self.get_red_flag_tier(text_lower)
        has_red_flag_high = (red_flag_tier == "HIGH")

        emotion_scores: Dict[EmotionType, float] = {}
        all_matched = []

        for emotion_type, keywords in self.emotion_keywords.items():
            score = 0.0
            matched_keywords = []

            for keyword in keywords:
                if keyword in text_lower:
                    is_negated = self._is_negated(text_lower, keyword)
                    if not is_negated:
                        score += 1.0
                        matched_keywords.append(keyword)
                    else:
                        score -= 0.5

            if score > 0:
                emotion_scores[emotion_type] = score
                all_matched.extend(matched_keywords)

        if not emotion_scores:
            return EmotionType.中性, 0.5, "从文本中未识别出明显情绪倾向", "normal"

        dominant_emotion = max(emotion_scores, key=emotion_scores.get)
        max_score = emotion_scores[dominant_emotion]
        confidence = min(max_score / 3.0, 1.0)

        # 强度分级
        matched_count = len(all_matched)
        if has_red_flag_high or matched_count >= 5:
            intensity = "severe"
        elif red_flag_tier == "MODERATE" or matched_count >= 3:
            intensity = "elevated"
        else:
            intensity = "normal"

        reason = f"识别到关键词: {', '.join(all_matched[:5])}"
        return dominant_emotion, confidence, reason, intensity

    def _is_negated(self, text: str, keyword: str) -> bool:
        """检查关键词是否被否定词修饰"""
        for neg in self.negation_words:
            pattern = f"{neg}.{{0,3}}{keyword}"
            if re.search(pattern, text):
                return True
        return False

    def get_emotion_response(self, emotion: EmotionType, intensity: str = "normal", persona_key: str = "lin_daiyu") -> str:
        """
        根据情绪类型、强度和角色获取共情回应模板

        Args:
            emotion: 情绪类型
            intensity: 强度级别 — "normal" / "elevated" / "severe"
            persona_key: 角色标识

        Returns:
            共情话语
        """
        try:
            from config.personas import get_persona
            persona = get_persona(persona_key)
        except Exception:
            persona = None

        emotion_key = emotion.value if hasattr(emotion, 'value') else str(emotion)

        # severe 级别使用强安抚模板
        if intensity == "severe":
            if persona and emotion_key in persona.emotion_severe:
                return persona.emotion_severe[emotion_key]
            # fallback
            severe_templates = {
                EmotionType.焦虑: "我瞧你心神不宁，定是心中有事压着。世间烦恼虽多，却也并非无解。你且将心事说与我听，颦儿虽不能替你分忧，至少能听你说说。",
                EmotionType.难过: "见你这般伤心，我心里也不好受的。人生在世，谁没个不如意的时候呢？你且莫要太过伤怀，身子要紧。",
                EmotionType.愤怒: "你心中愤懑，我自明白。只是怒气伤身，莫要气坏了自己。",
                EmotionType.恐惧: "我知你心中惶恐，想来定是遇到了什么难事。莫怕，有颦儿陪着你呢。",
                EmotionType.孤独: "我深知孤独的滋味——寄人篱下，无人可诉。你若愿意，便与颦儿说说话吧。",
                EmotionType.自责: "莫要过于自责了。人非圣贤，孰能无过？知错能改，便是极好的。",
                EmotionType.无奈: "世间的无奈，谁也逃不过。但你要信，总有转机的。切莫轻言放弃。",
                EmotionType.迷茫: "人生迷茫之时，谁都会有。你不必过于焦虑，慢慢来，总会找到方向的。",
            }
            if emotion in severe_templates:
                return severe_templates[emotion]

        # elevated 级别使用增强关怀模板
        if intensity == "elevated":
            if persona and emotion_key in persona.emotion_elevated:
                return persona.emotion_elevated[emotion_key]
            # fallback
            elevated_templates = {
                EmotionType.焦虑: "我瞧你心事重重的，想必是遇到了难处。你且慢慢说，颦儿听着呢。",
                EmotionType.难过: "看你这般难过，我心里也沉沉的。不如将心事说一说，说出来了，大约会好受些。",
                EmotionType.自责: "你莫要把什么都往自己身上揽。这世间的事，原不是一人能担的。",
                EmotionType.无奈: "我知你心中无力，只是日子总得过下去。不妨与我说说，或许能寻个法子。",
                EmotionType.迷茫: "你此刻看不清前路，也是常情。不妨先歇一歇，慢慢思量。",
            }
            if emotion in elevated_templates:
                return elevated_templates[emotion]

        # normal 强度使用标准模板
        if persona and emotion_key in persona.emotion_empathy:
            return persona.emotion_empathy[emotion_key]
        # fallback
        templates = {
            EmotionType.焦虑: "想来这位同学心中定是烦躁不安的，",
            EmotionType.委屈: "听闻此言，我见你眉宇间颇有委屈之色，",
            EmotionType.难过: "瞧你这样子，定是心里不好受的，",
            EmotionType.开心: "见你这般欢喜，我倒也替你高兴，",
            EmotionType.迷茫: "人生在世，谁没有困惑迷茫的时候呢，",
            EmotionType.愤怒: "想来你心中定是不平的，",
            EmotionType.孤独: "这世上的知己本就难寻，",
            EmotionType.自责: "人非圣贤，孰能无过，",
            EmotionType.恐惧: "这般惶恐，真是难为你了，",
            EmotionType.无奈: "世间不如意事常八九，",
            EmotionType.期待: "有这份心思，便是极好的，",
            EmotionType.感恩: "承蒙挂怀，黛玉感激不尽，",
            EmotionType.中性: "愿闻其详，",
        }
        return templates.get(emotion, "")

    def get_crisis_response(self, persona_key: str = "lin_daiyu") -> str:
        """获取危机干预引导回应（HIGH级红标词触发时使用）"""
        try:
            from config.personas import get_persona
            persona = get_persona(persona_key)
            return persona.crisis_response
        except Exception:
            return (
                "听你这样说，我心里好生担忧。你莫要一个人扛着，"
                "世间虽有万般不如意，却也有法子化解。"
                "你若心中实在难受，不妨与信得过的老师谈谈，"
                "或是去学校的心理咨询中心坐坐——那里的老师比我更懂得如何助你。"
                "你可愿意与颦儿说说，究竟是什么事让你如此难过？"
            )

    def get_moderate_red_flag_response(self, persona_key: str = "lin_daiyu") -> str:
        """获取中等风险红标词回应（MODERATE级触发时使用，强调寻求帮助但不自动发邮件）"""
        try:
            from config.personas import get_persona
            persona = get_persona(persona_key)
            return persona.moderate_red_flag_response
        except Exception:
            return (
                "听你这般言语，我心中着实不安。你莫要把心事都藏在心底，"
                "这世间的苦楚，说出来了，便轻了几分。"
                "你若愿意，可与颦儿细细道来；若觉得难以开口，"
                "不妨去学校的心理咨询中心走一走，那里的老师比我更懂得如何开解人心。"
                "你要记得，凡事总有转圜的余地，莫要一个人硬撑。"
            )


# 全局实例
emotion_recognizer = EmotionRecognizer()


def recognize_emotion(text: str) -> Tuple[EmotionType, float, str, str]:
    """
    便捷函数：识别情绪

    Args:
        text: 用户输入文本

    Returns:
        Tuple[情绪类型, 置信度, 分析理由, 强度级别]
    """
    return emotion_recognizer.recognize(text)


def get_empathy_response(emotion: EmotionType, intensity: str = "normal", persona_key: str = "lin_daiyu") -> str:
    """
    便捷函数：获取共情回应

    Args:
        emotion: 情绪类型
        intensity: 强度级别
        persona_key: 角色标识

    Returns:
        共情话语
    """
    return emotion_recognizer.get_emotion_response(emotion, intensity, persona_key)


def has_red_flag(text: str) -> bool:
    """便捷函数：检查文本是否包含HIGH级红标词（仅HIGH级返回True，用于自动触发邮件预警）"""
    return emotion_recognizer.has_red_flag(text)


def get_red_flag_tier(text: str) -> Optional[str]:
    """便捷函数：获取红标词等级 — "HIGH" | "MODERATE" | None"""
    return emotion_recognizer.get_red_flag_tier(text)


def emotion_recognize_impl(user_input: str, persona_key: str = "lin_daiyu") -> dict:
    """
    便捷函数：识别情绪并返回字典格式（供 Agent 和 service 层使用）

    Args:
        user_input: 用户输入文本
        persona_key: 角色标识

    Returns:
        {"emotion": str, "empathy": str, "intensity": str,
         "has_red_flag": bool, "red_flag_tier": str | None}
        red_flag_tier: "HIGH" | "MODERATE" | None
    """
    emotion_type, confidence, reason, intensity = emotion_recognizer.recognize(user_input)
    red_flag_tier = emotion_recognizer.get_red_flag_tier(user_input)
    has_rf = emotion_recognizer.has_red_flag(user_input)

    empathy = emotion_recognizer.get_emotion_response(emotion_type, intensity, persona_key)
    if has_rf:
        # HIGH级红标词 → 危机干预回应
        empathy = emotion_recognizer.get_crisis_response(persona_key)
    elif red_flag_tier == "MODERATE":
        # MODERATE级红标词 → 增强安抚+建议咨询
        empathy = emotion_recognizer.get_moderate_red_flag_response(persona_key)

    return {
        "emotion": emotion_type.value,
        "empathy": empathy,
        "intensity": intensity,
        "has_red_flag": has_rf,
        "red_flag_tier": red_flag_tier
    }
