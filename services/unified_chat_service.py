"""
统一聊天服务：编排意图分类 → 模型路由 → 工具筛选 → Agent 执行。

本模块是意图路由中间层的核心编排器，负责：
1. 接收统一入口请求
2. 调用意图分类器确定任务类型
3. 调用模型路由器选择最合适的模型
4. 调用工具筛选器只暴露相关工具
5. 转发到对应 Service 执行
"""
from typing import Optional, Tuple, List, Dict, Any

from utils.logger import get_logger

logger = get_logger(__name__)


class UnifiedChatService:
    """统一聊天服务 — 编排意图分类 → 工具筛选 → 模型路由 → Agent 执行流程。"""

    def chat(
        self,
        message: str,
        user_id: str,
        agent_type: str = "lin",
        session_id: str = None,
        persona: str = None,
        user_role: str = "student",
        kb_id: str = None,
    ) -> Dict[str, Any]:
        """
        统一聊天入口。

        Args:
            message: 用户输入
            user_id: 当前用户账号
            agent_type: "lin" | "teaching" | "rag"
            session_id: 会话 ID（可选）
            persona: 角色标识（仅 agent_type=lin 时有效）
            user_role: 用户角色（student / teacher）
            kb_id: 知识库 ID（仅 agent_type=rag 时有效）

        Returns:
            dict，格式按 agent_type 自适应：
            - lin: {code, content, emotion, images}
            - teaching: {code, content, tool_calls, download_files, images}
            - rag: {code, content, references}
        """
        if not message or not message.strip():
            return {"code": 400, "content": "请输入您的问题。", "emotion": "中性", "images": []}

        # ── RAG：直接转发，不走 Agent ──────────────────────────
        if agent_type == "rag":
            return self._handle_rag(message, user_id, session_id, kb_id)

        # ── 意图分类 ────────────────────────────────────────────
        from services.intent_classifier import classify_intent
        intent_result = classify_intent(message, agent_type=agent_type)
        intent = intent_result.intent

        # ── 模型路由 ────────────────────────────────────────────
        from middleware.model_router import route_model
        model_client = route_model(intent)

        # ── 工具筛选 + 转发 ─────────────────────────────────────
        if agent_type == "teaching":
            return self._handle_teaching(
                message, user_id, session_id, intent_result, model_client
            )
        else:
            return self._handle_lindaiyu(
                message, user_id, session_id, intent_result, model_client,
                persona=persona, user_role=user_role
            )

    # ── 私有方法 ──────────────────────────────────────────────────

    def _handle_rag(
        self, message: str, user_id: str, session_id: str, kb_id: str = None
    ) -> Dict[str, Any]:
        """RAG 知识库问答 — 直接透传，不做意图分类。"""
        from services.ai.rag_service import RagService
        from database import SessionLocal

        rag = RagService()
        db = SessionLocal()
        try:
            result = rag.ask(
                question=message,
                session_id=session_id,
                kb_id=kb_id,
                db_session=db,
            )
            return {
                "code": 200,
                "content": result.get("answer", ""),
                "references": result.get("references", []),
                "session_id": result.get("session_id"),
            }
        except Exception as e:
            logger.error(f"[UnifiedChat] RAG 错误: {e}")
            return {"code": 500, "content": f"知识库查询失败：{str(e)}", "references": []}
        finally:
            db.close()

    def _handle_teaching(
        self,
        message: str,
        user_id: str,
        session_id: str,
        intent_result,
        model_client,
    ) -> Dict[str, Any]:
        """教学助手路径。"""
        from services.tool_filter import filter_tools
        from services.teaching_tools import create_teaching_tools
        from services.teaching_service import TeachingService

        all_tools = create_teaching_tools()
        intent = intent_result.intent
        tools = filter_tools(all_tools, intent, agent_type="teaching")

        service = TeachingService()

        # 检测用户是否要求重新生成图表
        extra_msg = None
        regen_keywords = ['重新生成', '重新画', '再画', '重新做', '再来', '换一张', '再生成', '重新分析']
        if any(kw in message for kw in regen_keywords):
            extra_msg = (
                "🔴 系统提醒：用户要求重新生成图表。你必须再次调用工具生成全新的图表，"
                "绝对不能使用对话历史中已有的图表 URL 或数据来糊弄用户！"
                "每次调用工具都会创建全新的图表文件。"
            )

        reply, tool_calls, download_files, images = service.chat_with_intent(
            user_input=message,
            user_id=user_id,
            session_id=session_id,
            intent_result=intent_result,
            tools=tools,
            model_client=model_client,
            extra_system_message=extra_msg,
        )

        return {
            "code": 200,
            "content": reply,
            "tool_calls": tool_calls,
            "download_files": download_files,
            "images": images,
        }

    def _handle_lindaiyu(
        self,
        message: str,
        user_id: str,
        session_id: str,
        intent_result,
        model_client,
        persona: str = None,
        user_role: str = "student",
    ) -> Dict[str, Any]:
        """学生助手路径。"""
        from services.tool_filter import filter_tools
        from services.lin_daiyu_tools import create_langchain_tools
        from services.lin_daiyu_service import LinDaiyuService

        all_tools = create_langchain_tools(user_role=user_role, user_id=user_id)
        intent = intent_result.intent
        tools = filter_tools(all_tools, intent, agent_type="lin")

        service = LinDaiyuService()
        reply, emotion, images = service.chat_with_intent(
            user_input=message,
            user_id=user_id,
            session_id=session_id,
            user_role=user_role,
            persona=persona,
            intent_result=intent_result,
            tools=tools,
            model_client=model_client,
        )

        return {
            "code": 200,
            "content": reply,
            "emotion": emotion,
            "images": images,
        }

    def chat_with_media(
        self,
        message: str,
        user_id: str,
        agent_type: str = "lin",
        session_id: str = None,
        persona: str = None,
        user_role: str = "student",
        uploaded_files: list = None,
        kb_id: str = None,
    ) -> Dict[str, Any]:
        """
        统一聊天入口 — 支持文件上传。

        流程：解析文件 → 提取文本拼入 message → 意图分类 → 工具筛选 → 模型路由 → Agent 执行。
        意图分类/模型路由/工具筛选与纯文本完全复用。
        """
        if not uploaded_files:
            return self.chat(
                message=message, user_id=user_id, agent_type=agent_type,
                session_id=session_id, persona=persona, user_role=user_role,
            )

        import os
        from services.file_parser_service import file_parser_service
        from services.multimedia_parser_service import multimedia_parser_service

        enhanced_parts = [message] if message else []
        parsed_files = []

        for file_info in uploaded_files:
            try:
                ext = os.path.splitext(file_info.original_name)[1].lower()

                if ext in ('.xlsx', '.xls', '.csv'):
                    result = file_parser_service.parse_table_file(file_info.stored_path)
                    if result["success"]:
                        parsed_files.append({
                            "filename": file_info.original_name,
                            "type": "table",
                            "success": True,
                            "columns": result["columns"],
                            "total_rows": result["total_rows"],
                        })
                        enhanced_parts.append(
                            f"\n【上传文件：{file_info.original_name}】\n"
                            f"共 {result['total_rows']} 行，列：{', '.join(result['columns'])}\n"
                            f"数据预览（前20行）：\n{result['preview_md']}\n"
                        )
                    else:
                        parsed_files.append({
                            "filename": file_info.original_name,
                            "type": "table", "success": False,
                            "error": result.get("error", "解析失败"),
                        })
                else:
                    parse_result = multimedia_parser_service.parse_file(
                        file_path=file_info.stored_path,
                        file_type=file_info.file_type,
                    )
                    if parse_result.success:
                        parsed_files.append({
                            "filename": file_info.original_name,
                            "type": file_info.file_type.value if file_info.file_type else "unknown",
                            "success": True,
                        })
                        enhanced_parts.append(
                            f"\n【上传文件：{file_info.original_name}】\n{parse_result.content}\n"
                        )
                    else:
                        parsed_files.append({
                            "filename": file_info.original_name,
                            "type": "unknown", "success": False,
                            "error": parse_result.error,
                        })
            except Exception as e:
                logger.error(f"[UnifiedChat] 文件解析异常: {file_info.original_name}: {e}")
                parsed_files.append({
                    "filename": file_info.original_name,
                    "type": "unknown", "success": False, "error": str(e),
                })

        enhanced_message = "\n".join(enhanced_parts)
        logger.info(f"[UnifiedChat] media 解析完成，{len(uploaded_files)} 个文件 → 增强输入 {len(enhanced_message)} 字")

        # 复用纯文本的意图分类 → 工具筛选 → 模型路由 → Agent 执行流程
        result = self.chat(
            message=enhanced_message, user_id=user_id, agent_type=agent_type,
            session_id=session_id, persona=persona, user_role=user_role,
            kb_id=kb_id,
        )
        result["parsed_files"] = parsed_files
        return result


# ── 全局单例 ─────────────────────────────────────────────────────
unified_chat_service = UnifiedChatService()
