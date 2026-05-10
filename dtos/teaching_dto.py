"""
教学助手Agent DTO定义
"""

from typing import Optional, List
from pydantic import BaseModel, Field


class TeachingChatRequest(BaseModel):
    """教学助手聊天请求"""
    user_input: str = Field(..., description="用户输入的问题")
    session_id: Optional[str] = Field(None, description="会话ID")


class TeachingChatResponse(BaseModel):
    """教学助手聊天响应"""
    reply: str = Field(..., description="教学助手回复")
    tool_calls_used: List[str] = Field(default=[], description="使用的工具列表")
