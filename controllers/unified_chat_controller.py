"""
统一 AI 对话控制器

单一入口 POST /ai/chat，内部按 agent_type + 意图分类路由到最合适的模型和工具集。
旧端点（/ai/lin-daiyu、/ai/teaching/chat、/ai/rag/ask/v2）保持不变。
"""
from typing import Optional, List

from fastapi import APIRouter, Depends, UploadFile, File, Form
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from security import require_auth_or_api_key
from dtos.token import CurrentUser
from services.unified_chat_service import unified_chat_service
from services.file_storage_service import file_storage_service
from utils.logger import get_logger

logger = get_logger(__name__)
unified_router = APIRouter()


class UnifiedChatRequest(BaseModel):
    message: str = Field(..., description="用户输入", min_length=1)
    agent_type: str = Field("lin", description="Agent 类型: lin | teaching | rag")
    session_id: Optional[str] = Field(None, description="会话 ID")
    persona: Optional[str] = Field(None, description="角色标识（仅 agent_type=lin 有效）")
    kb_id: Optional[str] = Field(None, description="知识库 ID（仅 agent_type=rag 有效）")


@unified_router.post("/chat", summary="统一 AI 对话入口")
async def unified_chat(
    req: UnifiedChatRequest,
    current_user: CurrentUser = Depends(require_auth_or_api_key),
):
    """
    统一 AI 对话入口。

    支持三种 Agent 类型：
    - lin: 学生助手（林黛玉/温柔大姐姐）
    - teaching: 教学助手（教师专属）
    - rag: 知识库问答

    内部自动完成意图分类 → 模型路由 → 工具筛选，返回格式按 agent_type 自适应。

    示例请求：
    ```json
    {
        "message": "三年级二班数学平均分多少？",
        "agent_type": "teaching",
        "session_id": "teaching_zhangsan"
    }
    ```
    """
    user_id = current_user.username
    user_role = getattr(current_user, "role", "student")

    # 权限检查：teaching agent 仅教师可用
    if req.agent_type == "teaching" and user_role != "teacher":
        return {
            "code": 403,
            "content": "教学助手仅限教师角色使用。如需帮助，请切换到「学生助手」或「知识库问答」。",
            "tool_calls": [],
            "download_files": [],
            "images": [],
        }

    try:
        result = unified_chat_service.chat(
            message=req.message,
            user_id=user_id,
            agent_type=req.agent_type,
            session_id=req.session_id,
            persona=req.persona,
            user_role=user_role,
            kb_id=req.kb_id,
        )
        return result
    except Exception as e:
        logger.error(f"[UnifiedChat] 处理失败: {e}", exc_info=True)
        return {
            "code": 500,
            "content": f"抱歉，处理您的请求时遇到了问题：{str(e)}",
            "emotion": "中性",
            "images": [],
        }


@unified_router.post("/chat/media", summary="统一 AI 对话入口（支持文件）")
async def unified_chat_media(
    message: str = Form("", description="用户输入"),
    agent_type: str = Form("lin", description="Agent 类型: lin | teaching | rag"),
    session_id: str = Form(None, description="会话 ID"),
    persona: str = Form(None, description="角色标识（仅 agent_type=lin 有效）"),
    kb_id: str = Form(None, description="知识库 ID（仅 agent_type=rag 有效）"),
    files: List[UploadFile] = File(default=[], description="上传的文件"),
    current_user: CurrentUser = Depends(require_auth_or_api_key),
):
    """
    统一 AI 对话入口 — 支持文件上传。

    文件解析后拼入消息文本，然后走与纯文本相同的意图分类 → 工具筛选 → 模型路由 → Agent 执行流程。
    """
    user_id = current_user.username
    user_role = getattr(current_user, "role", "student")

    if agent_type == "teaching" and user_role != "teacher":
        return {
            "code": 403,
            "content": "教学助手仅限教师角色使用。",
            "tool_calls": [], "download_files": [], "images": [],
        }

    uploaded_files = []
    for file in files:
        try:
            content = await file.read()
            file_info = file_storage_service.save_file(
                file_content=content,
                original_filename=file.filename,
                user_id=user_id,
            )
            uploaded_files.append(file_info)
            logger.info(f"[UnifiedChat] 文件上传成功: {file_info.original_name}")
        except ValueError as e:
            logger.warning(f"[UnifiedChat] 文件上传失败: {file.filename}: {e}")
        except Exception as e:
            logger.error(f"[UnifiedChat] 文件处理异常: {file.filename}: {e}")

    try:
        result = unified_chat_service.chat_with_media(
            message=message,
            user_id=user_id,
            agent_type=agent_type,
            session_id=session_id,
            persona=persona,
            user_role=user_role,
            uploaded_files=uploaded_files,
            kb_id=kb_id,
        )
        return result
    except Exception as e:
        logger.error(f"[UnifiedChat] media 处理失败: {e}", exc_info=True)
        return {
            "code": 500,
            "content": f"抱歉，处理您的请求时遇到了问题：{str(e)}",
            "emotion": "中性",
            "images": [],
        }
