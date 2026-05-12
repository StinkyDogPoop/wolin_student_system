"""
林黛玉Agent工具集
基于LangChain实现ReAct范式工具调用
"""

import json
import random
import re
from typing import Optional, Tuple, List
from pydantic import BaseModel, Field

from utils.logger import get_logger

logger = get_logger(__name__)


from services.poetry_service import poetry_service as _poetry_service
from services.emotion_service import emotion_recognize_impl


# ==================== 工具输入/输出模型 ====================
class ImageGenerationInput(BaseModel):
    prompt: str = Field(description="图像生成的描述提示词（英文或中文均可）")


class ImageGenerationOutput(BaseModel):
    image_url: str = Field(description="生成的图像URL")
    prompt: str = Field(description="使用的提示词")


class FlyingFlowerInput(BaseModel):
    char: str = Field(description="飞花令的关键字（一个字），如：花、月、风、雨等")


class FlyingFlowerOutput(BaseModel):
    poem_line: str = Field(description="给出的诗句")
    source: str = Field(description="诗句出处")
    char: str = Field(description="使用的关键字")


class CoupletInput(BaseModel):
    upper: str = Field(description="上联")


class CoupletOutput(BaseModel):
    lower: str = Field(description="下联")
    comment: str = Field(description="评价")


class EssayCritiqueInput(BaseModel):
    essay: str = Field(description="学生的作文内容")


class EssayCritiqueOutput(BaseModel):
    critique: str = Field(description="林黛玉风格的作文点评")


class LiteratureInput(BaseModel):
    title: str = Field(description="作品名称，如：红楼梦、西厢记等")
    focus: Optional[str] = Field(default=None, description="分析重点（可选）")


class LiteratureOutput(BaseModel):
    analysis: str = Field(description="林黛玉风格的文学作品分析")


class EmotionInput(BaseModel):
    user_input: str = Field(description="用户输入的文本")


class EmotionOutput(BaseModel):
    emotion: str = Field(description="识别的情绪类型：焦虑/委屈/难过/开心/迷茫/愤怒/孤独/自责/中性")
    empathy: str = Field(description="林黛玉风格的共情回应")


# ==================== 全局图片存储（会话级别） ====================
# 用于存储图片ID到真实URL的映射，支持流式输出
_image_store: dict = {}  # {session_id: {img_id: {"url": url, "prompt": prompt}}}


def generate_image_placeholder(session_id: str) -> str:
    """生成图片占位符ID"""
    import uuid
    img_id = str(uuid.uuid4())[:8]
    return img_id


def store_image(session_id: str, img_id: str, image_url: str, prompt: str):
    """存储图片映射"""
    if session_id not in _image_store:
        _image_store[session_id] = {}
    _image_store[session_id][img_id] = {"url": image_url, "prompt": prompt}


def get_stored_images(session_id: str) -> dict:
    """获取该会话的所有图片"""
    return _image_store.get(session_id, {})


def clear_stored_images(session_id: str):
    """清空该会话的图片存储"""
    if session_id in _image_store:
        del _image_store[session_id]


# ==================== 工具实现函数 ====================
def image_generation_impl(prompt: str, session_id: str = None) -> dict:
    """图像生成实现 - 支持占位符模式"""
    import os
    import uuid
    from utils.logger import get_logger
    
    logger = get_logger(__name__)
    
    try:
        from dashscope import ImageSynthesis
        
        api_key = os.getenv('DASHSCOPE_API_KEY')
        if not api_key:
            return {"error": "图像生成服务未配置，请联系管理员"}
        
        logger.info(f"林黛玉Agent调用图像生成，prompt: {prompt[:50]}...")
        
        response = ImageSynthesis.call(
            model='wanx-v1',
            prompt=prompt,
            api_key=api_key,
            n=1,
            size='1024*1024'
        )
        
        if response.status_code == 200:
            results = response.output.results
            if results and len(results) > 0:
                image_url = results[0].url
                logger.info(f"图像生成成功: {image_url}")
                
                # 返回带占位符的结果
                return {
                    "image_url": image_url,
                    "prompt": prompt
                }
        
        logger.error(f"图像生成失败: {response.message}")
        return {"error": f"图像生成失败: {response.message}"}
        
    except Exception as e:
        logger.error(f"图像生成异常: {str(e)}")
        return {"error": f"图像生成异常: {str(e)}"}


