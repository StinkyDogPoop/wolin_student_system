"""
学生助手Agent DTO定义
"""

from typing import Optional
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """
    学生助手聊天请求

    Attributes:
        user_input: 用户输入的问题
        session_id: 会话ID（可选）
        persona: 角色标识（可选，默认 lin_daiyu）
    """
    user_input: str = Field(..., description="用户输入的问题或话语")
    session_id: Optional[str] = Field(None, description="会话ID")
    persona: Optional[str] = Field("lin_daiyu", description="角色标识")


class ChatResponse(BaseModel):
    """
    学生助手聊天响应

    Attributes:
        content: 回复内容
        emotion: 识别的用户情绪
    """
    content: str = Field(..., description="回复内容")
    emotion: str = Field(..., description="识别的用户情绪")


class PersonaInfo(BaseModel):
    """角色信息（供前端角色选择器）"""
    key: str = Field(..., description="角色标识")
    name: str = Field(..., description="角色名称")
    avatar: str = Field(..., description="头像字符")
    welcome: str = Field(..., description="欢迎语")
    placeholder: str = Field(..., description="输入框占位文本")
