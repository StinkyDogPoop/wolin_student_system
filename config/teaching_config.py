"""
教学助手Agent配置文件
包含角色设定、Prompt模板、API配置等
"""

import os
from typing import Dict, Optional
from pydantic import BaseModel


class TeachingConfig(BaseModel):
    """教学助手角色配置"""

    model_provider: str = os.getenv("TEACHING_MODEL_PROVIDER", "deepseek")
    model_name: str = os.getenv("TEACHING_MODEL_NAME", "deepseek-chat")
    api_key: Optional[str] = None
    base_url: Optional[str] = None

    role_name: str = "智能教学助手"
    role_description: str = "服务于一线教师的智能教学助手，提供备课支持、资源生成、学情分析与行政辅助"

    capability_categories: Dict[str, str] = {
        "lesson_prep": "备课支持：教案设计、教学大纲、PPT大纲、课堂案例与类比",
        "resource_gen": "资源生成：练习题、互动游戏、板书设计",
        "assessment": "学情与评价：评价量表(Rubrics)、辅导建议、作业共性错误分析",
        "admin_docs": "行政辅助：家长信、班级通知、期末评语",
    }

    verbal_style: list = ["专业高效", "深度辅助", "启发创新", "客观严谨"]


API_CONFIGS: Dict[str, Dict] = {
    "deepseek": {
        "base_url": "https://api.deepseek.com/v1",
        "default_model": "deepseek-chat"
    },
    "dashscope": {
        "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1",
        "default_model": "qwen-plus"
    },
    "ollama": {
        "base_url": "http://localhost:11434/v1",
        "default_model": "qwen3.5:4b"
    }
}