# ==================== LangChain Tool 定义 ====================
def create_langchain_tools(user_role: str = "student", user_id: str = None):
    """创建LangChain工具列表。user_role: teacher可写，student仅可读。user_id: 当前用户账号。"""
    from langchain_core.tools import tool
    
    @tool("image_generation", args_schema=ImageGenerationInput)
    def image_generation_tool(prompt: str) -> str:
        """
        当用户想要生成图片、画图或创作视觉作品时调用。
        可以根据用户的描述生成相应的图像。
        
        Args:
            prompt: 图像生成的描述，可以是中文或英文
            
        Returns:
            包含图像URL的JSON字符串
        """
        result = image_generation_impl(prompt)
        return json.dumps(result, ensure_ascii=False)
    
    @tool("flying_flower_game", args_schema=FlyingFlowerInput)
    def flying_flower_tool(char: str) -> str:
        """
        用于进行飞花令游戏。当用户想玩飞花令或需要以某个字为令说出诗句时调用。
        返回带有关键字的经典诗句。
        """
        poem, source = _poetry_service.flying_flower(char)
        return json.dumps({"poem_line": poem, "source": source, "char": char}, ensure_ascii=False)

    @tool("couplet_game", args_schema=CoupletInput)
    def couplet_tool(upper: str) -> str:
        """
        当用户想对对联或需要给出下联时调用。
        根据上联给出对仗工整的下联。
        """
        lower, comment = _poetry_service.generate_couplet(upper)
        return json.dumps({"lower": lower, "comment": comment}, ensure_ascii=False)

    @tool("essay_critique", args_schema=EssayCritiqueInput)
    def essay_critique_tool(essay: str) -> str:
        """
        当用户想要点评作文、分析文采或寻求写作建议时调用。
        对用户提交的作文进行点评。
        """
        critique = _poetry_service.critique_essay(essay)
        return json.dumps({"critique": critique}, ensure_ascii=False)

    @tool("literature_analysis", args_schema=LiteratureInput)
    def literature_analysis_tool(title: str, focus: str = None) -> str:
        """
        当用户想分析文学作品、讨论书中人物或情节时调用。
        提供对文学作品的分析，侧重人物情感和悲剧美学。
        """
        analysis = _poetry_service.analyze_literature(title, focus or "")
        return json.dumps({"analysis": analysis}, ensure_ascii=False)

    @tool("emotion_recognition", args_schema=EmotionInput)
    def emotion_recognize_tool(user_input: str) -> str:
        """
        当需要了解用户的情绪状态，以便更好地共情和回应时调用。
        识别用户输入中的情绪。
        """
        result = emotion_recognize_impl(user_input)
        return json.dumps(result, ensure_ascii=False)
    
    from services.lin_daiyu_career_tools import create_career_tools
    from services.lin_daiyu_crud_tools import create_crud_tools
    from services.lin_daiyu_analysis_tools import create_analysis_tools

    career_tools = create_career_tools()
    crud_tools = create_crud_tools(user_role, user_id)
    analysis_tools = create_analysis_tools(user_role)

    all_tools = [flying_flower_tool, couplet_tool, essay_critique_tool,
                 literature_analysis_tool, emotion_recognize_tool, image_generation_tool]
    all_tools.extend(career_tools)
    all_tools.extend(analysis_tools)
    # 集成 CRUD 工具：成绩波动预警 / 行为异常检测 / 发送心理预警邮件 / 校长信箱（排除 AI问数）
    all_tools.extend([t for t in crud_tools if t.name != "ai_data_query"])
    return all_tools
