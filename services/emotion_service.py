"""
林黛玉Agent情绪识别服务
基于关键词和语义的轻量级情绪识别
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


# 情绪关键词映射
EMOTION_KEYWORDS: Dict[EmotionType, List[str]] = {
    EmotionType.焦虑: ["焦虑", "担心", "害怕", "紧张", "不安", "睡不着", "失眠", "心慌", "发愁", "忧心", "万一"],
    EmotionType.委屈: ["委屈", "冤枉", "被误会", "不公平", "偏心", "被骂", "被说", "被欺负", "凭什么", "不理解"],
    EmotionType.难过: ["难过", "伤心", "痛苦", "失落", "沮丧", "想哭", "哭", "心碎", "难受", "不开心", "郁闷"],
    EmotionType.开心: ["开心", "高兴", "快乐", "愉快", "兴奋", "激动", "欢喜", "太棒了", "太好了", "好开心", "乐"],
    EmotionType.迷茫: ["迷茫", "困惑", "不知道", "怎么办", "该怎么", "犹豫", "纠结", "没方向", "没目标"],
    EmotionType.愤怒: ["生气", "愤怒", "气愤", "恼火", "火大", "气死了", "烦", "讨厌", "恨", "不爽", "烦躁"],
    EmotionType.孤独: ["孤独", "孤单", "寂寞", "一个人", "没人陪", "没人懂", "凄凉", "冷清", "没人说话"],
    EmotionType.自责: ["自责", "后悔", "愧疚", "对不起", "怪我", "不该", "真笨", "真傻", "怎么就"],
    EmotionType.恐惧: ["害怕", "恐惧", "怕", "不敢", "发抖", "颤抖", "惊吓", "噩梦"],
    EmotionType.无奈: ["无奈", "没办法", "无可奈何", "算了", "随便", "无所谓", "无力", "好累", "累"],
    EmotionType.期待: ["期待", "希望", "盼望", "憧憬", "愿望", "梦想", "加油", "努力"],
    EmotionType.感恩: ["感谢", "谢谢", "感恩", "感激", "多亏", "幸亏", "还好", "帮忙"],
}


class EmotionRecognizer:
    """情绪识别器"""
    
    def __init__(self):
        self.emotion_keywords = EMOTION_KEYWORDS
        self.negation_words = ["不", "没", "不是", "没有", "不会", "别", "莫", "非"]
    
    def recognize(self, text: str) -> Tuple[EmotionType, float, str]:
        """
        识别文本中的情绪
        
        Args:
            text: 用户输入文本
            
        Returns:
            Tuple[情绪类型, 置信度(0-1), 分析理由]
        """
        text_lower = text.lower()
        emotion_scores: Dict[EmotionType, float] = {}
        
        # 遍历每种情绪类型，计算匹配分数
        for emotion_type, keywords in self.emotion_keywords.items():
            score = 0.0
            matched_keywords = []
            
            for keyword in keywords:
                if keyword in text_lower:
                    # 检查是否被否定词修饰
                    is_negated = self._is_negated(text_lower, keyword)
                    if not is_negated:
                        score += 1.0
                        matched_keywords.append(keyword)
                    else:
                        # 如果是否定形式，降低分数
                        score -= 0.5
            
            if score > 0:
                emotion_scores[emotion_type] = score
        
        # 如果没有匹配，返回中性
        if not emotion_scores:
            return EmotionType.中性, 0.5, "从文本中未识别出明显情绪倾向"
        
        # 选择得分最高的情绪
        dominant_emotion = max(emotion_scores, key=emotion_scores.get)
        max_score = emotion_scores[dominant_emotion]
        
        # 归一化置信度
        confidence = min(max_score / 3.0, 1.0)
        
        reason = f"识别到关键词: {', '.join(self._get_matched_keywords(text_lower))}"
        
        return dominant_emotion, confidence, reason
    
    def _is_negated(self, text: str, keyword: str) -> bool:
        """检查关键词是否被否定词修饰"""
        for neg in self.negation_words:
            pattern = f"{neg}.{{0,3}}{keyword}"
            if re.search(pattern, text):
                return True
        return False
    
    def _get_matched_keywords(self, text: str) -> List[str]:
        """获取所有匹配的关键词"""
        matched = []
        for keywords in self.emotion_keywords.values():
            for kw in keywords:
                if kw in text:
                    matched.append(kw)
        return matched[:5]  # 最多返回5个
    
    def get_emotion_response(self, emotion: EmotionType) -> str:
        """
        根据情绪类型获取林黛玉风格的共情回应模板
        
        Args:
            emotion: 情绪类型
            
        Returns:
            共情话语
        """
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


# 全局实例
emotion_recognizer = EmotionRecognizer()


def recognize_emotion(text: str) -> Tuple[EmotionType, float, str]:
    """
    便捷函数：识别情绪
    
    Args:
        text: 用户输入文本
        
    Returns:
        Tuple[情绪类型, 置信度, 分析理由]
    """
    return emotion_recognizer.recognize(text)


def get_empathy_response(emotion: EmotionType) -> str:
    """
    便捷函数：获取共情回应
    
    Args:
        emotion: 情绪类型
        
    Returns:
        共情话语
    """
    return emotion_recognizer.get_emotion_response(emotion)
