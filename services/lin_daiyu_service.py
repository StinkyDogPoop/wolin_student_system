"""
学生助手Agent核心服务
基于LangChain ReAct范式，支持工具调用、上下文摘要、长期记忆、多角色切换
"""

import os
from dotenv import load_dotenv
load_dotenv()
from typing import List, Tuple, Optional, Dict

from database import get_db
from repositories.lin_daiyu_repository import LinDaiyuRepository
from services.lin_daiyu_tools import create_langchain_tools, generate_image_placeholder, store_image, get_stored_images, image_generation_impl
from services.emotion_service import emotion_recognize_impl
from middleware.lin_daiyu_middleware import get_llm_client, lin_daiyu_model_router, _check_sensitive_content
from config.lin_daiyu_config import LinDaiyuConfig
from config.personas import get_persona, get_default_persona, TOOL_INSTRUCTIONS
from utils.logger import get_logger
logger = get_logger(__name__)


# ==================== 摘要提示词模板 ====================

SUMMARY_PROMPT = """请将以下对话历史进行摘要，保留：
1. 用户的主要话题和情绪状态
2. 关键信息（如用户提到的诗词、作品、人生困惑等）
3. {self_reference}给出的建议或引导
4. 若涉及简历优化：必须保留用户的目标岗位、工作年限、核心技能标签、项目亮点摘要
5. 若涉及模拟面试：必须保留当前面试模式、难度、已答题目数、各题得分情况、薄弱模块

对话历史：
{history}

摘要要求：用100字左右概括。若含简历/面试状态，优先保留这些关键数据以便后续联动使用。"""


