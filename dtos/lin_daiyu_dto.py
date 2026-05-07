"""
林黛玉Agent DTO定义
"""

from typing import Optional
from pydantic import BaseModel, Field


class ChatRequest(BaseModel):
    """
    林黛玉聊天请求
    
    Attributes:
        user_input: 用户输入的问题
        session_id: 会话ID（可选）
    """
    user_input: str = Field(..., description="用户输入的问题或话语")
    session_id: Optional[str] = Field(None, description="会话ID")


class ChatResponse(BaseModel):
    """
    林黛玉聊天响应
    
    Attributes:
        reply: 林黛玉风格的回复
        emotion_status: 识别的用户情绪
    """
    reply: str = Field(..., description="林黛玉风格的回复")
    emotion_status: str = Field(..., description="识别的用户情绪")
