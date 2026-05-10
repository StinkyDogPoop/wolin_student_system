# 此模块已废弃 —— AI问答助手功能已迁移至 teaching_controller.py（教学助手，教师专用）
# 原有 /ai/chat 和 /ai/agent 端点已禁用
# Text2SQL 和 RAG 功能仍保留在 ai_sql_router 和 ai_rag_controller 中

import os
import json
from datetime import datetime
from fastapi import APIRouter, Query, HTTPException, Depends
from database import get_db
from fastapi.responses import StreamingResponse
from utils.logger import get_logger
from dtos.token import CurrentUser
from security import require_auth_or_api_key
from repositories.envent_repository import add_envent


ai_router = APIRouter()
logger = get_logger(__name__)

# 已废弃：/ai/chat 端点
# @ai_router.get('/chat', summary='AI问答(流式)')
# async def ai_chat(...):
#     ...



# 已废弃：/ai/agent 端点
# @ai_router.post('/agent', summary='AI智能体')
# async def ai_agent(...):
#     ...