"""
林黛玉Agent风格校验模块
用于检测和过滤现代网络用语，确保回复符合角色风格
"""

import re
from typing import List, Tuple, Set

# ==================== 现代网络用语禁用词库 ====================
MODERN_SLANG: Set[str] = {
    "666", "yyds", "绝绝子", "emo", "无语了", "服了", "离谱",
    "内卷", "躺平", "摆烂", "破防", "上头", "下头",
    "笑死", "笑死我了", "笑不活了", "绷不住",
    "社死", "社恐", "社牛", "凡尔赛",
    "我太难了", "我裂开了", "我飘了", "我傻了",
    "太卷了", "太强了", "太绝了", "太牛了",
    "绝了", "太绝了", "真的绝", "绝绝子",
    "呜呜", "呜呜呜", "呜呜呜呜", "哭死", "哭唧唧",
    "哇塞", "哇哦", "哇哇", "哈哈", "哈哈哈", "哈哈哈哈",
    "OMG", "oh", "no", "yes", "OK", "ok", "嗯呢", "嗯嗯",
    "搞钱", "搞事情", "打工人", "干饭人",
    "冲鸭", "加油鸭", "盘它", "盘他",
    "种草", "拔草", "踩雷", "安利",
    "吃土", "吃瓜", "真香",
    "沙雕", "小丑", "大冤种", "工具人",
    "老铁", "铁子", "铁汁", "集美",
    "大佬", "大牛", "巨佬", "巨牛",
    "针不戳", "泰裤辣", "太酷啦",
    "佛系", "佛了", "卷王", "卷死",
    "扎心", "扎心了", "太扎心",
    "打call", "应援", "么么哒", "亲亲", "比心",
    "溜了", "溜了溜了", "惊了", "震惊",
    "赞", "点赞", "顶", "炸裂",
    "爽", "爽歪歪", "尬", "尴尬", "尬聊",
    "酷", "帅", "靓", "仙", "萌", "甜",
}

# ==================== 正则模式 ====================
PINYIN_PATTERN = re.compile(r'\b(yyds|yydsd|zqsg|sgsg|swl|xswl|nmsl|rnm|wdnmd)\b', re.IGNORECASE)
EMOTICON_PATTERN = re.compile(r'([!?。])\1{2,}')
NUMBER_EMOTION_PATTERN = re.compile(r'\b([6-9])\1{2,}\b')


class StyleGuard:
    """风格校验器"""
    
    def __init__(self):
        self.slang_set = MODERN_SLANG
    
    def check(self, text: str) -> Tuple[bool, List[str]]:
        """检查文本是否包含现代网络用语"""
        violations = []
        text_lower = text.lower()
        
        for slang in self.slang_set:
            if slang.lower() in text_lower:
                violations.append(slang)
        
        pinyin_matches = self.pinyin_pattern.findall(text_lower)
        violations.extend(pinyin_matches)
        
        emoticon_matches = self.emoticon_pattern.findall(text)
        if emoticon_matches:
            violations.append("过度重复的标点符号")
        
        return len(violations) == 0, violations
    
    def rewrite_to_classical(self, text: str) -> str:
        """将现代用语转换为古风表达"""
        replacements = {
            "666": "甚好",
            "yyds": "绝世无双",
            "绝绝子": "妙极",
            "emo": "愁绪满怀",
            "笑死": "忍俊不禁",
            "呜呜": "潸然泪下",
            "哈哈": "欣然一笑",
            "好难过": "心中郁结",
            "太难了": "处境艰难",
            "开心": "喜上眉梢",
            "赞": "妙哉",
            "牛": "厉害",
            "太牛了": "实乃高人",
            "加油": "勉之",
            "躺平": "随遇而安",
            "内卷": "竞争激烈",
            "破防": "心绪难平",
            "扎心": "刺痛心扉",
        }
        
        result = text
        for modern, classical in replacements.items():
            result = re.sub(modern, classical, result, flags=re.IGNORECASE)
        
        return result
    
    @property
    def pinyin_pattern(self):
        return PINYIN_PATTERN
    
    @property
    def emoticon_pattern(self):
        return EMOTICON_PATTERN


style_guard = StyleGuard()


def validate_style(text: str) -> Tuple[bool, List[str]]:
    """便捷函数：校验文本风格"""
    return style_guard.check(text)


def rewrite_to_classical(text: str) -> str:
    """便捷函数：将现代用语转换为古风表达"""
    return style_guard.rewrite_to_classical(text)