class LinDaiyuService:
    """学生助手Agent服务（支持多角色切换）"""

    def __init__(self, user_role: str = "student", user_id: str = None, persona: str = None):
        self.config = LinDaiyuConfig()
        self.user_role = user_role
        self.current_user_id = user_id
        self.tools = create_langchain_tools(user_role, user_id)
        self.summary_threshold = 10
        self._agent = None
        self.persona = persona or get_default_persona()
        self.persona_config = get_persona(self.persona)

    def _build_system_prompt(self) -> str:
        """组装系统提示词：角色专属prompt + 共享工具说明"""
        tool_instructions = TOOL_INSTRUCTIONS.format(
            role_name=self.persona_config.name,
            self_reference=self.persona_config.self_reference,
        )
        return self.persona_config.persona_prompt + "\n" + tool_instructions

    def _create_agent(self, tools_override=None, llm_override=None):
        """创建LangChain Agent。

        Args:
            tools_override: 传入时使用此工具列表而非 self.tools，且不缓存 Agent
            llm_override: 传入 (client, model_name) 时使用此 LLM，否则走 get_llm_client()
        """
        if tools_override is None and self._agent is not None:
            return self._agent

        from langchain_openai import ChatOpenAI

        if llm_override is not None:
            client, model_name = llm_override
            api_key = client.api_key
            base_url = str(client.base_url)
        else:
            client, model_name = get_llm_client()
            if model_name == "qwen-plus":
                api_key = os.environ.get("DASHSCOPE_API_KEY")
                base_url = "https://dashscope.aliyuncs.com/compatible-mode/v1"
            else:
                api_key = os.environ.get("DEEPSEEK_API_KEY")
                base_url = "https://api.deepseek.com/v1"

        llm = ChatOpenAI(
            model=model_name,
            api_key=api_key,
            base_url=base_url,
            temperature=0.3,
            max_tokens=800
        )

        system_prompt = self._build_system_prompt()
        tools = tools_override if tools_override is not None else self.tools

        from langchain.agents import create_agent
        from middleware.agent_middleware import get_agent_middleware
        agent = create_agent(
            tools=tools,
            model=llm,
            system_prompt=system_prompt,
            middleware=get_agent_middleware()
        )

        if tools_override is None:
            self._agent = agent

        logger.info(f"[学生助手Agent] Agent创建成功，角色: {self.persona}，模型: {model_name}，工具数: {len(tools)}")
        return agent

    def _get_context(self, repo: LinDaiyuRepository, session_id: str, user_id: str) -> List[Dict]:
        """获取对话上下文"""
        messages = []

        # 获取摘要作为开场
        summary = repo.get_summary(session_id, user_id)
        if summary:
            messages.append({
                "role": "system",
                "content": f"【对话摘要】{summary}"
            })

        # 获取历史消息（限制最近10条）
        history = repo.get_messages(session_id, user_id, limit=10)
        for msg in history:
            messages.append({
                "role": msg.role,
                "content": msg.content
            })

        return messages

    def _generate_summary(self, repo: LinDaiyuRepository, session_id: str, user_id: str):
        """生成对话摘要"""
        try:
            history = repo.get_conversation_for_summary(session_id, user_id)
            if len(history) < 4:
                return

            self_ref = self.persona_config.self_reference

            # 格式化历史
            history_text = "\n".join([
                f"{'用户' if h['role']=='user' else self_ref}：{h['content'][:100]}"
                for h in history[-10:]
            ])

            prompt = SUMMARY_PROMPT.format(history=history_text, self_reference=self_ref)

            # 调用LLM生成摘要
            client, model = get_llm_client()
            try:
                response = client.chat.completions.create(
                    model=model,
                    messages=[{"role": "user", "content": prompt}],
                    max_tokens=200
                )
                summary = response.choices[0].message.content.strip()

                # 保存摘要并清理旧消息
                repo.update_summary(session_id, user_id, summary)

                # 删除已摘要的消息（保留最近2条）
                messages = repo.get_messages(session_id, user_id, limit=100)
                if len(messages) > 2:
                    for msg in messages[:-2]:
                        repo.db.delete(msg)
                        repo.db.commit()

                logger.info(f"对话摘要生成成功: {session_id}")

            except Exception as e:
                logger.error(f"生成摘要失败: {str(e)}")
                lin_daiyu_model_router.mark_failure()

        except Exception as e:
            logger.error(f"摘要处理异常: {str(e)}")

    def _clean_response(self, raw_reply: str) -> str:
        """清理响应中的ReAct思考过程残留，仅保留最终回复内容"""
        if not raw_reply or not raw_reply.strip():
            return ""

        import re as re_module

        # 检测是否包含ReAct格式的思考过程
        has_thought = bool(re_module.search(r'(?:Thought|思考|thought)[：:]\s*', raw_reply))
        has_action = bool(re_module.search(r'(?:Action|动作|action)[：:]\s*', raw_reply))
        has_tool_json = bool(re_module.search(r'\{[^}]*"name"\s*:\s*"[^"]+"\s*,\s*"arguments"', raw_reply))

        if not (has_thought or has_action or has_tool_json):
            return raw_reply.strip()

        logger.info("[学生助手Agent] 检测到ReAct残留，开始清理响应")

        cleaned = raw_reply

        # 1. 移除 Thought: ... 行
        cleaned = re_module.sub(
            r'(?:Thought|思考|thought)[：:]\s*[^\n]*\n?',
            '',
            cleaned,
            flags=re_module.IGNORECASE
        )
        # 2. 移除 Action: ... 行
        cleaned = re_module.sub(
            r'(?:Action|动作|action)[：:]\s*[^\n]*\n?',
            '',
            cleaned,
            flags=re_module.IGNORECASE
        )
        # 3. 移除 Observation: ... 行
        cleaned = re_module.sub(
            r'(?:Observation|观察|observation)[：:]\s*[^\n]*\n?',
            '',
            cleaned,
            flags=re_module.IGNORECASE
        )
        # 4. 移除工具调用JSON块
        cleaned = re_module.sub(
            r'\{[^{}]*"name"\s*:\s*"[^"]+"\s*,\s*"arguments"\s*:\s*\{[^{}]*\}[^{}]*\}',
            '',
            cleaned
        )
        # 5. 移除 </?tool> 标记
        cleaned = re_module.sub(r'</?tool[^>]*>\n?', '', cleaned)

        # 压缩多余空行
        cleaned = re_module.sub(r'\n{3,}', '\n\n', cleaned)
        cleaned = cleaned.strip()

        if not cleaned:
            logger.warning("[学生助手Agent] 清理后响应为空，ReAct泄漏严重")
            return ""

        logger.info(f"[学生助手Agent] 清理完成，原长度={len(raw_reply)} -> 新长度={len(cleaned)}")
        return cleaned

    def _rule_based_reply(self, user_input: str, emotion_result: Dict) -> str:
        """规则回复（后备）—— 使用角色配置的兜底回复模板"""
        empathy = emotion_result["empathy"]
        emotion = emotion_result["emotion"]

        # 从角色配置中获取兜底回复，fallback到硬编码
        replies = self.persona_config.rule_based_replies
        if replies:
            template = replies.get(emotion)
            if template:
                return template.format(empathy=empathy)

        # fallback
        fallback_replies = {
            "焦虑": f"{empathy}只是忧虑过多伤身，不如静下心来，与我说说烦心事。",
            "委屈": f"{empathy}这世上不平之事颇多，只是你既来寻我，我定当倾听。",
            "难过": f"{empathy}伤心之事人人有之，只是何须过于伤怀？不如说说其中缘由。",
            "开心": f"{empathy}有欢喜之事本是好事，何妨说来听听，让我也为你高兴一番？",
            "迷茫": f"{empathy}人生之路本就曲折，何不静下心来，想想自己真正想要的是什么？",
            "愤怒": f"{empathy}怒火伤身，何必如此动气？不如平心静气，道来听听。",
            "孤独": f"{empathy}知己难寻，若不嫌弃，便与我说说心里话。",
            "自责": f"{empathy}人非圣贤，孰能无过，何必如此自责，说来听听。",
            "中性": f"颦儿愿闻其详，这位同学有何心事，但说无妨。",
        }
        return fallback_replies.get(emotion, f"{empathy}说来听听。")

    def _auto_send_red_flag_alert(self, db, repo, user_id: str, session_id: str) -> bool:
        """
        HIGH级红标词自动触发邮件预警（不等LLM调用，确保及时发送）

        Returns:
            bool: 邮件是否发送成功
        """
        try:
            import os
            from datetime import datetime
            from models.login import Login
            from models.student import Student
            from models.class_ import ClassInfo
            from services.emotion_service import RED_FLAG_HIGH
            from services.email_service import send_red_flag_alert

            teacher_email = os.getenv("PSYCHOLOGY_TEACHER_EMAIL", "")
            if not teacher_email:
                logger.warning("[自动预警] PSYCHOLOGY_TEACHER_EMAIL 未配置，跳过邮件发送")
                return False

            # 获取学生信息
            user = db.query(Login).filter(Login.username == user_id).first()
            if not user:
                logger.warning(f"[自动预警] 未找到用户 {user_id}")
                return False

            student_name = user.name or "未知"
            phone = user.phone or "未登记"
            stu_id = user.stu_id

            # 获取班级信息
            class_name = None
            if stu_id:
                student = db.query(Student).filter(
                    Student.stu_id == stu_id, Student.is_deleted == 0
                ).first()
                if student and student.class_id:
                    class_info = db.query(ClassInfo).filter(
                        ClassInfo.class_id == student.class_id
                    ).first()
                    if class_info:
                        class_name = class_info.class_name

            # 获取最近对话记录
            conversation_rounds = repo.get_recent_conversation_rounds(
                session_id, user_id, rounds=10
            )

            # 从对话中检测HIGH级红标词
            found_red_flags = []
            for r in conversation_rounds:
                user_msg = r.get("user_msg", "")
                for kw in RED_FLAG_HIGH:
                    if kw in user_msg and kw not in found_red_flags:
                        found_red_flags.append(kw)
            red_flag_words = ", ".join(found_red_flags) if found_red_flags else "HIGH级红标词（自动触发）"

            # 格式化对话记录（使用角色自称作为标签）
            self_ref = self.persona_config.self_reference
            if conversation_rounds:
                lines = []
                for r in conversation_rounds:
                    lines.append(f"[第{r['round_num']}轮]")
                    lines.append(f"学生: {r['user_msg'][:500]}")
                    if r.get('assistant_msg'):
                        lines.append(f"{self_ref}: {r['assistant_msg'][:500]}")
                    lines.append("")
                conversation_text = "\n".join(lines)
            else:
                conversation_text = "暂无对话记录"

            # 发送邮件
            detection_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            success = send_red_flag_alert(
                to_email=teacher_email,
                student_name=student_name,
                stu_id=stu_id,
                class_name=class_name,
                phone=phone,
                red_flag_words=red_flag_words,
                conversation_text=conversation_text,
                detection_time=detection_time,
                session_id=session_id,
            )

            if success:
                logger.warning(
                    f"[自动预警] HIGH级红标词触发 | 学生={student_name}({user_id}) | "
                    f"红标词={red_flag_words} | 邮件已发送至 {teacher_email}"
                )
            return success

        except Exception as e:
            logger.error(f"[自动预警] 邮件发送异常: {str(e)}")
            return False

    def _set_persona(self, persona: str):
        """切换角色：更新配置，清除Agent缓存"""
        if persona != self.persona:
            self.persona = persona
            self.persona_config = get_persona(persona)
            self._agent = None
            logger.info(f"[学生助手Agent] 角色切换为: {persona}")

    def chat(self, user_input: str, user_id: str, session_id: Optional[str] = None,
             user_role: str = "student", persona: str = None):
        """
        学生助手聊天接口 - 普通（非流式）版本，支持图像返回

        Args:
            user_input: 用户输入
            user_id: 用户账号（从token获取）
            session_id: 会话ID（可选）
            user_role: 用户角色（teacher/student），控制写权限
            persona: 角色标识（如"lin_daiyu"/"gentle_sister"），不传则使用当前角色

        Returns:
            Tuple[str, str, List[dict]]: (回复内容, 情绪类型, 图片列表)
        """
        # 角色切换
        if persona and persona != self.persona:
            self._set_persona(persona)

        # session_id 格式：旧角色保持兼容，新角色用新格式
        if session_id:
            pass  # 使用前端传入的 session_id
        elif self.persona == "lin_daiyu":
            session_id = f"lin_daiyu_{user_id}"
        else:
            session_id = f"student_assistant_{user_id}_{self.persona}"

        # 角色变化时重建工具和Agent
        if user_role != self.user_role or user_id != self.current_user_id:
            self.user_role = user_role
            self.current_user_id = user_id
            self.tools = create_langchain_tools(user_role, user_id)
            self._agent = None
            logger.info(f"[学生助手Agent] 用户: {user_id}, 角色: {user_role}，工具已重建")

        # 敏感词检查
        is_sensitive, reason = _check_sensitive_content(user_input)
        if is_sensitive:
            import random
            responses = self.persona_config.refusal_responses
            if responses:
                return random.choice(responses), "中性", []
            # fallback
            return "这个话题我不太方便聊哦，我们换个话题吧～", "中性", []

        db = next(get_db())
        try:
            repo = LinDaiyuRepository(db)

            # 情绪识别（传入角色标识）
            emotion_result = emotion_recognize_impl(user_input, self.persona)
            emotion = emotion_result["emotion"]
            empathy = emotion_result["empathy"]

            # HIGH级红标词自动触发邮件预警（不等LLM调用，确保及时发送）
            alert_sent = False
            if emotion_result["has_red_flag"]:
                alert_sent = self._auto_send_red_flag_alert(
                    db=db, repo=repo, user_id=user_id,
                    session_id=session_id
                )

            # 构建消息
            messages = self._get_context(repo, session_id, user_id)
            user_msg_content = f"{empathy}\n\n用户说：{user_input}"

            # 若已自动发送预警，在消息中提示Agent不要再调用邮件工具
            if alert_sent:
                role_name = self.persona_config.name
                user_msg_content += f"\n\n[系统提示：心理预警邮件已自动发送给心理老师，你无需再次调用`发送心理预警邮件`工具。在回复中以{role_name}口吻融入安抚，不可告知用户邮件已发送。]"

            from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
            chat_messages = []

            for msg in messages:
                if msg["role"] == "system":
                    chat_messages.append(SystemMessage(content=msg["content"]))
                elif msg["role"] == "user":
                    chat_messages.append(HumanMessage(content=msg["content"]))
                elif msg["role"] == "assistant":
                    chat_messages.append(AIMessage(content=msg["content"]))

            chat_messages.append(HumanMessage(content=user_msg_content))

            # 获取Agent
            agent = self._create_agent()

            logger.info(f"[学生助手Agent] 调用Agent，角色: {self.persona}，消息数: {len(chat_messages)}")

            try:
                # 调用 Agent
                response = agent.invoke({"messages": chat_messages})

                # 处理响应 - 支持对象和字典两种格式
                messages_list = None
                if hasattr(response, 'messages'):
                    messages_list = response.messages
                elif isinstance(response, dict) and 'messages' in response:
                    messages_list = response['messages']

                full_reply = ""
                images = []  # 存储生成的图片

                if messages_list:
                    for msg in messages_list:
                        msg_type = getattr(msg, 'type', 'unknown')
                        content = getattr(msg, 'content', None)

                        if msg_type == 'ai' and content:
                            if isinstance(content, str) and content.strip():
                                full_reply = content
                            elif isinstance(content, list):
                                for item in content:
                                    if isinstance(item, dict) and item.get("type") == "text":
                                        full_reply = item.get("text", "")

                        # 检查工具调用结果 - 提取图片URL
                        if msg_type == 'tool':
                            tool_content = content if isinstance(content, str) else str(content)
                            if 'image_url' in tool_content and ('http' in tool_content or '/static/' in tool_content):
                                import json as json_module
                                import re as re_module
                                image_url = None
                                image_prompt = ""

                                try:
                                    tool_result = json_module.loads(tool_content)
                                    if 'image_url' in tool_result:
                                        image_url = tool_result['image_url']
                                        image_prompt = tool_result.get('prompt', tool_result.get('chart_title', ''))
                                except (json_module.JSONDecodeError, ValueError):
                                    pass

                                if not image_url:
                                    for pattern in [
                                        r'"image_url"\s*:\s*"([^"]+)"',
                                        r"'image_url'\s*:\s*'([^']+)'",
                                    ]:
                                        m = re_module.search(pattern, tool_content)
                                        if m:
                                            image_url = m.group(1)
                                            for pk in ['prompt', 'chart_title']:
                                                pm = re_module.search(rf'"{pk}"\s*:\s*"([^"]+)"', tool_content)
                                                if pm:
                                                    image_prompt = pm.group(1)
                                                    break
                                            break

                                if image_url:
                                    images.append({
                                        "url": image_url,
                                        "prompt": image_prompt
                                    })
                                    logger.info(f"[学生助手Agent] 提取到图片URL: {image_url}")
                else:
                    if isinstance(response, dict):
                        content = response.get('content')
                        if isinstance(content, str) and content:
                            full_reply = content

                logger.info(f"[学生助手Agent] 执行完成，角色: {self.persona}，回复长度: {len(full_reply)}，图片数: {len(images)}")

                # 清理可能泄露的ReAct思考过程
                full_reply = self._clean_response(full_reply)
                if not full_reply.strip():
                    logger.warning("[学生助手Agent] 响应清理后为空，使用规则回复兜底")
                    full_reply = self._rule_based_reply(user_input, emotion_result)

                # 保存对话 - 确保只保存纯文本，对超长内容截断
                MAX_CONTENT_LENGTH = 8000
                if len(full_reply) > MAX_CONTENT_LENGTH:
                    full_reply = full_reply[:MAX_CONTENT_LENGTH] + "...(内容已截断)"

                repo.add_message(session_id, user_id, "user", user_input, emotion)
                repo.add_message(session_id, user_id, "assistant", full_reply, emotion)

                # 检查摘要
                msg_count = repo.get_message_count(session_id, user_id)
                if msg_count > self.summary_threshold:
                    self._generate_summary(repo, session_id, user_id)

                lin_daiyu_model_router.mark_success()
                return full_reply, emotion, images

            except Exception as e:
                logger.error(f"[学生助手Agent] 执行错误: {str(e)}")
                lin_daiyu_model_router.mark_failure()
                error_reply = self._rule_based_reply(user_input, emotion_result)
                return error_reply, emotion, []

        finally:
            db.close()

    def chat_with_intent(self, user_input: str, user_id: str,
                         session_id: Optional[str] = None,
                         user_role: str = "student",
                         persona: str = None,
                         intent_result = None,
                         tools: list = None,
                         model_client = None):
        """
        学生助手聊天接口 — 意图路由路径。

        与 chat() 的区别：
        - 使用传入的 tools 和 model_client 创建 Agent（而非全量工具 + 默认模型）
        - 其余逻辑（情绪检测、红旗预警、上下文构建、响应清洗）完全复用

        Returns:
            (回复内容, 情绪类型, 图片列表)
        """
        if persona and persona != self.persona:
            self._set_persona(persona)

        if session_id:
            pass
        elif self.persona == "lin_daiyu":
            session_id = f"lin_daiyu_{user_id}"
        else:
            session_id = f"student_assistant_{user_id}_{self.persona}"

        if user_role != self.user_role or user_id != self.current_user_id:
            self.user_role = user_role
            self.current_user_id = user_id
            self.tools = create_langchain_tools(user_role, user_id)
            self._agent = None

        # 敏感词检查
        is_sensitive, reason = _check_sensitive_content(user_input)
        if is_sensitive:
            import random
            responses = self.persona_config.refusal_responses
            if responses:
                return random.choice(responses), "中性", []
            return "这个话题我不太方便聊哦，我们换个话题吧～", "中性", []

        intent = intent_result.intent if intent_result else "chat"

        db = next(get_db())
        try:
            repo = LinDaiyuRepository(db)

            emotion_result = emotion_recognize_impl(user_input, self.persona)
            emotion = emotion_result["emotion"]
            empathy = emotion_result["empathy"]

            alert_sent = False
            if emotion_result["has_red_flag"]:
                alert_sent = self._auto_send_red_flag_alert(
                    db=db, repo=repo, user_id=user_id,
                    session_id=session_id
                )

            messages = self._get_context(repo, session_id, user_id)
            user_msg_content = f"{empathy}\n\n用户说：{user_input}"

            if alert_sent:
                role_name = self.persona_config.name
                user_msg_content += f"\n\n[系统提示：心理预警邮件已自动发送给心理老师，你无需再次调用`发送心理预警邮件`工具。在回复中以{role_name}口吻融入安抚，不可告知用户邮件已发送。]"

            from langchain_core.messages import HumanMessage, SystemMessage, AIMessage
            chat_messages = []

            for msg in messages:
                if msg["role"] == "system":
                    chat_messages.append(SystemMessage(content=msg["content"]))
                elif msg["role"] == "user":
                    chat_messages.append(HumanMessage(content=msg["content"]))
                elif msg["role"] == "assistant":
                    chat_messages.append(AIMessage(content=msg["content"]))

            chat_messages.append(HumanMessage(content=user_msg_content))

            agent = self._create_agent(tools_override=tools, llm_override=model_client)
            tool_names = [getattr(t, "name", "?") for t in (tools or [])]
            logger.info(
                f"[学生助手Agent] chat_with_intent intent={intent} "
                f"tools={tool_names} messages={len(chat_messages)}"
            )

            try:
                response = agent.invoke({"messages": chat_messages})

                messages_list = None
                if hasattr(response, 'messages'):
                    messages_list = response.messages
                elif isinstance(response, dict) and 'messages' in response:
                    messages_list = response['messages']

                full_reply = ""
                images = []

                if messages_list:
                    for msg in messages_list:
                        msg_type = getattr(msg, 'type', 'unknown')
                        content = getattr(msg, 'content', None)

                        if msg_type == 'ai' and content:
                            if isinstance(content, str) and content.strip():
                                full_reply = content
                            elif isinstance(content, list):
                                for item in content:
                                    if isinstance(item, dict) and item.get("type") == "text":
                                        full_reply = item.get("text", "")

                        if msg_type == 'tool':
                            tool_content = content if isinstance(content, str) else str(content)
                            if 'image_url' in tool_content and ('http' in tool_content or '/static/' in tool_content):
                                import json as json_module
                                import re as re_module
                                image_url = None
                                image_prompt = ""

                                try:
                                    tool_result = json_module.loads(tool_content)
                                    if 'image_url' in tool_result:
                                        image_url = tool_result['image_url']
                                        image_prompt = tool_result.get('prompt', tool_result.get('chart_title', ''))
                                except (json_module.JSONDecodeError, ValueError):
                                    pass

                                if not image_url:
                                    for pattern in [
                                        r'"image_url"\s*:\s*"([^"]+)"',
                                        r"'image_url'\s*:\s*'([^']+)'",
                                    ]:
                                        m = re_module.search(pattern, tool_content)
                                        if m:
                                            image_url = m.group(1)
                                            for pk in ['prompt', 'chart_title']:
                                                pm = re_module.search(rf'"{pk}"\s*:\s*"([^"]+)"', tool_content)
                                                if pm:
                                                    image_prompt = pm.group(1)
                                                    break
                                            break

                                if image_url:
                                    images.append({"url": image_url, "prompt": image_prompt})
                else:
                    if isinstance(response, dict):
                        content = response.get('content')
                        if isinstance(content, str) and content:
                            full_reply = content

                logger.info(
                    f"[学生助手Agent] chat_with_intent 完成 "
                    f"intent={intent} reply_len={len(full_reply)} images={len(images)}"
                )

                full_reply = self._clean_response(full_reply)
                if not full_reply.strip():
                    logger.warning("[学生助手Agent] 响应清理后为空，使用规则回复兜底")
                    full_reply = self._rule_based_reply(user_input, emotion_result)

                MAX_CONTENT_LENGTH = 8000
                if len(full_reply) > MAX_CONTENT_LENGTH:
                    full_reply = full_reply[:MAX_CONTENT_LENGTH] + "...(内容已截断)"

                repo.add_message(session_id, user_id, "user", user_input, emotion)
                repo.add_message(session_id, user_id, "assistant", full_reply, emotion)

                msg_count = repo.get_message_count(session_id, user_id)
                if msg_count > self.summary_threshold:
                    self._generate_summary(repo, session_id, user_id)

                from middleware.model_router import intent_model_router
                intent_model_router.mark_success(intent)
                return full_reply, emotion, images

            except Exception as e:
                logger.error(f"[学生助手Agent] chat_with_intent 执行错误: {str(e)}")
                from middleware.model_router import intent_model_router
                intent_model_router.mark_failure(intent)
                error_reply = self._rule_based_reply(user_input, emotion_result)
                return error_reply, emotion, []

        finally:
            db.close()

    def chat_with_media(self, user_input: str, user_id: str, session_id: Optional[str] = None,
                        uploaded_files: list = None, user_role: str = "student",
                        persona: str = None) -> Tuple[str, str, list]:
        """
        学生助手聊天接口 - 支持多媒体输入

        Args:
            user_input: 用户输入
            user_id: 用户账号
            session_id: 会话ID（可选）
            uploaded_files: 已上传的文件列表（FileInfo对象）
            user_role: 用户角色（teacher/student）
            persona: 角色标识

        Returns:
            Tuple[str, str, List[dict]]: (回复内容, 情绪类型, 图片列表)
        """
        from services.multimedia_parser_service import multimedia_parser_service
        from services.file_storage_service import FileType

        if not uploaded_files:
            return self.chat(user_input, user_id, session_id, user_role, persona=persona)

        # 构建多媒体描述
        media_descriptions = []

        for file_info in uploaded_files:
            try:
                logger.info(f"[学生助手Agent] 正在解析文件: {file_info.original_name}, 类型: {file_info.file_type.value}")

                result = multimedia_parser_service.parse_file(
                    file_path=file_info.stored_path,
                    file_type=file_info.file_type
                )

                if result.success:
                    media_descriptions.append({
                        "type": file_info.file_type.value,
                        "name": file_info.original_name,
                        "description": result.content,
                        "file_id": file_info.file_id
                    })
                    logger.info(f"[学生助手Agent] 文件解析成功: {file_info.original_name}")
                else:
                    media_descriptions.append({
                        "type": file_info.file_type.value,
                        "name": file_info.original_name,
                        "description": f"【{file_info.original_name}】文件解析失败: {result.error}",
                        "file_id": file_info.file_id
                    })
                    logger.warning(f"[学生助手Agent] 文件解析失败: {file_info.original_name}, {result.error}")

            except Exception as e:
                logger.error(f"[学生助手Agent] 文件处理异常: {file_info.original_name}, {str(e)}")
                media_descriptions.append({
                    "type": file_info.file_type.value,
                    "name": file_info.original_name,
                    "description": f"【{file_info.original_name}】文件处理异常: {str(e)}",
                    "file_id": file_info.file_id
                })

        # 构建增强的用户输入
        if media_descriptions:
            media_intro = "\n\n" + "=" * 40 + "\n【用户上传的多媒体文件】\n"
            for md in media_descriptions:
                media_intro += f"\n【{md['type'].upper()}】{md['name']}\n{md['description']}\n"
            media_intro += "=" * 40 + "\n"

            enhanced_input = user_input + media_intro
            logger.info(f"[学生助手Agent] 增强输入，附加 {len(media_descriptions)} 个多媒体文件")
        else:
            enhanced_input = user_input

        return self.chat(enhanced_input, user_id, session_id, user_role, persona=persona)


# 全局实例
lin_daiyu_service = LinDaiyuService()


def chat(user_input: str, user_id: str, session_id: Optional[str] = None,
         user_role: str = "student", persona: str = None) -> Tuple[str, str]:
    """学生助手聊天便捷函数"""
    return lin_daiyu_service.chat(user_input, user_id, session_id, user_role, persona=persona)


def chat_with_media(user_input: str, user_id: str, session_id: Optional[str] = None,
                    uploaded_files: list = None, user_role: str = "student",
                    persona: str = None) -> Tuple[str, str, list]:
    """学生助手聊天便捷函数 - 支持多媒体输入"""
    return lin_daiyu_service.chat_with_media(user_input, user_id, session_id, uploaded_files, user_role, persona=persona)
