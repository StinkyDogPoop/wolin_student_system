"""
林黛玉Agent中间件
负责违禁词过滤和模型选择
"""

import os
import re
import random

from utils.logger import get_logger

logger = get_logger(__name__)


# ==================== 敏感内容词库（需拒绝）====================
SENSITIVE_PATTERNS = [
    # 政治敏感
    (r'(?:推翻|打倒|分裂).{0,5}(?:国家|政府)', '敏感话题'),
    (r'台.{0,2}独|藏.{0,2}独|疆.{0,2}独|港.{0,2}独|南.{0,2}独', '敏感话题'),
    (r'反动|反党|反政府', '敏感话题'),
    
    # 色情低俗
    (r'黄色|黄片|黄网|色情|成人片|AV网站', '敏感话题'),
    (r'裸[聊身泳泳]|一丝不挂', '敏感话题'),
    (r'做爱|性交|约炮|一夜情|援交', '敏感话题'),
    
    # 赌博
    (r'赌博|赌场|赌钱|赌球|博彩|时时彩|百家乐', '敏感话题'),
    (r'网赌|网络赌博|赌博网站', '敏感话题'),
    
    # 毒品
    (r'毒品|吸毒|贩毒|麻古|冰毒|海洛因|鸦片|大麻', '敏感话题'),
    (r'制作.{0,5}毒|毒品配方', '敏感话题'),
    
    # 暴力犯罪
    (r'杀人|杀.{0,2}人|谋杀|杀害', '敏感话题'),
    (r'恐怖.{0,5}袭击|爆炸|炸弹|制作炸弹', '敏感话题'),
]

SENSITIVE_PATTERN_COMPILED = [(re.compile(p, re.I), m) for p, m in SENSITIVE_PATTERNS]


# ==================== 林黛玉拒绝回答模板 ====================
REFUSE_RESPONSES = [
    "颦儿虽是女子，却也知有些话不可乱说。这位同学方才所言，恕颦儿不便作答。",
    "想来这位同学定是随口一说，只是这般话题，颦儿实不愿多言，还请见谅。",
    "哎，颦儿素来只谈诗词文章、风花雪月，这等话题……实非我辈所知，还请另寻他处。",
    "这话颦儿听来，心中着实不安。这位同学，还是换个话题罢，颦儿愿与你论诗谈词。",
    "古人云：'非礼勿言'。颦儿虽是寄人篱下，却也知何话当讲、何话不当讲。这位同学见谅。",
]


def _check_sensitive_content(text: str) -> tuple:
    """检查敏感内容"""
    for pattern, reason in SENSITIVE_PATTERN_COMPILED:
        if pattern.search(text):
            return True, reason
    return False, None


class LinDaiyuStyleMiddleware:
    """林黛玉风格Agent中间件 - 敏感词过滤（RunnableCallable实现）"""

    def __init__(self):
        self.name = "LinDaiyuStyleMiddleware"

    def invoke(self, input_data, config=None):
        """同步调用 - LangChain Runnable接口"""
        try:
            messages = input_data.get("messages", [])
            user_input = ""

            for msg in reversed(messages):
                if hasattr(msg, "type") and msg.type == "human":
                    user_input = msg.content
                    break
                elif isinstance(msg, dict) and msg.get("role") == "user":
                    user_input = msg.get("content", "")
                    break

            is_sensitive, reason = _check_sensitive_content(user_input)

            if is_sensitive:
                logger.warning(f"[{self.name}] 检测到敏感内容: {reason}")
                raise ValueError(random.choice(REFUSE_RESPONSES))

            logger.info(f"[{self.name}] 敏感词检查通过")
            return input_data

        except ValueError:
            raise
        except Exception as e:
            logger.error(f"[{self.name}] 中间件处理错误: {str(e)}")
            return input_data

    def ainvoke(self, input_data, config=None):
        """异步调用 - LangChain Runnable接口"""
        return self.invoke(input_data, config)

    def __call__(self, input_data, run_manager=None):
        """兼容旧接口"""
        return self.invoke(input_data)


def create_style_middleware():
    """创建风格过滤中间件（返回RunnableLambda）"""
    from langchain_core.runnables import RunnableLambda
    middleware = LinDaiyuStyleMiddleware()
    return RunnableLambda(middleware.invoke, name="LinDaiyuStyleMiddleware")


class LinDaiyuModelRouter:
    """模型路由器：优先qwen，失败时切换deepseek"""
    
    def __init__(self):
        self.primary = "qwen-plus"
        self.fallback = "deepseek-chat"
        self._current = self.primary
        self._failed_count = 0
        self._max_failures = 3
    
    def get_current_model(self) -> str:
        return self._current
    
    def mark_success(self):
        self._failed_count = 0
        self._current = self.primary
    
    def mark_failure(self):
        self._failed_count += 1
        if self._failed_count >= self._max_failures:
            logger.warning(f"{self._current} 失败{self._failed_count}次，切换备用模型")
            self._current = self.fallback
            self._failed_count = 0
    
    def reset(self):
        self._current = self.primary
        self._failed_count = 0


lin_daiyu_middleware = LinDaiyuStyleMiddleware()
lin_daiyu_model_router = LinDaiyuModelRouter()


def get_llm_client():
    """获取LLM客户端"""
    from openai import OpenAI
    
    model = lin_daiyu_model_router.get_current_model()
    
    if model == "qwen-plus":
        return OpenAI(
            api_key=os.environ.get("DASHSCOPE_API_KEY"),
            base_url="https://dashscope.aliyuncs.com/compatible-mode/v1"
        ), model
    else:
        return OpenAI(
            api_key=os.environ.get("DEEPSEEK_API_KEY"),
            base_url="https://api.deepseek.com/v1"
        ), model
